import logging

from agent.cleanup_report import record_cleanup_failure


def test_record_cleanup_failure_appends_structured_entry_and_logs(caplog):
    failures = []

    with caplog.at_level(logging.WARNING):
        record_cleanup_failure(
            failures,
            step="browser.cleanup_browser",
            exc=RuntimeError("browser stuck"),
            session_id="session-1",
        )

    assert failures == [
        {
            "step": "browser.cleanup_browser",
            "error": "RuntimeError: browser stuck",
        }
    ]
    assert "browser.cleanup_browser" in caplog.text
    assert "session-1" in caplog.text
