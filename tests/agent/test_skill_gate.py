"""Tests for SkillGate acceptance policy."""


def test_gate_accepts_strict_improvement_without_regression():
    from agent.skill_gate import evaluate_skill_gate

    decision = evaluate_skill_gate(
        baseline_summary={"passed": 6, "failed": 2, "manual_review": 0, "not_run": 0},
        candidate_summary={"passed": 8, "failed": 1, "manual_review": 0, "not_run": 0},
    )

    assert decision["decision"] == "accept_new_best"
    assert decision["accepted"] is True


def test_gate_rejects_equal_score_by_default():
    from agent.skill_gate import evaluate_skill_gate

    decision = evaluate_skill_gate(
        baseline_summary={"passed": 6, "failed": 2},
        candidate_summary={"passed": 6, "failed": 2},
    )

    assert decision["decision"] == "reject"
    assert "no strict improvement" in decision["reasons"]


def test_gate_rejects_missing_or_nonpassing_protected_case():
    from agent.skill_gate import evaluate_skill_gate

    missing = evaluate_skill_gate(
        baseline_summary={"passed": 6, "failed": 2},
        candidate_summary={"passed": 8, "failed": 1},
        candidate_results=[{"case_id": "other", "status": "passed"}],
        protected_case_ids={"protected-1"},
    )
    assert missing["decision"] == "reject"
    assert "protected case missing: protected-1" in missing["reasons"]

    manual = evaluate_skill_gate(
        baseline_summary={"passed": 6, "failed": 2},
        candidate_summary={"passed": 8, "failed": 1},
        candidate_results=[{"case_id": "protected-1", "status": "manual_review"}],
        protected_case_ids={"protected-1"},
    )
    assert manual["decision"] == "reject"
    assert "protected case not passed: protected-1" in manual["reasons"]
