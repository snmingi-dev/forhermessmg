import json

from hermes_state import SessionDB
from tools.session_search_tool import session_search


def test_session_search_discovery_returns_evidence_anchor(tmp_path):
    db = SessionDB(tmp_path / "state.db")
    db.create_session("s1", source="telegram", model="test-model")
    db.append_message("s1", "user", "Start debugging auth cache")
    anchor_id = db.append_message(
        "s1",
        "assistant",
        "The root cause is the Darc-style evidence anchor bug",
        platform_message_id="tg-42",
    )
    db.append_message("s1", "user", "Thanks, ship it")

    payload = json.loads(session_search(query="evidence anchor", db=db, limit=1))

    result = payload["results"][0]
    evidence = result["evidence"]
    assert evidence["anchor"] == {
        "session_id": "s1",
        "message_id": anchor_id,
        "role": "assistant",
        "platform_message_id": "tg-42",
    }
    assert evidence["scroll"] == {"session_id": "s1", "around_message_id": anchor_id}
    assert anchor_id in evidence["window_message_ids"]
    assert evidence["bookend_start_ids"] == []
    assert evidence["bookend_end_ids"] == []


def test_session_search_scroll_returns_evidence_anchor(tmp_path):
    db = SessionDB(tmp_path / "state.db")
    db.create_session("s1", source="cli", model="test-model")
    before = db.append_message("s1", "user", "before")
    anchor_id = db.append_message("s1", "assistant", "anchor content")
    after = db.append_message("s1", "user", "after")

    payload = json.loads(
        session_search(db=db, session_id="s1", around_message_id=anchor_id, window=1)
    )

    assert payload["evidence"]["anchor"] == {
        "session_id": "s1",
        "message_id": anchor_id,
        "role": "assistant",
    }
    assert payload["evidence"]["window_message_ids"] == [before, anchor_id, after]
