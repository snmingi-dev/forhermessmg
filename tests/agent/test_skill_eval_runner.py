"""Tests for SkillEval report-first candidate selection."""

import json
from pathlib import Path


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_skill_eval_report_ranks_high_patch_and_trace_matched_skills(tmp_path):
    from agent.skill_eval_runner import generate_skill_eval_report

    usage_path = tmp_path / ".usage.json"
    usage_path.write_text(
        json.dumps(
            {
                "capafy-publisher": {
                    "use_count": 9,
                    "view_count": 9,
                    "patch_count": 9,
                    "last_patched_at": "2026-05-27T00:00:00+00:00",
                    "state": "active",
                    "pinned": False,
                },
                "view-only": {
                    "use_count": 0,
                    "view_count": 40,
                    "patch_count": 0,
                    "state": "active",
                },
            }
        ),
        encoding="utf-8",
    )
    trace_path = tmp_path / "eval-seeds.jsonl"
    _write_jsonl(
        trace_path,
        [
            {
                "seed_id": "mre_capafy",
                "question": "capafy-publisher publish workflow failed to identify package gates",
                "expected_route": "capafy-publisher skill + report-first gate",
                "success_criteria": "produces a reviewable package checklist",
                "failure_tags": ["skill-needed", "needs-verification"],
            }
        ],
    )
    insights_report = {
        "skills": {
            "top_skills": [
                {
                    "skill": "capafy-publisher",
                    "view_count": 4,
                    "manage_count": 3,
                    "total_count": 7,
                }
            ]
        }
    }

    report = generate_skill_eval_report(
        usage_path=usage_path,
        insights_report=insights_report,
        trace_seed_path=trace_path,
        limit=5,
    )

    assert report["schema_version"] == 1
    assert report["summary"]["usage_record_count"] == 2
    assert report["summary"]["trace_seed_count"] == 1
    assert report["candidates"][0]["skill"] == "capafy-publisher"
    assert report["candidates"][0]["signals"]["patch_count"] == 9
    assert report["candidates"][0]["signals"]["trace_seed_count"] == 1
    assert any("patched 9" in reason for reason in report["candidates"][0]["reasons"])
    assert report["candidates"][0]["case_templates"]


def test_skill_eval_report_is_read_only_and_tolerates_missing_sources(tmp_path):
    from agent.skill_eval_runner import generate_skill_eval_report

    usage_path = tmp_path / "missing-usage.json"
    before = sorted(tmp_path.iterdir())

    report = generate_skill_eval_report(
        usage_path=usage_path,
        insights_report=None,
        trace_seed_path=tmp_path / "missing-seeds.jsonl",
        limit=3,
    )

    assert sorted(tmp_path.iterdir()) == before
    assert report["summary"]["usage_record_count"] == 0
    assert report["summary"]["trace_seed_count"] == 0
    assert report["candidates"] == []
    assert "missing_usage_file" in report["summary"]["warnings"]
    assert "missing_trace_seed_file" in report["summary"]["warnings"]


def test_skill_eval_report_accepts_direct_top_skills_shape(tmp_path):
    from agent.skill_eval_runner import generate_skill_eval_report

    usage_path = tmp_path / ".usage.json"
    usage_path.write_text("{}", encoding="utf-8")

    report = generate_skill_eval_report(
        usage_path=usage_path,
        insights_report={
            "top_skills": [
                {"skill": "x-writing-system", "view_count": 99, "manage_count": 46}
            ]
        },
        limit=1,
    )

    assert report["candidates"] == [
        {
            "rank": 1,
            "skill": "x-writing-system",
            "score": report["candidates"][0]["score"],
            "signals": {
                "use_count": 0,
                "view_count": 0,
                "patch_count": 0,
                "activity_count": 0,
                "insights_view_count": 99,
                "insights_manage_count": 46,
                "insights_total_count": 145,
                "trace_seed_count": 0,
                "state": None,
                "pinned": False,
                "last_activity_at": None,
            },
            "reasons": [
                "recent session insights: 99 skill_view loads, 46 skill_manage edits",
                "high recent edit pressure from insights",
            ],
            "case_templates": report["candidates"][0]["case_templates"],
        }
    ]


def test_explicit_empty_inputs_do_not_fall_back_to_paths(tmp_path):
    from agent.skill_eval_runner import generate_skill_eval_report

    usage_path = tmp_path / ".usage.json"
    usage_path.write_text(
        json.dumps({"should-not-load": {"patch_count": 99}}), encoding="utf-8"
    )
    trace_path = tmp_path / "seeds.jsonl"
    _write_jsonl(trace_path, [{"skill": "should-not-load", "seed_id": "x"}])

    report = generate_skill_eval_report(
        usage_path=usage_path,
        usage_records={},
        trace_seed_path=trace_path,
        trace_seeds=[],
        insights_report={"top_skills": []},
    )

    assert report["summary"]["usage_record_count"] == 0
    assert report["summary"]["trace_seed_count"] == 0
    assert report["summary"]["warnings"] == []
    assert report["candidates"] == []


def test_invalid_insights_json_path_becomes_warning(tmp_path):
    from agent.skill_eval_runner import generate_skill_eval_report

    insights_path = tmp_path / "insights.json"
    insights_path.write_text("{ not json", encoding="utf-8")

    report = generate_skill_eval_report(
        usage_records={},
        trace_seeds=[],
        insights_path=insights_path,
    )

    assert report["summary"]["insights_skill_count"] == 0
    assert "invalid_insights_json_file" in report["summary"]["warnings"]
    assert report["candidates"] == []
