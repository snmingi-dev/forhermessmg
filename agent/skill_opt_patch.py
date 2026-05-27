"""Report-only patch proposal primitives for SkillOpt-style loops.

This module never writes skill files.  It validates and previews small textual
edits so a later gated path can hand the proposal to ``skill_manage`` only after
human approval.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Iterable

_VALID_OPERATIONS = {"append", "insert_after", "replace", "delete"}
_SECRET_ASSIGNMENT_RE = re.compile(
    r"(?i)\b(api[_-]?key|secret|password|token|passwd)\b\s*[:=]\s*['\"][^'\"]{6,}['\"]"
)


@dataclass(frozen=True)
class SkillEdit:
    operation: str
    target_file: str = "SKILL.md"
    anchor: str | None = None
    old_text: str | None = None
    new_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = {
            "operation": self.operation,
            "target_file": self.target_file,
            "new_text": self.new_text,
        }
        if self.anchor is not None:
            data["anchor"] = self.anchor
        if self.old_text is not None:
            data["old_text"] = self.old_text
        return data


@dataclass(frozen=True)
class SkillPatchProposal:
    skill_name: str
    rationale: str
    edits: tuple[SkillEdit, ...]
    verification_steps: tuple[str, ...] = ()

    def to_markdown(self) -> str:
        lines = [
            f"# Skill patch proposal: {self.skill_name}",
            "",
            f"- rationale: {self.rationale}",
            "",
            "## Edits",
        ]
        for index, edit in enumerate(self.edits, start=1):
            lines.extend(
                [
                    f"### {index}. `{edit.operation}` `{edit.target_file}`",
                    f"- anchor: {edit.anchor or '(none)' }",
                    f"- old_text: {edit.old_text or '(none)' }",
                    "```text",
                    edit.new_text,
                    "```",
                    "",
                ]
            )
        if self.verification_steps:
            lines.append("## Verification")
            for step in self.verification_steps:
                lines.append(f"- `{step}`")
        return "\n".join(lines).rstrip() + "\n"

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_name": self.skill_name,
            "rationale": self.rationale,
            "edits": [edit.to_dict() for edit in self.edits],
            "verification_steps": list(self.verification_steps),
        }


def _target_file_is_safe(target_file: str) -> bool:
    if not target_file or target_file.startswith(('/', '\\')):
        return False
    normalized = target_file.replace("\\", "/")
    if re.match(r"^[A-Za-z]:", normalized):
        return False
    path = PurePosixPath(normalized)
    return ".." not in path.parts and path.name != ""


def _validate_edit(edit: SkillEdit) -> list[str]:
    errors: list[str] = []
    if edit.operation not in _VALID_OPERATIONS:
        errors.append(f"unsupported operation: {edit.operation}")
    if not _target_file_is_safe(edit.target_file):
        errors.append("target_file must stay inside the skill directory")
    if edit.operation == "insert_after" and not edit.anchor:
        errors.append("insert_after requires anchor")
    if edit.operation in {"replace", "delete"} and not edit.old_text:
        errors.append(f"{edit.operation} requires old_text")
    if edit.operation in {"append", "insert_after", "replace"} and not edit.new_text:
        errors.append(f"{edit.operation} requires new_text")
    if _SECRET_ASSIGNMENT_RE.search(edit.new_text or ""):
        errors.append("new_text appears to contain a secret-like assignment")
    return errors


def validate_patch_proposal(proposal: SkillPatchProposal) -> dict[str, Any]:
    errors: list[str] = []
    if not proposal.skill_name.strip():
        errors.append("skill_name is required")
    if not proposal.rationale.strip():
        errors.append("rationale is required")
    if not proposal.edits:
        errors.append("at least one edit is required")
    for edit in proposal.edits:
        errors.extend(_validate_edit(edit))
    return {"ok": not errors, "errors": errors}


def apply_edits_to_text(source: str, edits: Iterable[SkillEdit]) -> dict[str, Any]:
    """Return a preview text after applying edits, or the original on error."""
    text = source
    errors: list[str] = []
    for edit in edits:
        edit_errors = _validate_edit(edit)
        if edit_errors:
            errors.extend(edit_errors)
            break
        if edit.operation == "append":
            text = text.rstrip() + "\n" + edit.new_text
        elif edit.operation == "insert_after":
            assert edit.anchor is not None
            if edit.anchor not in text:
                errors.append("insert_after anchor not found")
                break
            text = text.replace(edit.anchor, edit.anchor + edit.new_text, 1)
        elif edit.operation == "replace":
            assert edit.old_text is not None
            count = text.count(edit.old_text)
            if count != 1:
                errors.append("replace old_text is not unique")
                break
            text = text.replace(edit.old_text, edit.new_text, 1)
        elif edit.operation == "delete":
            assert edit.old_text is not None
            count = text.count(edit.old_text)
            if count != 1:
                errors.append("delete old_text is not unique")
                break
            text = text.replace(edit.old_text, "", 1)
    if errors:
        return {"ok": False, "errors": errors, "text": source}
    return {"ok": True, "errors": [], "text": text}
