import json

from agent.memory_bridge import (
    maybe_mirror_builtin_memory_write,
    memory_tool_result_succeeded,
)


class RecordingManager:
    def __init__(self):
        self.calls = []

    def on_memory_write(self, action, target, content, metadata=None):
        self.calls.append((action, target, content, metadata or {}))


class Agent:
    def __init__(self):
        self._memory_manager = RecordingManager()

    def _build_memory_write_metadata(self, *, task_id=None, tool_call_id=None):
        return {
            "task_id": task_id,
            "tool_call_id": tool_call_id,
            "source": "test",
        }


def test_memory_tool_result_succeeded_requires_success_and_change():
    assert memory_tool_result_succeeded(json.dumps({"success": True})) is True
    assert memory_tool_result_succeeded(json.dumps({"success": True, "changed": True})) is True
    assert memory_tool_result_succeeded(json.dumps({"success": True, "changed": False})) is False
    assert memory_tool_result_succeeded(json.dumps({"success": False, "changed": True})) is False
    assert memory_tool_result_succeeded("not json") is False


def test_memory_bridge_mirrors_successful_changed_writes_only():
    agent = Agent()

    maybe_mirror_builtin_memory_write(
        agent,
        {"action": "add", "target": "user", "content": "User prefers Korean"},
        json.dumps({"success": True, "changed": True}),
        task_id="task-1",
        tool_call_id="tool-1",
    )
    maybe_mirror_builtin_memory_write(
        agent,
        {"action": "add", "target": "user", "content": "duplicate"},
        json.dumps({"success": True, "changed": False}),
        task_id="task-2",
        tool_call_id="tool-2",
    )
    maybe_mirror_builtin_memory_write(
        agent,
        {"action": "delete", "target": "user", "content": "ignored"},
        json.dumps({"success": True, "changed": True}),
        task_id="task-3",
        tool_call_id="tool-3",
    )

    assert agent._memory_manager.calls == [
        (
            "add",
            "user",
            "User prefers Korean",
            {"task_id": "task-1", "tool_call_id": "tool-1", "source": "test"},
        )
    ]


def test_memory_bridge_is_noop_without_manager():
    agent = object()

    assert (
        maybe_mirror_builtin_memory_write(
            agent,
            {"action": "add", "target": "user", "content": "x"},
            json.dumps({"success": True}),
            task_id="task",
            tool_call_id="tool",
        )
        is False
    )
