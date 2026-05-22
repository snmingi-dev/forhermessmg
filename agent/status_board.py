"""Compact status-board helpers for agents and background processes.

Pure report helper inspired by Herdr's cockpit UX. It does not own delegation,
process execution, or gateway delivery; callers pass snapshots from existing
registries and receive a compact board suitable for /agents, TUI, or Telegram.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence


def _duration(seconds: int | float | None) -> str:
    s = max(0, int(seconds or 0))
    if s < 60:
        return f"{s}s"
    mins, secs = divmod(s, 60)
    if mins < 60:
        return f"{mins}m {secs}s"
    hours, mins = divmod(mins, 60)
    return f"{hours}h {mins}m"


def _normalize_subagent_status(status: Any) -> str:
    value = str(status or "working").strip().lower()
    if value in {"running", "active", "working", "started", "in_progress"}:
        return "working"
    if value in {"blocked", "error", "failed"}:
        return "blocked" if value == "blocked" else "failed"
    if value in {"waiting", "waiting-user", "waiting_user", "paused", "queued"}:
        return "waiting-user" if value.startswith("waiting") else "queued"
    if value in {"done", "finished", "complete", "completed", "success"}:
        return "done"
    return value or "working"


def _normalize_process_status(row: Mapping[str, Any]) -> str:
    status = str(row.get("status") or "running").strip().lower()
    if status == "running":
        return "working"
    if status == "exited":
        return "done" if row.get("exit_code") in (0, None) else "failed"
    if status in {"timeout", "interrupted", "failed", "error"}:
        return "failed"
    return status


def _short(text: Any, limit: int = 96) -> str:
    value = str(text or "").replace("\n", " ").strip()
    return value if len(value) <= limit else value[: limit - 1] + "…"


def build_status_board(
    *,
    subagents: Sequence[Mapping[str, Any]] | None = None,
    processes: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a normalized, compact status board from existing snapshots."""
    subagents = list(subagents or [])
    processes = list(processes or [])
    counts = {"queued": 0, "working": 0, "blocked": 0, "waiting-user": 0, "done": 0, "failed": 0}
    items: list[dict[str, Any]] = []

    for row in subagents:
        status = _normalize_subagent_status(row.get("status"))
        counts.setdefault(status, 0)
        counts[status] += 1
        items.append(
            {
                "kind": "subagent",
                "id": row.get("subagent_id") or row.get("id") or "subagent",
                "status": status,
                "label": _short(row.get("goal") or row.get("role") or row.get("model") or "subagent"),
            }
        )

    for row in processes:
        status = _normalize_process_status(row)
        counts.setdefault(status, 0)
        counts[status] += 1
        label = _short(row.get("command") or row.get("session_id") or "process")
        if row.get("uptime_seconds") is not None and status == "working":
            label = f"{label} ({_duration(row.get('uptime_seconds'))})"
        items.append(
            {
                "kind": "process",
                "id": row.get("session_id") or row.get("id") or "process",
                "status": status,
                "label": label,
            }
        )

    total = len(subagents) + len(processes)
    visible = [("working", counts.get("working", 0)), ("blocked", counts.get("blocked", 0)), ("waiting", counts.get("waiting-user", 0)), ("queued", counts.get("queued", 0)), ("done", counts.get("done", 0)), ("failed", counts.get("failed", 0))]
    parts = [f"{count} {name}" for name, count in visible if count]
    headline = f"{total} tracked"
    if parts:
        headline += ": " + " / ".join(parts)

    return {
        "headline": headline,
        "counts": counts,
        "totals": {"subagents": len(subagents), "processes": len(processes)},
        "items": items,
    }


def render_status_board_markdown(board: Mapping[str, Any], *, max_items: int = 8) -> str:
    """Render a status board into compact Markdown for CLI/TUI/Telegram."""
    lines = [str(board.get("headline") or "0 tracked")]
    items = list(board.get("items") or [])[: max(0, int(max_items))]
    for item in items:
        lines.append(
            f"- {item.get('status', 'unknown')}: {item.get('kind', 'item')} "
            f"{item.get('id', '')} — {item.get('label', '')}".rstrip()
        )
    remaining = len(board.get("items") or []) - len(items)
    if remaining > 0:
        lines.append(f"- +{remaining} more")
    return "\n".join(lines)
