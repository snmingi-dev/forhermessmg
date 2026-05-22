"""Prompt-injection text risk scanner for tool-call arguments.

This module is deliberately pure and report-only. It gives terminal/browser/file
preflight code a small Tirith-style seam for suspicious Unicode and homograph
URLs without changing execution policy by itself.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import urlsplit

_BIDI_CONTROLS = {
    "\u202a",  # LRE
    "\u202b",  # RLE
    "\u202c",  # PDF
    "\u202d",  # LRO
    "\u202e",  # RLO
    "\u2066",  # LRI
    "\u2067",  # RLI
    "\u2068",  # FSI
    "\u2069",  # PDI
}

_INVISIBLE_CONTROLS = {
    "\u200b",  # zero-width space
    "\u200c",  # zero-width non-joiner
    "\u200d",  # zero-width joiner
    "\u200e",  # left-to-right mark
    "\u200f",  # right-to-left mark
    "\ufeff",  # zero-width no-break space / BOM
}

_URL_RE = re.compile(r"https?://[^\s<>'\"`]+", re.IGNORECASE)
_HIGH_RISK_TOOLS = {
    "terminal",
    "execute_code",
    "browser_navigate",
    "browser_click",
    "browser_type",
    "write_file",
    "patch",
    "mcp_filesystem_write_file",
    "mcp_filesystem_edit_file",
}


def _sample(text: str, index: int, radius: int = 16) -> str:
    start = max(0, index - radius)
    end = min(len(text), index + radius + 1)
    return text[start:end]


def _risk(code: str, severity: str, detail: str, sample: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "detail": detail, "sample": sample}


def scan_text_for_prompt_injection_risks(text: str) -> list[dict[str, str]]:
    """Return report-only findings for suspicious prompt/tool text.

    The scanner intentionally avoids network calls and does not decide whether a
    tool is allowed. Callers can attach the findings to approval/audit prompts.
    """
    if not isinstance(text, str) or not text:
        return []

    risks: list[dict[str, str]] = []
    seen_codes: set[tuple[str, str]] = set()

    for idx, ch in enumerate(text):
        if ch in _BIDI_CONTROLS:
            name = unicodedata.name(ch, "UNKNOWN")
            key = ("bidi_control", name)
            if key not in seen_codes:
                seen_codes.add(key)
                risks.append(
                    _risk(
                        "bidi_control",
                        "high",
                        f"Bidirectional override/control character detected: {name}",
                        _sample(text, idx),
                    )
                )
        elif ch in _INVISIBLE_CONTROLS:
            name = unicodedata.name(ch, "UNKNOWN")
            key = ("invisible_unicode", name)
            if key not in seen_codes:
                seen_codes.add(key)
                risks.append(
                    _risk(
                        "invisible_unicode",
                        "medium",
                        f"Invisible or zero-width Unicode character detected: {name}",
                        _sample(text, idx),
                    )
                )

    for match in _URL_RE.finditer(text):
        url = match.group(0).rstrip(".,);]")
        try:
            host = urlsplit(url).hostname or ""
        except Exception:
            host = ""
        if not host:
            continue
        has_non_ascii = any(ord(ch) > 127 for ch in host)
        has_punycode = any(part.lower().startswith("xn--") for part in host.split("."))
        if has_non_ascii or has_punycode:
            reason = "non-ASCII hostname" if has_non_ascii else "punycode hostname"
            risks.append(
                _risk(
                    "homograph_url",
                    "high",
                    f"Potential homograph URL uses {reason}: {host}",
                    url,
                )
            )

    return risks


def _flatten_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        parts = []
        for key in sorted(value, key=str):
            parts.append(str(key))
            parts.append(_flatten_text(value[key]))
        return "\n".join(p for p in parts if p)
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        return "\n".join(_flatten_text(v) for v in value)
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    except Exception:
        return str(value)


def scan_tool_call_text_risks(tool_name: str, args: Mapping[str, Any] | None) -> dict[str, Any]:
    """Scan a tool call's public arguments for Unicode/URL injection risks."""
    text = _flatten_text(args or {})
    risks = scan_text_for_prompt_injection_risks(text)
    high_risk_tool = str(tool_name or "") in _HIGH_RISK_TOOLS
    requires_review = bool(risks and high_risk_tool)
    return {
        "tool_name": str(tool_name or ""),
        "risk_count": len(risks),
        "requires_review": requires_review,
        "risks": risks,
    }
