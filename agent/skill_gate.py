"""Pure SkillGate acceptance policy for report-first skill optimization."""

from __future__ import annotations

from typing import Any, Iterable, Mapping


def _count(summary: Mapping[str, Any], key: str) -> int:
    try:
        return int(summary.get(key) or 0)
    except (TypeError, ValueError):
        return 0


def evaluate_skill_gate(
    *,
    baseline_summary: Mapping[str, Any],
    candidate_summary: Mapping[str, Any],
    candidate_results: Iterable[Mapping[str, Any]] | None = None,
    protected_case_ids: set[str] | frozenset[str] | None = None,
    min_pass_improvement: int = 1,
) -> dict[str, Any]:
    """Decide whether a candidate skill result beats the baseline.

    Conservative defaults:
    - protected-case regression always rejects;
    - more failures than baseline rejects;
    - equal score rejects rather than auto-accepting.
    """
    protected = set(protected_case_ids or set())
    reasons: list[str] = []

    if protected:
        results_by_case = {
            str(result.get("case_id") or ""): str(result.get("status") or "")
            for result in (candidate_results or ())
        }
        for case_id in sorted(protected):
            status = results_by_case.get(case_id)
            if status is None:
                reasons.append(f"protected case missing: {case_id}")
            elif status != "passed":
                reasons.append(f"protected case not passed: {case_id}")

    baseline_passed = _count(baseline_summary, "passed")
    baseline_failed = _count(baseline_summary, "failed")
    candidate_passed = _count(candidate_summary, "passed")
    candidate_failed = _count(candidate_summary, "failed")

    pass_delta = candidate_passed - baseline_passed
    fail_delta = candidate_failed - baseline_failed

    if fail_delta > 0:
        reasons.append(f"candidate has {fail_delta} more failed cases")
    if pass_delta < min_pass_improvement:
        reasons.append("no strict improvement")

    if reasons:
        return {
            "accepted": False,
            "decision": "reject",
            "pass_delta": pass_delta,
            "fail_delta": fail_delta,
            "reasons": reasons,
        }

    return {
        "accepted": True,
        "decision": "accept_new_best",
        "pass_delta": pass_delta,
        "fail_delta": fail_delta,
        "reasons": ["strict improvement without regression"],
    }
