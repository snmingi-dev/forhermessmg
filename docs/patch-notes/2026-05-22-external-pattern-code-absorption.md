# External pattern code absorption helpers

Date: 2026-05-22 KST
Branch: `codex/upstream-safe-sync-20260522-211950`
Base: latest `upstream/main` plus wiki/memory bridge compatibility commits.

## Scope

Implement the first four low-risk code/report seams from the upstream-safe absorption plan without replacing Hermes' existing owners.

## Implemented seams

### 1. Darc-style session evidence anchors

Files:

- `tools/session_search_tool.py`
- `tests/tools/test_session_search_evidence.py`

`session_search` discovery and scroll results now include an `evidence` block with:

- exact `{session_id, message_id, role, platform_message_id?}` anchor;
- replayable `scroll` arguments;
- `window_message_ids`;
- `bookend_start_ids` and `bookend_end_ids`.

This preserves Hermes' existing SQLite/FTS5 session store and does not add another transcript DB.

### 2. Tirith-style Unicode/homograph risk scanner

Files:

- `agent/input_risk_scanner.py`
- `tests/agent/test_input_risk_scanner.py`

Added a pure report-only scanner for:

- bidirectional override/control Unicode;
- invisible/zero-width Unicode;
- non-ASCII and punycode HTTP(S) hostnames.

`scan_tool_call_text_risks()` labels high-risk tool arguments for review but does not block execution by itself. Enforcement can be wired later into terminal/browser/file approval paths.

### 3. Spreadsheet verification helper

Files:

- `agent/spreadsheet_verification.py`
- `tests/agent/test_spreadsheet_verification.py`

Added `verify_spreadsheet_against_expected()` for CSV and XLSX expected-output checks:

- CSV cell diffs by `R{row}C{col}`;
- XLSX worksheet cell value diffs;
- XLSX formula preservation diffs.

This absorbs Spreadsheet-RL's benchmark discipline without adding RL training or spreadsheet-agent runtime.

### 4. Herdr-style compact status board

Files:

- `agent/status_board.py`
- `tests/agent/test_status_board.py`

Added pure status-board helpers:

- `build_status_board(subagents=..., processes=...)`;
- `render_status_board_markdown(board)`.

The helper normalizes existing delegate/process snapshots into queued/working/blocked/waiting-user/done/failed counts and a concise headline. It does not replace `delegate_task`, process registry, TUI, gateway, or kanban.

## Non-goals

This patch intentionally did not:

- create a new memory backend, session store, browser system, scheduler, or observability stack;
- replace Hermes `session_search`, `delegate_task`, or process registry;
- enforce Unicode/homograph findings as hard blocks;
- start spreadsheet RL training;
- add logged-in browser write automation.

## Verification

RED tests were added first and failed on missing evidence/modules. After implementation:

```bash
uv run --with pytest python -m pytest -o addopts='' \
  tests/tools/test_session_search_evidence.py \
  tests/agent/test_input_risk_scanner.py \
  tests/agent/test_spreadsheet_verification.py \
  tests/agent/test_status_board.py -q
```

Result for new seam tests: `9 passed`.

Broader adjacent verification also passed:

- session/search/security/status adjacent suite: `60 passed`.
- wiki/memory bridge suite: `45 passed`.
- gateway/session regression suite: `234 passed`.

A broader `tests/tools/test_process_registry.py` run was attempted as an adjacency probe and hit an environment-only optional dependency failure: `ptyprocess not installed`, causing the PTY stdin test to fail before this patch's status-board helper was involved.
