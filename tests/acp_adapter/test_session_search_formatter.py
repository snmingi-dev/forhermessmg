import json
import sys
from types import ModuleType


if "acp" not in sys.modules:
    sys.modules["acp"] = ModuleType("acp")
if "acp.schema" not in sys.modules:
    schema = ModuleType("acp.schema")
    setattr(schema, "ToolCallLocation", object)
    setattr(schema, "ToolCallStart", object)
    setattr(schema, "ToolCallProgress", object)
    setattr(schema, "ToolKind", str)
    sys.modules["acp.schema"] = schema

from acp_adapter.tools import _format_session_search_result


def test_session_search_formatter_includes_evidence_anchor_and_scroll_hint():
    payload = {
        "success": True,
        "mode": "discover",
        "query": "auth bug",
        "results": [
            {
                "session_id": "sess-1",
                "title": "Auth investigation",
                "when": "2026-05-22",
                "source": "telegram",
                "message_count": 12,
                "summary": "JWT timezone mismatch fixed.",
                "evidence": {
                    "anchor": {
                        "session_id": "sess-1",
                        "message_id": 42,
                        "role": "assistant",
                        "platform_message_id": "tg-42",
                    },
                    "scroll": {"session_id": "sess-1", "around_message_id": 42},
                },
            }
        ],
    }

    rendered = _format_session_search_result(json.dumps(payload))

    assert rendered is not None
    assert "Evidence: `sess-1#42`" in rendered
    assert "platform `tg-42`" in rendered
    assert "Scroll: `session_search(session_id=\"sess-1\", around_message_id=42)`" in rendered
