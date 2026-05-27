"""Built-in memory tool to external memory-provider bridge."""

from __future__ import annotations

import json
import logging
from typing import Any, Mapping, Optional


logger = logging.getLogger(__name__)


def memory_tool_result_succeeded(result: str) -> bool:
    """Return True only when the built-in memory tool actually changed state."""
    try:
        payload = json.loads(result or "{}")
    except Exception:
        return False
    return (
        isinstance(payload, dict)
        and payload.get("success") is True
        and payload.get("changed", True) is not False
    )


def maybe_mirror_builtin_memory_write(
    agent: Any,
    function_args: Mapping[str, Any],
    function_result: str,
    *,
    task_id: Optional[str] = None,
    tool_call_id: Optional[str] = None,
) -> bool:
    """Mirror a successful built-in memory write into the external provider.

    Returns True only when a mirror call was attempted and completed. Failed,
    duplicate/no-op, missing-manager, or non-write actions return False.
    """
    manager = getattr(agent, "_memory_manager", None)
    if manager is None:
        return False

    action = function_args.get("action")
    if action not in {"add", "replace"}:
        return False
    if not memory_tool_result_succeeded(function_result):
        return False

    build_metadata = getattr(agent, "_build_memory_write_metadata", None)
    metadata = {}
    if callable(build_metadata):
        metadata = build_metadata(task_id=task_id, tool_call_id=tool_call_id)

    try:
        manager.on_memory_write(
            str(action or ""),
            function_args.get("target", "memory"),
            function_args.get("content", ""),
            metadata=metadata,
        )
    except Exception:
        logger.debug("External memory mirror failed", exc_info=True)
        return False
    return True
