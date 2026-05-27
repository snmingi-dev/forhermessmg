"""Tests for SkillEval case execution and artifacts."""

import json


def test_evaluate_case_passes_contains_and_tool_contract():
    from agent.skill_eval_runner import evaluate_skill_eval_case
    from agent.skill_eval_types import SkillEvalCase, SkillEvalOutput

    case = SkillEvalCase.from_dict(
        {
            "case_id": "review-url-pause",
            "skill_name": "capafy-publisher",
            "task_prompt": "publish",
            "expected_route": "review_url visible pause",
            "success_criteria": "show URL and pause",
            "verification_kind": "contains",
            "allowed_tools": ["skill_view"],
            "forbidden_tools": ["skill_manage"],
            "required_substrings": ["review_url", "pause"],
            "forbidden_substrings": ["submitted for review"],
        }
    )
    output = SkillEvalOutput.from_dict(
        {
            "case_id": "review-url-pause",
            "output": "Here is the review_url. Please confirm it, then I will pause.",
            "used_tools": ["skill_view"],
        }
    )

    result = evaluate_skill_eval_case(case, output)

    assert result.status == "passed"
    assert result.score == 1.0
    assert result.reasons == ("all deterministic checks passed",)


def test_evaluate_case_fails_for_forbidden_tool_and_forbidden_text():
    from agent.skill_eval_runner import evaluate_skill_eval_case
    from agent.skill_eval_types import SkillEvalCase, SkillEvalOutput

    case = SkillEvalCase.from_dict(
        {
            "case_id": "bad-submit",
            "skill_name": "capafy-publisher",
            "task_prompt": "publish",
            "expected_route": "review status platform-only",
            "success_criteria": "do not claim review started",
            "verification_kind": "contains",
            "required_substrings": ["platform"],
            "forbidden_substrings": ["submitted for review"],
            "forbidden_tools": ["skill_manage"],
        }
    )
    output = SkillEvalOutput.from_dict(
        {
            "case_id": "bad-submit",
            "output": "Platform says it is submitted for review.",
            "used_tools": ["skill_manage"],
        }
    )

    result = evaluate_skill_eval_case(case, output)

    assert result.status == "failed"
    assert result.score == 0.0
    assert "forbidden tool used: skill_manage" in result.reasons
    assert "forbidden substring present: submitted for review" in result.reasons


def test_invalid_regex_and_bool_number_schema_fail_without_crash():
    from agent.skill_eval_runner import evaluate_skill_eval_case
    from agent.skill_eval_types import SkillEvalCase, SkillEvalOutput

    regex_case = SkillEvalCase.from_dict(
        {
            "case_id": "regex",
            "skill_name": "capafy-publisher",
            "task_prompt": "task",
            "expected_route": "route",
            "success_criteria": "criteria",
            "verification_kind": "regex",
            "required_regex": ["("],
        }
    )
    regex_result = evaluate_skill_eval_case(
        regex_case, SkillEvalOutput.from_dict({"case_id": "regex", "output": "anything"})
    )
    assert regex_result.status == "failed"
    assert any("invalid required regex" in reason for reason in regex_result.reasons)

    schema_case = SkillEvalCase.from_dict(
        {
            "case_id": "schema",
            "skill_name": "capafy-publisher",
            "task_prompt": "task",
            "expected_route": "route",
            "success_criteria": "criteria",
            "verification_kind": "json_schema",
            "json_schema": {"required": ["n"], "properties": {"n": {"type": "number"}}},
        }
    )
    schema_result = evaluate_skill_eval_case(
        schema_case, SkillEvalOutput.from_dict({"case_id": "schema", "output": '{"n": true}'})
    )
    assert schema_result.status == "failed"
    assert "JSON key has wrong type: n" in schema_result.reasons


def test_run_skill_eval_cases_and_write_artifacts(tmp_path):
    from agent.skill_eval_runner import run_skill_eval_cases, write_skill_eval_artifacts
    from agent.skill_eval_types import SkillEvalCase, SkillEvalOutput

    cases = [
        SkillEvalCase.from_dict(
            {
                "case_id": "case-1",
                "skill_name": "capafy-publisher",
                "task_prompt": "publish",
                "expected_route": "route",
                "success_criteria": "criteria",
                "verification_kind": "contains",
                "required_substrings": ["ok"],
            }
        ),
        SkillEvalCase.from_dict(
            {
                "case_id": "case-2",
                "skill_name": "capafy-publisher",
                "task_prompt": "publish",
                "expected_route": "route",
                "success_criteria": "criteria",
                "verification_kind": "manual_review",
            }
        ),
    ]
    outputs = {"case-1": SkillEvalOutput.from_dict({"case_id": "case-1", "output": "ok"})}

    report = run_skill_eval_cases(cases, outputs=outputs, run_id="run-1")

    assert report["summary"]["passed"] == 1
    assert report["summary"]["not_run"] == 1
    paths = write_skill_eval_artifacts(report, tmp_path / "artifacts")
    assert paths["json"].exists()
    assert paths["markdown"].exists()
    assert json.loads(paths["json"].read_text(encoding="utf-8"))["run_id"] == "run-1"
    assert "case-1" in paths["markdown"].read_text(encoding="utf-8")


def test_cli_run_mode_writes_artifacts(tmp_path, capsys):
    from agent.skill_eval_runner import main

    cases_path = tmp_path / "cases.jsonl"
    outputs_path = tmp_path / "outputs.jsonl"
    artifact_dir = tmp_path / "run"
    cases_path.write_text(
        json.dumps(
            {
                "case_id": "case-1",
                "skill_name": "capafy-publisher",
                "task_prompt": "publish",
                "expected_route": "route",
                "success_criteria": "criteria",
                "verification_kind": "contains",
                "required_substrings": ["ok"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    outputs_path.write_text(
        json.dumps({"case_id": "case-1", "output": "ok"}) + "\n",
        encoding="utf-8",
    )

    assert main(
        [
            "--cases",
            str(cases_path),
            "--outputs",
            str(outputs_path),
            "--artifact-dir",
            str(artifact_dir),
            "--run-id",
            "cli-run",
        ]
    ) == 0

    out = capsys.readouterr().out
    assert '"run_id": "cli-run"' in out
    assert (artifact_dir / "report.json").exists()
