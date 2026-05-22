from agent.status_board import build_status_board, render_status_board_markdown


def test_status_board_counts_subagents_and_processes():
    board = build_status_board(
        subagents=[
            {"subagent_id": "sub-1", "status": "running", "goal": "review patch"},
            {"subagent_id": "sub-2", "status": "blocked", "goal": "wait approval"},
            {"subagent_id": "sub-3", "status": "finished", "goal": "done"},
        ],
        processes=[
            {"session_id": "proc-1", "status": "running", "command": "pytest", "uptime_seconds": 90},
            {"session_id": "proc-2", "status": "exited", "exit_code": 1, "command": "build"},
        ],
    )

    assert board["totals"] == {"subagents": 3, "processes": 2}
    assert board["counts"]["working"] == 2
    assert board["counts"]["blocked"] == 1
    assert board["counts"]["done"] == 1
    assert board["counts"]["failed"] == 1
    assert board["headline"] == "5 tracked: 2 working / 1 blocked / 1 done / 1 failed"


def test_status_board_markdown_is_compact_and_actionable():
    board = build_status_board(
        subagents=[{"subagent_id": "sub-1", "status": "running", "goal": "review patch"}],
        processes=[{"session_id": "proc-1", "status": "running", "command": "pytest -q", "uptime_seconds": 61}],
    )

    markdown = render_status_board_markdown(board, max_items=2)

    assert "2 working" in markdown
    assert "sub-1" in markdown
    assert "proc-1" in markdown
    assert "1m 1s" in markdown
