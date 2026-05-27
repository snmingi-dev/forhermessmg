from agent.tool_call_context import (
    bind_enabled_tools,
    get_bound_enabled_tools,
    get_last_resolved_tool_names,
    resolve_execute_code_enabled_tools,
    set_last_resolved_tool_names,
)


def test_enabled_tool_binding_restores_previous_context():
    assert get_bound_enabled_tools() is None

    with bind_enabled_tools(["terminal", "read_file"]):
        assert get_bound_enabled_tools() == ["terminal", "read_file"]
        assert resolve_execute_code_enabled_tools(None) == ["terminal", "read_file"]

    assert get_bound_enabled_tools() is None
    assert resolve_execute_code_enabled_tools(None) is None


def test_execute_code_resolution_prefers_explicit_tools():
    with bind_enabled_tools(["terminal"]):
        assert resolve_execute_code_enabled_tools(["read_file"]) == ["read_file"]


def test_last_resolved_tool_names_are_copied():
    original = ["terminal", "read_file"]
    set_last_resolved_tool_names(original)
    original.append("web_search")

    snapshot = get_last_resolved_tool_names()
    assert snapshot == ["terminal", "read_file"]

    snapshot.append("write_file")
    assert get_last_resolved_tool_names() == ["terminal", "read_file"]
