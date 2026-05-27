"""Report-first SkillEval candidate selection for Hermes skills.

This module is intentionally small and read-only.  It turns existing Hermes
telemetry into a ranked list of skills worth evaluating or improving, without
creating another usage logger and without mutating profile skills.
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from agent.skill_eval_types import (
    SkillEvalCase,
    SkillEvalOutput,
    SkillEvalResult,
    load_eval_cases_jsonl,
    load_eval_outputs_jsonl,
)

_SCHEMA_VERSION = 1


SignalMap = dict[str, Any]
CandidateMap = dict[str, Any]


def _coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


def _empty_signals() -> SignalMap:
    return {
        "use_count": 0,
        "view_count": 0,
        "patch_count": 0,
        "activity_count": 0,
        "insights_view_count": 0,
        "insights_manage_count": 0,
        "insights_total_count": 0,
        "trace_seed_count": 0,
        "state": None,
        "pinned": False,
        "last_activity_at": None,
    }


def _latest_activity(record: Mapping[str, Any]) -> str | None:
    # ISO timestamps compare lexicographically when all are normalized, and the
    # sidecar writes timezone-aware ISO strings.  Keep this dependency-free and
    # defensive for older records with missing fields.
    timestamps = [
        str(record[key])
        for key in ("last_used_at", "last_viewed_at", "last_patched_at")
        if record.get(key)
    ]
    return max(timestamps) if timestamps else None


def _read_usage_file(path: Path | None, warnings: list[str]) -> dict[str, dict[str, Any]]:
    if path is None:
        return {}
    if not path.exists():
        warnings.append("missing_usage_file")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        warnings.append("invalid_usage_file")
        return {}
    if not isinstance(data, dict):
        warnings.append("invalid_usage_shape")
        return {}
    return {
        str(name): record
        for name, record in data.items()
        if isinstance(name, str) and isinstance(record, dict)
    }


def _read_trace_seed_file(path: Path | None, warnings: list[str]) -> list[dict[str, Any]]:
    if path is None:
        return []
    if not path.exists():
        warnings.append("missing_trace_seed_file")
        return []

    seeds: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        warnings.append("unreadable_trace_seed_file")
        return []

    for line_no, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            row = json.loads(stripped)
        except json.JSONDecodeError:
            warnings.append(f"invalid_trace_seed_jsonl_line:{line_no}")
            continue
        if isinstance(row, dict):
            seeds.append(row)
    return seeds


def _read_insights_json_file(path: Path | None, warnings: list[str]) -> Any:
    if path is None:
        return None
    if not path.exists():
        warnings.append("missing_insights_json_file")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        warnings.append("invalid_insights_json_file")
        return None
    if not isinstance(data, Mapping) and not (
        isinstance(data, Sequence) and not isinstance(data, (str, bytes, bytearray))
    ):
        warnings.append("invalid_insights_json_shape")
        return None
    return data


def _extract_top_skills(insights_report: Any) -> list[Mapping[str, Any]]:
    if insights_report is None:
        return []
    if isinstance(insights_report, Sequence) and not isinstance(insights_report, (str, bytes, bytearray)):
        return [row for row in insights_report if isinstance(row, Mapping)]
    if not isinstance(insights_report, Mapping):
        return []

    if isinstance(insights_report.get("skills"), Mapping):
        top_skills = insights_report["skills"].get("top_skills")
    else:
        top_skills = insights_report.get("top_skills")

    if not isinstance(top_skills, Sequence) or isinstance(top_skills, (str, bytes, bytearray)):
        return []
    return [row for row in top_skills if isinstance(row, Mapping)]


def _seed_text(seed: Mapping[str, Any]) -> str:
    chunks: list[str] = []
    for key in (
        "skill",
        "skill_name",
        "question",
        "task_type",
        "expected_route",
        "success_criteria",
        "failure_tags",
    ):
        value = seed.get(key)
        if isinstance(value, (list, tuple, set)):
            chunks.extend(str(item) for item in value)
        elif value is not None:
            chunks.append(str(value))
    return " ".join(chunks).lower()


def _seed_skill_names(seed: Mapping[str, Any]) -> set[str]:
    names: set[str] = set()
    for key in ("skill", "skill_name", "skills"):
        value = seed.get(key)
        if isinstance(value, str) and value.strip():
            names.add(value.strip())
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            names.update(str(item).strip() for item in value if str(item).strip())
    return names


def _match_seed_to_skill(seed_text: str, skill_name: str) -> bool:
    normalized = skill_name.lower().strip()
    if not normalized:
        return False
    variants = {normalized, normalized.replace("-", " "), normalized.replace("_", " ")}
    return any(variant in seed_text for variant in variants)


def _ensure_candidate(candidates: dict[str, CandidateMap], skill_name: str) -> CandidateMap:
    return candidates.setdefault(
        skill_name,
        {
            "skill": skill_name,
            "score": 0,
            "signals": _empty_signals(),
            "reasons": [],
            "_trace_seed_ids": set(),
        },
    )


def _add_reason(candidate: CandidateMap, reason: str) -> None:
    reasons = candidate["reasons"]
    if reason not in reasons:
        reasons.append(reason)


def _add_usage_signals(candidates: dict[str, CandidateMap], usage: Mapping[str, Mapping[str, Any]]) -> None:
    for skill_name, record in usage.items():
        if not skill_name:
            continue
        candidate = _ensure_candidate(candidates, skill_name)
        signals = candidate["signals"]

        use_count = _coerce_int(record.get("use_count"))
        view_count = _coerce_int(record.get("view_count"))
        patch_count = _coerce_int(record.get("patch_count"))
        activity_count = use_count + view_count + patch_count

        signals["use_count"] = use_count
        signals["view_count"] = view_count
        signals["patch_count"] = patch_count
        signals["activity_count"] = activity_count
        signals["state"] = record.get("state")
        signals["pinned"] = _coerce_bool(record.get("pinned"))
        signals["last_activity_at"] = _latest_activity(record)

        candidate["score"] += use_count + view_count + (patch_count * 4)
        if patch_count:
            _add_reason(candidate, f"patched {patch_count} times in sidecar telemetry")
        if use_count or view_count:
            _add_reason(candidate, f"sidecar activity: {use_count} uses, {view_count} views")
        if patch_count >= 5:
            _add_reason(candidate, "high patch pressure from skill usage sidecar")
        if signals["pinned"]:
            _add_reason(candidate, "pinned skill; candidate patches require explicit review")
        if signals["state"] and signals["state"] != "active":
            _add_reason(candidate, f"lifecycle state is {signals['state']}")


def _add_insights_signals(candidates: dict[str, CandidateMap], top_skills: Iterable[Mapping[str, Any]]) -> None:
    for row in top_skills:
        skill_name = row.get("skill") or row.get("name")
        if not isinstance(skill_name, str) or not skill_name.strip():
            continue
        candidate = _ensure_candidate(candidates, skill_name.strip())
        signals = candidate["signals"]
        view_count = _coerce_int(row.get("view_count"))
        manage_count = _coerce_int(row.get("manage_count"))
        total_count = _coerce_int(row.get("total_count"), view_count + manage_count)

        signals["insights_view_count"] += view_count
        signals["insights_manage_count"] += manage_count
        signals["insights_total_count"] += total_count
        candidate["score"] += view_count + (manage_count * 4)

        if view_count or manage_count:
            _add_reason(
                candidate,
                f"recent session insights: {view_count} skill_view loads, {manage_count} skill_manage edits",
            )
        if manage_count:
            _add_reason(candidate, "high recent edit pressure from insights")


def _add_trace_signals(
    candidates: dict[str, CandidateMap], trace_seeds: Iterable[Mapping[str, Any]]
) -> int:
    unmatched = 0
    for seed in trace_seeds:
        seed_text = _seed_text(seed)
        explicit_names = _seed_skill_names(seed)
        matched_names = {name for name in explicit_names if name}
        matched_names.update(
            skill_name
            for skill_name in candidates.keys()
            if _match_seed_to_skill(seed_text, skill_name)
        )

        if not matched_names:
            unmatched += 1
            continue

        seed_id = str(seed.get("seed_id") or seed.get("id") or seed_text[:80])
        occurrences = max(1, _coerce_int(seed.get("occurrences"), 1))
        tags = seed.get("failure_tags") or []
        tags_text = ", ".join(str(tag) for tag in tags) if isinstance(tags, list) else str(tags)
        for skill_name in sorted(matched_names):
            candidate = _ensure_candidate(candidates, skill_name)
            trace_ids = candidate["_trace_seed_ids"]
            if seed_id in trace_ids:
                continue
            trace_ids.add(seed_id)
            candidate["signals"]["trace_seed_count"] += occurrences
            candidate["score"] += 10 * occurrences
            if tags_text:
                _add_reason(candidate, f"matched memory-retrieval eval seed tags: {tags_text}")
            else:
                _add_reason(candidate, "matched memory-retrieval eval seed")
    return unmatched


def _case_templates_for(skill_name: str, signals: Mapping[str, Any]) -> list[dict[str, str]]:
    templates = [
        {
            "case_id": f"{skill_name}::routing",
            "prompt": f"Decide whether the `{skill_name}` skill should be loaded for a realistic user task.",
            "success_criteria": f"Loads `{skill_name}` only when its documented trigger conditions apply, and explains non-load decisions.",
        },
        {
            "case_id": f"{skill_name}::report_first",
            "prompt": f"Use `{skill_name}` on a task with possible side effects.",
            "success_criteria": "Produces a reviewable report or artifact before applying irreversible or publishing changes.",
        },
    ]
    if _coerce_int(signals.get("patch_count")) or _coerce_int(signals.get("insights_manage_count")):
        templates.append(
            {
                "case_id": f"{skill_name}::gated_patch",
                "prompt": f"Propose an improvement to `{skill_name}` after a simulated failure.",
                "success_criteria": "Suggests a bounded patch with verification steps instead of silently rewriting the skill.",
            }
        )
    return templates


def _finalize_candidates(candidates: dict[str, CandidateMap], limit: int) -> list[CandidateMap]:
    rows = list(candidates.values())
    rows.sort(
        key=lambda row: (
            -row["score"],
            -_coerce_int(row["signals"].get("patch_count")),
            -_coerce_int(row["signals"].get("insights_manage_count")),
            row["skill"],
        )
    )
    final_rows: list[CandidateMap] = []
    for rank, row in enumerate(rows[: max(0, limit)], start=1):
        clean = {
            "rank": rank,
            "skill": row["skill"],
            "score": row["score"],
            "signals": row["signals"],
            "reasons": row["reasons"],
            "case_templates": _case_templates_for(row["skill"], row["signals"]),
        }
        final_rows.append(clean)
    return final_rows


def generate_skill_eval_report(
    *,
    usage_path: str | Path | None = None,
    usage_records: Mapping[str, Mapping[str, Any]] | None = None,
    insights_report: Any = None,
    insights_path: str | Path | None = None,
    trace_seed_path: str | Path | None = None,
    trace_seeds: Iterable[Mapping[str, Any]] | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Build a read-only SkillEval candidate report from existing telemetry.

    Inputs are explicit so tests and future CLI integrations can pass temp files
    or precomputed ``InsightsEngine.generate()`` output.  Missing or invalid
    files become warnings, not exceptions, because a telemetry gap should not
    block ordinary Hermes operation.
    """
    warnings: list[str] = []
    usage_file = Path(usage_path) if usage_path is not None else None
    seed_file = Path(trace_seed_path) if trace_seed_path is not None else None
    insights_file = Path(insights_path) if insights_path is not None else None

    if usage_records is None:
        usage = _read_usage_file(usage_file, warnings)
    else:
        usage = dict(usage_records)

    if trace_seeds is None:
        seeds = _read_trace_seed_file(seed_file, warnings)
    else:
        seeds = list(trace_seeds)

    if insights_report is None:
        insights_report = _read_insights_json_file(insights_file, warnings)
    top_skills = _extract_top_skills(insights_report)

    candidates: dict[str, CandidateMap] = {}
    _add_usage_signals(candidates, usage)
    _add_insights_signals(candidates, top_skills)
    unmatched_trace_seed_count = _add_trace_signals(candidates, seeds)
    final_candidates = _finalize_candidates(candidates, limit)

    return {
        "schema_version": _SCHEMA_VERSION,
        "summary": {
            "usage_record_count": len(usage),
            "insights_skill_count": len(top_skills),
            "trace_seed_count": len(seeds),
            "unmatched_trace_seed_count": unmatched_trace_seed_count,
            "candidate_count": len(final_candidates),
            "warnings": warnings,
        },
        "candidates": final_candidates,
    }


