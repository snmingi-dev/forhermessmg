"""Tests for built-in memory write bridge behavior in AIAgent."""

import json

from run_agent import AIAgent
from tools.memory_tool import MemoryStore


class RecordingMemoryManager:
    def __init__(self):
        self.calls = []

    def on_memory_write(self, action, target, content, metadata=None):
        self.calls.append((action, target, content, metadata or {}))

    def has_tool(self, _name):
        return False


def _bare_agent_with_memory(store, manager):
    agent = object.__new__(AIAgent)
    agent._memory_store = store
    agent._memory_manager = manager
    agent.session_id = "sess-1"
    agent._parent_session_id = ""
    agent.platform = "cli"
    agent._memory_write_origin = "assistant_tool"
    agent._memory_write_context = "foreground"
    return agent


def test_rejected_builtin_memory_write_is_not_mirrored(monkeypatch, tmp_path):
    monkeypatch.setattr("tools.memory_tool.get_memory_dir", lambda: tmp_path)
    store = MemoryStore(memory_char_limit=500, user_char_limit=300)
    store.load_from_disk()
    manager = RecordingMemoryManager()
    agent = _bare_agent_with_memory(store, manager)

    result = AIAgent._invoke_tool(
        agent,
        "memory",
        {
            "action": "add",
            "target": "memory",
            "content": "Baseline commit f36b0f1 completed and tests passed 28/28",
        },
        effective_task_id="task-1",
        tool_call_id="tool-1",
        pre_tool_block_checked=True,
    )

    payload = json.loads(result)
    assert payload["success"] is False
    assert payload["route"] == "session_search"
    assert manager.calls == []


def test_successful_builtin_memory_write_is_mirrored(monkeypatch, tmp_path):
    monkeypatch.setattr("tools.memory_tool.get_memory_dir", lambda: tmp_path)
    store = MemoryStore(memory_char_limit=500, user_char_limit=300)
    store.load_from_disk()
    manager = RecordingMemoryManager()
    agent = _bare_agent_with_memory(store, manager)

    result = AIAgent._invoke_tool(
        agent,
        "memory",
        {
            "action": "add",
            "target": "user",
            "content": "User prefers concise Korean answers with the conclusion first",
        },
        effective_task_id="task-1",
        tool_call_id="tool-1",
        pre_tool_block_checked=True,
    )

    payload = json.loads(result)
    assert payload["success"] is True
    assert manager.calls == [
        (
            "add",
            "user",
            "User prefers concise Korean answers with the conclusion first",
            {
                "write_origin": "assistant_tool",
                "execution_context": "foreground",
                "session_id": "sess-1",
                "platform": "cli",
                "tool_name": "memory",
                "task_id": "task-1",
                "tool_call_id": "tool-1",
            },
        )
    ]


def test_duplicate_builtin_memory_write_is_not_mirrored(monkeypatch, tmp_path):
    monkeypatch.setattr("tools.memory_tool.get_memory_dir", lambda: tmp_path)
    store = MemoryStore(memory_char_limit=500, user_char_limit=300)
    store.load_from_disk()
    manager = RecordingMemoryManager()
    agent = _bare_agent_with_memory(store, manager)
    content = "User prefers concise Korean answers with the conclusion first"

    first = AIAgent._invoke_tool(
        agent,
        "memory",
        {"action": "add", "target": "user", "content": content},
        effective_task_id="task-1",
        tool_call_id="tool-1",
        pre_tool_block_checked=True,
    )
    duplicate = AIAgent._invoke_tool(
        agent,
        "memory",
        {"action": "add", "target": "user", "content": content},
        effective_task_id="task-2",
        tool_call_id="tool-2",
        pre_tool_block_checked=True,
    )

    assert json.loads(first)["changed"] is True
    assert json.loads(duplicate)["changed"] is False
    assert len(manager.calls) == 1
