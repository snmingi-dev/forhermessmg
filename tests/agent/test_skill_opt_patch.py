"""Tests for report-only skill patch proposals."""


def test_patch_proposal_validates_anchors_and_renders_markdown():
    from agent.skill_opt_patch import SkillEdit, SkillPatchProposal, validate_patch_proposal

    proposal = SkillPatchProposal(
        skill_name="capafy-publisher",
        rationale="Add review_url expiry guard.",
        edits=(
            SkillEdit(
                operation="insert_after",
                target_file="SKILL.md",
                anchor="## Core Iron Rules",
                new_text="\nRemember review_url expires after one hour.\n",
            ),
        ),
        verification_steps=("scripts/run_tests.sh tests/agent/test_skill_eval_runner.py",),
    )

    validation = validate_patch_proposal(proposal)

    assert validation["ok"] is True
    markdown = proposal.to_markdown()
    assert "capafy-publisher" in markdown
    assert "insert_after" in markdown
    assert "review_url expires" in markdown


def test_patch_proposal_rejects_path_traversal_and_secret_like_text():
    from agent.skill_opt_patch import SkillEdit, SkillPatchProposal, validate_patch_proposal

    proposal = SkillPatchProposal(
        skill_name="bad",
        rationale="bad",
        edits=(
            SkillEdit(
                operation="append",
                target_file="../config.yaml",
                new_text='api_key = "abcdef123456"',
            ),
        ),
    )

    validation = validate_patch_proposal(proposal)

    assert validation["ok"] is False
    assert "target_file must stay inside the skill directory" in validation["errors"]
    assert "new_text appears to contain a secret-like assignment" in validation["errors"]


def test_patch_proposal_rejects_windows_drive_path():
    from agent.skill_opt_patch import SkillEdit, SkillPatchProposal, validate_patch_proposal

    proposal = SkillPatchProposal(
        skill_name="bad",
        rationale="bad",
        edits=(SkillEdit(operation="append", target_file="C:/Users/me/SKILL.md", new_text="x"),),
    )

    validation = validate_patch_proposal(proposal)

    assert validation["ok"] is False
    assert "target_file must stay inside the skill directory" in validation["errors"]


def test_apply_patch_preview_never_writes_and_requires_unique_replace():
    from agent.skill_opt_patch import SkillEdit, apply_edits_to_text

    source = "# Title\nold\nold\n"
    edit = SkillEdit(operation="replace", old_text="old", new_text="new")

    result = apply_edits_to_text(source, (edit,))

    assert result["ok"] is False
    assert "replace old_text is not unique" in result["errors"]
    assert result["text"] == source