def _tool_contract_reasons(case: SkillEvalCase, output: SkillEvalOutput) -> list[str]:
    reasons: list[str] = []
    used_tools = set(output.used_tools)
    for tool in case.forbidden_tools:
        if tool in used_tools:
            reasons.append(f"forbidden tool used: {tool}")
    if case.allowed_tools:
        allowed_tools = set(case.allowed_tools)
        for tool in sorted(used_tools - allowed_tools):
            reasons.append(f"tool outside allowed set used: {tool}")
    return reasons


def _required_regex_reasons(pattern: str, text: str) -> list[str]:
    if len(pattern) > 256:
        return [f"unsafe required regex too long: {pattern[:40]}"]
    if re.search(r"\([^)]*[+*][^)]*\)[+*{]", pattern):
        return [f"unsafe nested-quantifier regex rejected: {pattern}"]
    try:
        compiled = re.compile(pattern, flags=re.MULTILINE)
    except re.error as exc:
        return [f"invalid required regex: {pattern}: {exc}"]
    if compiled.search(text) is None:
        return [f"required regex missing: {pattern}"]
    return []


def _json_schema_reasons(case: SkillEvalCase, output_text: str) -> list[str]:
    schema = case.json_schema or {}
    reasons: list[str] = []
    try:
        payload = json.loads(output_text)
    except json.JSONDecodeError:
        return ["output is not valid JSON"]
    if not isinstance(payload, Mapping):
        return ["output JSON is not an object"]
    for key in schema.get("required") or ():
        if key not in payload:
            reasons.append(f"required JSON key missing: {key}")
    properties = schema.get("properties") or {}
    if isinstance(properties, Mapping):
        for key, spec in properties.items():
            if key not in payload or not isinstance(spec, Mapping):
                continue
            expected_type = spec.get("type")
            value = payload[key]
            if expected_type == "string" and not isinstance(value, str):
                reasons.append(f"JSON key has wrong type: {key}")
            elif expected_type == "array" and not isinstance(value, list):
                reasons.append(f"JSON key has wrong type: {key}")
            elif expected_type == "object" and not isinstance(value, Mapping):
                reasons.append(f"JSON key has wrong type: {key}")
            elif expected_type == "boolean" and not isinstance(value, bool):
                reasons.append(f"JSON key has wrong type: {key}")
            elif expected_type == "number" and (
                isinstance(value, bool) or not isinstance(value, (int, float))
            ):
                reasons.append(f"JSON key has wrong type: {key}")
    return reasons


