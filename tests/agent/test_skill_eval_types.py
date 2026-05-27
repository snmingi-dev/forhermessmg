"""Tests for SkillEval schema and JSONL helpers."""

import json

import pytest


def test_eval_case_from_dict_normalizes_lists_and_required_fields():
    from agent.skill_eval_types import SkillEvalCase

    case = SkillEvalCase.from_dict(
        {
            "case_id": "case-1",
            "skill_name": "capafy-publisher",
            "task_prompt": "publish this",
            "expected_route": "load capafy-publisher",
            "success_criteria": "pause for review_url",
            "verification_kind": "contains",
            "allowed_tools": ["skill_view"],
            "forbidden_tools": ["skill_manage"],
            "required_substrings": ["review_url", "pause"],
            "forbidden_substrings": ["submitted for review"],
        }
    )

    assert case.schema_version == 1
    assert case.allowed_tools == ("skill_view",)
    assert case.forbidden_tools == ("skill_manage",)
    assert case.required_substrings == ("review_url", "pause")
    assert case.to_dict()["case_id"] == "case-1"


def test_eval_case_from_dict_rejects_missing_required_fields():
    from agent.skill_eval_types import SkillEvalCase

    with pytest.raises(ValueError, match="task_prompt"):
        SkillEvalCase.from_dict(
            {
                "case_id": "case-1",
                "skill_name": "capafy-publisher",
                "expected_route": "x",
                "success_criteria": "x",
            }
        )


def test_eval_case_from_dict_rejects_invalid_verification_contracts():
    from agent.skill_eval_types import SkillEvalCase

    base = {
        "case_id": "case-1",
        "skill_name": "capafy-publisher",
        "task_prompt": "task",
        "expected_route": "route",
        "success_criteria": "criteria",
    }
    with pytest.raises(ValueError, match="exact verification requires expected_output"):
        SkillEvalCase.from_dict({**base, "verification_kind": "exact"})
    with pytest.raises(ValueError, match="regex verification requires required_regex"):
        SkillEvalCase.from_dict({**base, "verification_kind": "regex"})
    with pytest.raises(ValueError, match="file_exists verification requires expected_files"):
        SkillEvalCase.from_dict({**base, "verification_kind": "file_exists"})


def test_load_eval_cases_jsonl_filters_skill_and_reports_line_errors(tmp_path):
    from agent.skill_eval_types import load_eval_cases_jsonl

    path = tmp_path / "cases.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "case_id": "keep",
                        "skill_name": "capafy-publisher",
                        "task_prompt": "task",
                        "expected_route": "route",
                        "success_criteria": "criteria",
                    }
                ),
                json.dumps(
                    {
                        "case_id": "drop",
                        "skill_name": "other",
                        "task_prompt": "task",
                        "expected_route": "route",
                        "success_criteria": "criteria",
                    }
                ),
                "{ not json }",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    cases, warnings = load_eval_cases_jsonl(path, skill_name="capafy-publisher")

    assert [case.case_id for case in cases] == ["keep"]
    assert warnings == ["invalid_eval_case_jsonl_line:3"]


def test_eval_output_from_dict_normalizes_used_tools():
    from agent.skill_eval_types import SkillEvalOutput

    output = SkillEvalOutput.from_dict(
        {"case_id": "case-1", "output": "hello", "used_tools": ["skill_view"]}
    )

    assert output.case_id == "case-1"
    assert output.output == "hello"
    assert output.used_tools == ("skill_view",)
