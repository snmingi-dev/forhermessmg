"""Pure result helpers for delegate/subagent execution."""

from __future__ import annotations

import json
from typing import Any, Callable, Mapping


def classify_subagent_result(result: Mapping[str, Any]) -> tuple[str, str]:
    """Return ``(status, exit_reason)`` for a child conversation result."""
    interrupted = bool(result.get("interrupted", False))
    completed = bool(result.get("completed", False))
    summary = result.get("final_response") or ""

    if interrupted:
        return "interrupted", "interrupted"
    if completed:
        return "completed", "completed"
    if summary:
        return "incomplete", "max_iterations"
    return "failed", "max_iterations"


def _default_error_detector(content: str) -> bool:
    try:
        parsed = json.loads(content)
    except Exception:
        return "error" in str(content).lower()
    if isinstance(parsed, dict):
        return bool(parsed.get("error") or parsed.get("success") is False)
    return False


def build_subagent_tool_trace(
    messages: list[dict[str, Any]],
    *,
    is_error_output: Callable[[str], bool] | None = None,
) -> list[dict[str, Any]]:
    """Build a compact tool trace from child conversation messages."""
    detect_error = is_error_output or _default_error_detector
    tool_trace: list[dict[str, Any]] = []
    trace_by_id: dict[str, dict[str, Any]] = {}

    for msg in messages or []:
        if not isinstance(msg, dict):
            continue
        if msg.get("role") == "assistant":
            for tc in msg.get("tool_calls") or []:
                fn = tc.get("function", {})
                entry = {
                    "tool": fn.get("name", "unknown"),
                    "args_bytes": len(fn.get("arguments", "")),
                }
                tool_trace.append(entry)
                tc_id = tc.get("id")
                if tc_id:
                    trace_by_id[tc_id] = entry
        elif msg.get("role") == "tool":
            content = msg.get("content", "")
            result_meta = {
                "result_bytes": len(content),
                "status": "error" if detect_error(content) else "ok",
            }
            tc_id = msg.get("tool_call_id")
            target = trace_by_id.get(tc_id) if tc_id else None
            if target is not None:
                target.update(result_meta)
            elif tool_trace:
                tool_trace[-1].update(result_meta)

    return tool_trace
