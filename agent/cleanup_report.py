"""Cleanup failure reporting helpers."""

from __future__ import annotations

import logging
from typing import MutableSequence


def record_cleanup_failure(
    failures: MutableSequence[dict[str, str]],
    *,
    step: str,
    exc: Exception,
    session_id: str = "",
    logger_obj: logging.Logger | None = None,
) -> dict[str, str]:
    """Append and log one structured cleanup failure entry."""
    detail = {
        "step": step,
        "error": f"{type(exc).__name__}: {exc}",
    }
    failures.append(detail)
    log = logger_obj or logging.getLogger(__name__)
    log.warning(
        "Agent cleanup step failed (%s) session=%s error=%s",
        step,
        session_id,
        detail["error"],
    )
    return detail
