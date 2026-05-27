"""Tool-call context and resolved-tool snapshots.

This module owns the session-local tool view used by nested dispatch paths.
The process-wide last-resolved snapshot is kept only as a compatibility
surface for legacy callers that still need to save and restore a tool view.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Iterator, Optional, Sequence


_current_enabled_tools: ContextVar[Optional[tuple[str, ...]]] = ContextVar(
    "current_enabled_tools",
    default=None,
)
_last_resolved_tool_names: list[str] = []


def push_enabled_tools(enabled_tools: Optional[Sequence[str]]) -> Optional[Token]:
    """Bind enabled tools for nested dispatch, returning a reset token."""
    if enabled_tools is None:
        return None
    return _current_enabled_tools.set(tuple(str(name) for name in enabled_tools))


def reset_enabled_tools(token: Optional[Token]) -> None:
    """Reset a binding created by :func:`push_enabled_tools`."""
    if token is not None:
        _current_enabled_tools.reset(token)


@contextmanager
def bind_enabled_tools(enabled_tools: Optional[Sequence[str]]) -> Iterator[None]:
    """Context manager for temporarily binding enabled tools."""
    token = push_enabled_tools(enabled_tools)
    try:
        yield
    finally:
        reset_enabled_tools(token)


def get_bound_enabled_tools() -> Optional[list[str]]:
    """Return the current context-local tool view, if one is bound."""
    names = _current_enabled_tools.get()
    return list(names) if names is not None else None


def resolve_execute_code_enabled_tools(
    explicit_enabled_tools: Optional[Sequence[str]],
) -> Optional[list[str]]:
    """Return the sandbox tool view for execute_code.

    Explicit arguments win. If omitted, nested calls inherit only the
    context-local binding. No process-global fallback is consulted.
    """
    if explicit_enabled_tools is not None:
        return list(explicit_enabled_tools)
    return get_bound_enabled_tools()


def set_last_resolved_tool_names(names: Sequence[str] | None) -> list[str]:
    """Replace the compatibility last-resolved tool snapshot."""
    global _last_resolved_tool_names
    _last_resolved_tool_names = [str(name) for name in (names or [])]
    return list(_last_resolved_tool_names)


def get_last_resolved_tool_names() -> list[str]:
    """Return a copy of the compatibility last-resolved tool snapshot."""
    return list(_last_resolved_tool_names)
