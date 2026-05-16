import threading
from unittest.mock import MagicMock

import run_agent


def _build_agent():
    agent = run_agent.AIAgent.__new__(run_agent.AIAgent)
    agent.session_id = "session-1"
    agent._active_children = []
    agent._active_children_lock = threading.Lock()
    agent.client = None
    return agent


def test_release_clients_records_partial_failures(monkeypatch):
    agent = _build_agent()
    child = MagicMock()
    child.release_clients.side_effect = RuntimeError("child release")
    child.close.side_effect = RuntimeError("child close")
    agent._active_children = [child]
    agent.client = MagicMock()

    monkeypatch.setattr(
        agent,
        "_close_openai_client",
        lambda client, *, reason, shared: "RuntimeError: client close",
    )

    agent.release_clients()

    assert agent.client is None
    assert {entry["step"] for entry in agent._last_cleanup_failures} == {
        "child.release_clients",
        "child.close_fallback",
        "client.close",
    }


def test_close_records_partial_failures_and_keeps_going(monkeypatch):
    agent = _build_agent()
    child = MagicMock()
    child.close.side_effect = RuntimeError("child close")
    agent._active_children = [child]
    agent.client = MagicMock()

    monkeypatch.setattr(
        "tools.process_registry.process_registry.kill_all",
        lambda task_id: (_ for _ in ()).throw(RuntimeError("kill")),
    )
    monkeypatch.setattr(
        run_agent,
        "cleanup_vm",
        lambda task_id: (_ for _ in ()).throw(RuntimeError("vm")),
    )
    monkeypatch.setattr(
        run_agent,
        "cleanup_browser",
        lambda task_id: (_ for _ in ()).throw(RuntimeError("browser")),
    )
    monkeypatch.setattr(
        agent,
        "_close_openai_client",
        lambda client, *, reason, shared: "RuntimeError: client close",
    )

    agent.close()

    assert agent.client is None
    assert {entry["step"] for entry in agent._last_cleanup_failures} == {
        "process_registry.kill_all",
        "terminal.cleanup_vm",
        "browser.cleanup_browser",
        "child.close",
        "client.close",
    }
