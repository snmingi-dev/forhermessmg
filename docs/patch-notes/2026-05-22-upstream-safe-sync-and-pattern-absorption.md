# Upstream-safe sync plus external-pattern absorption layer

Date: 2026-05-22 KST
Branch: `codex/upstream-safe-sync-20260522-211950`
Base: `upstream/main` at `1e71b7180`

## Scope

Rebase the local wiki/memory bridge compatibility work onto the latest upstream without touching the dirty `/root/hermes-agent` worktree, then add the first low-risk absorption layer as docs/skills only.

## Safety steps

- Preserved `/root/hermes-agent` and `/root/hermes-upstream-replatform` into `/root/hermes-backups/hermes-safe-sync-20260522-211925/`.
- Created a new clean worktree: `/root/hermes-upstream-safe-sync-20260522-211950`.
- Based the worktree on current `upstream/main` instead of rebasing the dirty local main.
- Cherry-picked the two wiki/memory compatibility commits onto current upstream:
  - `e8f1fbba0 fix: complete upstream wiki replatform compatibility`
  - `88300be94 fix: reapply wiki memory bridge on latest upstream`

## Upstream changes respected

The new branch preserves the latest upstream security and platform patches, including control-plane write-deny, profile `.env` write-deny, pairing-code hashing, webhook HMAC hardening, Bitwarden secret-source labeling, browser/computer-use updates, Telegram observe/attribution work, and provider/vision routing fixes.

## Absorbed patterns in this layer

### Hallmark-style design audit

`skills/creative/claude-design/SKILL.md` now has a final anti-slop audit gate for evidence-backed metrics, specific labels, hierarchy, redundancy, viewport inspection, and fake-number removal.

### Waza-style skill quality rubric

`skills/software-development/hermes-agent-skill-authoring/SKILL.md` now includes a rubric for trigger clarity, actionability, verification, pitfalls, ownership fit, and context hygiene.

### Agent SDLC absorption routing

`skills/software-development/agent-sdlc-orchestrator-absorption/SKILL.md` now routes Hallmark, Darc, Tirith, Waza, Spreadsheet-RL, Herdr, and bb-browser into Hermes-native owners while explicitly rejecting duplicate runtimes, transcript DBs, browser systems, memory stores, schedulers, and observability stacks.

### Telegram long-task UX

Promoted the Telegram long-task completion/control-word skill so long Telegram tasks have steering, queue, verify-only, plan-only, stop/cleanup, progress, and concise completion semantics.

## Non-goals

This layer intentionally did not:

- change runtime/gateway/tool execution behavior beyond the pre-existing compatibility commits;
- install Hallmark, Darc, Tirith, Waza, Spreadsheet-RL, Herdr, or bb-browser;
- add a new memory backend, transcript DB, browser controller, scheduler, dashboard, or daemon;
- grant logged-in browser write authority;
- start RL training for spreadsheets.

## Verification

- `uv run --with pytest python -m pytest -o addopts='' tests/run_agent/test_memory_write_bridge.py tests/tools/test_memory_tool.py -q` → `45 passed`.
- Markdown/frontmatter validation and rollout verification should be run after this patch note lands.

## Next safe code layers

1. Darc-inspired `session_search` evidence-anchor/report helper.
2. Tirith-inspired Unicode/homograph guardrail tests and minimal guard helper.
3. Spreadsheet verification helper for CSV/XLSX expected-output checks.
4. Herdr-inspired status-board summary for `/agents`/TUI/gateway.
5. bb-browser read-only adapter manifests only after browser safety policy is explicit.