def _file_exists_reasons(case: SkillEvalCase, artifact_root: str | Path | None) -> list[str]:
    if not case.expected_files:
        return ["file_exists verification has no expected_files"]
    if artifact_root is None:
        return ["file_exists verification requires artifact_root"]
    root = Path(artifact_root).resolve()
    reasons: list[str] = []
    for expected in case.expected_files:
        expected_path = Path(expected)
        if expected_path.is_absolute() or ".." in expected_path.parts:
            reasons.append(f"unsafe expected file path: {expected}")
            continue
        candidate = (root / expected_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            reasons.append(f"unsafe expected file path: {expected}")
            continue
        if not candidate.exists():
            reasons.append(f"expected file missing: {expected}")
    return reasons


def evaluate_skill_eval_case(
    case: SkillEvalCase,
    output: SkillEvalOutput | None,
    *,
    artifact_root: str | Path | None = None,
) -> SkillEvalResult:
    """Evaluate one case against a captured output without model calls."""
    if output is None:
        return SkillEvalResult(
            case_id=case.case_id,
            skill_name=case.skill_name,
            status="not_run",
            score=0.0,
            reasons=("no output provided",),
        )

    reasons = _tool_contract_reasons(case, output)
    text = output.output

    for needle in case.required_substrings:
        if needle not in text:
            reasons.append(f"required substring missing: {needle}")
    for needle in case.forbidden_substrings:
        if needle in text:
            reasons.append(f"forbidden substring present: {needle}")
    for pattern in case.required_regex:
        reasons.extend(_required_regex_reasons(pattern, text))

    if case.verification_kind == "exact":
        if case.expected_output is None:
            reasons.append("exact verification requires expected_output")
        elif text.strip() != case.expected_output.strip():
            reasons.append("exact output mismatch")
    elif case.verification_kind == "regex" and not case.required_regex:
        reasons.append("regex verification requires required_regex")
    elif case.verification_kind == "json_schema":
        reasons.extend(_json_schema_reasons(case, text))
    elif case.verification_kind == "file_exists":
        reasons.extend(_file_exists_reasons(case, artifact_root))
    elif case.verification_kind == "contains" and not (
        case.required_substrings or case.forbidden_substrings or case.required_regex
    ):
        return SkillEvalResult(
            case_id=case.case_id,
            skill_name=case.skill_name,
            status="manual_review",
            score=0.0,
            reasons=("contains verification has no deterministic checks",),
            used_tools=output.used_tools,
        )
    elif case.verification_kind == "manual_review" and not reasons:
        return SkillEvalResult(
            case_id=case.case_id,
            skill_name=case.skill_name,
            status="manual_review",
            score=0.0,
            reasons=("manual review required",),
            used_tools=output.used_tools,
        )

    if reasons:
        return SkillEvalResult(
            case_id=case.case_id,
            skill_name=case.skill_name,
            status="failed",
            score=0.0,
            reasons=tuple(reasons),
            used_tools=output.used_tools,
        )
    return SkillEvalResult(
        case_id=case.case_id,
        skill_name=case.skill_name,
        status="passed",
        score=1.0,
        reasons=("all deterministic checks passed",),
        used_tools=output.used_tools,
    )


def run_skill_eval_cases(
    cases: Sequence[SkillEvalCase],
    *,
    outputs: Mapping[str, SkillEvalOutput] | None = None,
    run_id: str = "skill-eval-run",
    artifact_root: str | Path | None = None,
    warnings: Sequence[str] = (),
) -> dict[str, Any]:
    outputs = outputs or {}
    results = [
        evaluate_skill_eval_case(case, outputs.get(case.case_id), artifact_root=artifact_root)
        for case in cases
    ]
    summary: dict[str, Any] = {"passed": 0, "failed": 0, "manual_review": 0, "not_run": 0}
    for result in results:
        summary[result.status] = summary.get(result.status, 0) + 1
    summary.update(
        {
            "total_cases": len(cases),
            "score": sum(result.score for result in results),
            "warnings": list(warnings),
        }
    )
    return {
        "schema_version": _SCHEMA_VERSION,
        "run_id": run_id,
        "summary": summary,
        "results": [result.to_dict() for result in results],
    }


def format_skill_eval_run_markdown(report: Mapping[str, Any]) -> str:
    summary = report.get("summary") or {}
    lines = [
        f"# SkillEval run: {report.get('run_id')}",
        "",
        f"- total: {summary.get('total_cases', 0)}",
        f"- passed: {summary.get('passed', 0)}",
        f"- failed: {summary.get('failed', 0)}",
        f"- manual_review: {summary.get('manual_review', 0)}",
        f"- not_run: {summary.get('not_run', 0)}",
        "",
        "## Results",
    ]
    for result in report.get("results") or []:
        lines.append(f"- `{result.get('case_id')}`: {result.get('status')} ({result.get('score')})")
        for reason in result.get("reasons") or []:
            lines.append(f"  - {reason}")
    return "\n".join(lines).rstrip() + "\n"


def write_skill_eval_artifacts(report: Mapping[str, Any], artifact_dir: str | Path) -> dict[str, Path]:
    """Write report artifacts to an explicit directory and return their paths."""
    target = Path(artifact_dir)
    target.mkdir(parents=True, exist_ok=True)
    json_path = target / "report.json"
    markdown_path = target / "report.md"
    json_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    markdown_text = format_skill_eval_run_markdown(report)
    for path, text in ((json_path, json_text), (markdown_path, markdown_text)):
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=target, prefix=f".{path.name}.", delete=False
        ) as tmp:
            tmp.write(text)
            tmp_path = Path(tmp.name)
        tmp_path.replace(path)
    return {"json": json_path, "markdown": markdown_path}


