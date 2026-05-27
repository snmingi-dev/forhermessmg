"""Typed SkillEval schemas and JSONL helpers.

The SkillEval layer is deliberately stdlib-only and side-effect-light.  These
objects describe cases, outputs, and results; execution/reporting lives in
``agent.skill_eval_runner``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = 1
VALID_VERIFICATION_KINDS = {
    "exact",
    "contains",
    "regex",
    "json_schema",
    "file_exists",
    "manual_review",
}


def _required_str(data: Mapping[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing required string field: {key}")
    return value.strip()


def _optional_str(data: Mapping[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"field must be a string: {key}")
    return value


def _str_tuple(data: Mapping[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key) or ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, Sequence):
        raise ValueError(f"field must be a string list: {key}")
    result = tuple(str(item).strip() for item in value if str(item).strip())
    return result


def _mapping_or_none(data: Mapping[str, Any], key: str) -> dict[str, Any] | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ValueError(f"field must be an object: {key}")
    return dict(value)


@dataclass(frozen=True)
class SkillEvalCase:
    case_id: str
    skill_name: str
    task_prompt: str
    expected_route: str
    success_criteria: str
    verification_kind: str = "manual_review"
    allowed_tools: tuple[str, ...] = ()
    forbidden_tools: tuple[str, ...] = ()
    required_substrings: tuple[str, ...] = ()
    forbidden_substrings: tuple[str, ...] = ()
    required_regex: tuple[str, ...] = ()
    expected_output: str | None = None
    expected_files: tuple[str, ...] = ()
    json_schema: dict[str, Any] | None = None
    notes: str | None = None
    schema_version: int = SCHEMA_VERSION

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SkillEvalCase":
        verification_kind = str(data.get("verification_kind") or "manual_review").strip()
        if verification_kind not in VALID_VERIFICATION_KINDS:
            raise ValueError(f"unsupported verification_kind: {verification_kind}")
        expected_output = _optional_str(data, "expected_output")
        required_regex = _str_tuple(data, "required_regex")
        expected_files = _str_tuple(data, "expected_files")
        if verification_kind == "exact" and expected_output is None:
            raise ValueError("exact verification requires expected_output")
        if verification_kind == "regex" and not required_regex:
            raise ValueError("regex verification requires required_regex")
        if verification_kind == "file_exists" and not expected_files:
            raise ValueError("file_exists verification requires expected_files")
        return cls(
            schema_version=int(data.get("schema_version") or SCHEMA_VERSION),
            case_id=_required_str(data, "case_id"),
            skill_name=_required_str(data, "skill_name"),
            task_prompt=_required_str(data, "task_prompt"),
            expected_route=_required_str(data, "expected_route"),
            success_criteria=_required_str(data, "success_criteria"),
            verification_kind=verification_kind,
            allowed_tools=_str_tuple(data, "allowed_tools"),
            forbidden_tools=_str_tuple(data, "forbidden_tools"),
            required_substrings=_str_tuple(data, "required_substrings"),
            forbidden_substrings=_str_tuple(data, "forbidden_substrings"),
            required_regex=required_regex,
            expected_output=expected_output,
            expected_files=expected_files,
            json_schema=_mapping_or_none(data, "json_schema"),
            notes=_optional_str(data, "notes"),
        )

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "schema_version": self.schema_version,
            "case_id": self.case_id,
            "skill_name": self.skill_name,
            "task_prompt": self.task_prompt,
            "expected_route": self.expected_route,
            "success_criteria": self.success_criteria,
            "verification_kind": self.verification_kind,
            "allowed_tools": list(self.allowed_tools),
            "forbidden_tools": list(self.forbidden_tools),
            "required_substrings": list(self.required_substrings),
            "forbidden_substrings": list(self.forbidden_substrings),
            "required_regex": list(self.required_regex),
            "expected_files": list(self.expected_files),
        }
        if self.expected_output is not None:
            data["expected_output"] = self.expected_output
        if self.json_schema is not None:
            data["json_schema"] = self.json_schema
        if self.notes is not None:
            data["notes"] = self.notes
        return data


@dataclass(frozen=True)
class SkillEvalOutput:
    case_id: str
    output: str
    used_tools: tuple[str, ...] = ()
    artifacts: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SkillEvalOutput":
        artifacts = data.get("artifacts") or {}
        if not isinstance(artifacts, Mapping):
            raise ValueError("field must be an object: artifacts")
        return cls(
            case_id=_required_str(data, "case_id"),
            output=str(data.get("output") or ""),
            used_tools=_str_tuple(data, "used_tools"),
            artifacts=dict(artifacts),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "output": self.output,
            "used_tools": list(self.used_tools),
            "artifacts": self.artifacts,
        }


@dataclass(frozen=True)
class SkillEvalResult:
    case_id: str
    skill_name: str
    status: str
    score: float
    reasons: tuple[str, ...]
    used_tools: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "skill_name": self.skill_name,
            "status": self.status,
            "score": self.score,
            "reasons": list(self.reasons),
            "used_tools": list(self.used_tools),
        }


def load_eval_cases_jsonl(path: str | Path, *, skill_name: str | None = None) -> tuple[list[SkillEvalCase], list[str]]:
    file_path = Path(path)
    cases: list[SkillEvalCase] = []
    warnings: list[str] = []
    for line_no, line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            row = json.loads(stripped)
            if not isinstance(row, Mapping):
                raise ValueError("row is not an object")
            case = SkillEvalCase.from_dict(row)
        except json.JSONDecodeError:
            warnings.append(f"invalid_eval_case_jsonl_line:{line_no}")
            continue
        except ValueError as exc:
            warnings.append(f"invalid_eval_case_line:{line_no}:{exc}")
            continue
        if skill_name is not None and case.skill_name != skill_name:
            continue
        cases.append(case)
    return cases, warnings


def load_eval_outputs_jsonl(path: str | Path) -> tuple[dict[str, SkillEvalOutput], list[str]]:
    file_path = Path(path)
    outputs: dict[str, SkillEvalOutput] = {}
    warnings: list[str] = []
    for line_no, line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            row = json.loads(stripped)
            if not isinstance(row, Mapping):
                raise ValueError("row is not an object")
            output = SkillEvalOutput.from_dict(row)
        except json.JSONDecodeError:
            warnings.append(f"invalid_eval_output_jsonl_line:{line_no}")
            continue
        except ValueError as exc:
            warnings.append(f"invalid_eval_output_line:{line_no}:{exc}")
            continue
        outputs[output.case_id] = output
    return outputs, warnings
