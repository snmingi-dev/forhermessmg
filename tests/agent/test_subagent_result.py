from agent.subagent_result import build_subagent_tool_trace, classify_subagent_result


def test_classify_subagent_result_distinguishes_partial_summary():
    assert classify_subagent_result({"completed": True, "final_response": "done"}) == (
        "completed",
        "completed",
    )
    assert classify_subagent_result({"completed": False, "final_response": "partial"}) == (
        "incomplete",
        "max_iterations",
    )
    assert classify_subagent_result({"completed": False, "final_response": ""}) == (
        "failed",
        "max_iterations",
    )
    assert classify_subagent_result({"interrupted": True, "final_response": "partial"}) == (
        "interrupted",
        "interrupted",
    )


def test_build_subagent_tool_trace_pairs_parallel_tool_results():
    messages = [
        {
            "role": "assistant",
            "tool_calls": [
                {"id": "a", "function": {"name": "read_file", "arguments": "{\"path\":\"a\"}"}},
                {"id": "b", "function": {"name": "terminal", "arguments": "{\"command\":\"bad\"}"}},
            ],
        },
        {"role": "tool", "tool_call_id": "b", "content": "{\"error\":\"boom\"}"},
        {"role": "tool", "tool_call_id": "a", "content": "{\"ok\":true}"},
    ]

    trace = build_subagent_tool_trace(messages)

    assert trace == [
        {"tool": "read_file", "args_bytes": 12, "result_bytes": 11, "status": "ok"},
        {"tool": "terminal", "args_bytes": 17, "result_bytes": 16, "status": "error"},
    ]