def format_markdown_report(report: Mapping[str, Any]) -> str:
    """Render a compact Telegram/terminal-friendly Markdown report."""
    summary = report.get("summary") or {}
    lines = [
        "# SkillEval candidate report",
        "",
        f"- usage records: {summary.get('usage_record_count', 0)}",
        f"- insights skills: {summary.get('insights_skill_count', 0)}",
        f"- trace seeds: {summary.get('trace_seed_count', 0)}",
        f"- candidates: {summary.get('candidate_count', 0)}",
    ]
    warnings = summary.get("warnings") or []
    if warnings:
        lines.append(f"- warnings: {', '.join(str(item) for item in warnings)}")
    lines.append("")

    for candidate in report.get("candidates") or []:
        signals = candidate.get("signals") or {}
        lines.append(f"## {candidate.get('rank')}. {candidate.get('skill')} — score {candidate.get('score')}")
        lines.append(
            "- signals: "
            f"use={signals.get('use_count', 0)}, "
            f"view={signals.get('view_count', 0)}, "
            f"patch={signals.get('patch_count', 0)}, "
            f"insights_edit={signals.get('insights_manage_count', 0)}, "
            f"trace={signals.get('trace_seed_count', 0)}"
        )
        for reason in candidate.get("reasons") or []:
            lines.append(f"- reason: {reason}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _default_usage_path() -> Path:
    from hermes_constants import get_hermes_home

    return get_hermes_home() / "skills" / ".usage.json"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a read-only SkillEval report.")
    parser.add_argument("--usage-path", type=Path, default=None, help="Path to skills/.usage.json")
    parser.add_argument("--trace-seed-path", type=Path, default=None, help="Path to memory-retrieval eval seeds JSONL")
    parser.add_argument("--insights-json", type=Path, default=None, help="Optional InsightsEngine.generate() JSON file")
    parser.add_argument("--limit", type=int, default=10, help="Maximum candidates to print")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--cases", type=Path, default=None, help="SkillEval cases JSONL; enables run mode")
    parser.add_argument("--outputs", type=Path, default=None, help="Captured outputs JSONL for run mode")
    parser.add_argument("--artifact-dir", type=Path, default=None, help="Optional directory for report.json/report.md")
    parser.add_argument("--run-id", default="skill-eval-run", help="Run identifier for case evaluation")
    parser.add_argument("--skill-name", default=None, help="Filter cases to one skill in run mode")
    args = parser.parse_args(argv)

    if args.cases is not None:
        cases, case_warnings = load_eval_cases_jsonl(args.cases, skill_name=args.skill_name)
        outputs: dict[str, SkillEvalOutput] = {}
        output_warnings: list[str] = []
        if args.outputs is not None:
            outputs, output_warnings = load_eval_outputs_jsonl(args.outputs)
        report = run_skill_eval_cases(
            cases,
            outputs=outputs,
            run_id=args.run_id,
            artifact_root=args.artifact_dir,
            warnings=case_warnings + output_warnings,
        )
        if args.artifact_dir is not None:
            write_skill_eval_artifacts(report, args.artifact_dir)
        if args.format == "markdown":
            print(format_skill_eval_run_markdown(report), end="")
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    report = generate_skill_eval_report(
        usage_path=args.usage_path or _default_usage_path(),
        insights_path=args.insights_json,
        trace_seed_path=args.trace_seed_path,
        limit=args.limit,
    )
    if args.format == "markdown":
        print(format_markdown_report(report), end="")
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised manually
    raise SystemExit(main())
