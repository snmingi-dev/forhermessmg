---
name: telegram-long-task-completion-ux
description: Use when running long or multi-step Hermes tasks over Telegram and you need visible progress, concise completion reports, steering/queue semantics, and safe failure handling.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [telegram, gateway, long-running-tasks, ux, steering]
    related_skills: [hermes-agent, codex]
---

# Telegram Long-Task Completion UX

## Overview

Maintain a reliable Telegram experience for long-running Hermes tasks. The goal is not more chatter; it is clear control, visible progress when useful, immediate completion reporting, and no hidden side effects.

Expected pattern:

```text
User sends task
→ Hermes starts tool work instead of promising future action
→ Hermes shows progress when the task is long enough to matter
→ Hermes reports completion or failure without making the user ask
```

## When to Use

Use this skill when:

- A Telegram user asks for a task that involves tools, tests, builds, browsing, file edits, cron jobs, or other long-running work.
- The user issues a short control phrase such as `수정:`, `다음:`, `검증:`, `계획:`, `완료후:`, `마`, or `멈춰`.
- You need to report progress/failure without spamming the chat.
- You are diagnosing missing `typing...`, missing tool-progress feed, delayed final delivery, or duplicate/stale long-task replies.

Do not use this skill to change gateway code by default. Use it first as an operational UX contract; patch gateway/runtime only when diagnostics prove a wiring or transport bug.

## Korean Control Words for Telegram

Map the user's short Korean control phrases to Hermes' existing control model instead of inventing a new protocol:

| Phrase | Meaning |
|---|---|
| `수정:` | Steer the current task direction; apply before continuing broad work. |
| `다음:` | Queue follow-up work after the current requested scope completes. |
| `완료후:` | Post-task queue: what to report, attach, draft, or prepare after completion. |
| `검증:` | Verify-only mode: run requested checks or evidence validation without broad implementation. |
| `계획:` | Plan-only mode: produce or update the plan artifact; avoid runtime/file changes beyond the requested plan note. |
| `마`, `멈춰`, `그만` | Stop current implementation immediately and clean only current-turn temporary scaffolding when safe. |

Keep side-effect boundaries explicit. Sending, deleting, submitting, posting, buying, deploying, credential changes, destructive filesystem operations, and service restarts require clear user approval unless the user already gave that exact approval.

## Progress Style

For long work, useful progress is:

- short;
- state-changing;
- tied to actual tool execution or verification;
- not a stream of generic reassurance.

Good progress update:

```text
진행: 공식문서/레포 근거 확인 끝. 지금 skill 반영 + 패치노트 작성 중.
```

Bad progress update:

```text
열심히 하는 중입니다. 조금만 기다려주세요.
```

If the task may exceed a normal chat turn, prefer background execution with a completion notification when available. For build/test suites, capture full output to a file and report only the decisive tail, exit code, and failing line.

## Failure Handling

Treat failed tools/tests/builds as user-visible state changes in long Telegram work.

If any test/build/script/tool command returns a non-zero exit code or obvious execution error (`SyntaxError`, `ModuleNotFoundError`, failed assertion, timeout, missing dependency):

1. Stop the current success path.
2. Surface the failure concisely:
   ```text
   ⚠️ 중간 실패 감지
   위치: <test/build/script/API step>
   원인: <first concrete error line>
   현재 조치: 원인 좁히는 중 / 최소 수정 후 재검증 예정
   ```
3. If recoverable, debug systematically and report the exact command/result after repair.
4. If the same failure class happens twice, state the root-cause hypothesis before trying more fixes.

Do not silently bury failed verification and then report “완료” as if nothing happened.

## Completion Report Format

When the requested scope is complete, report concisely:

- requested scope;
- result;
- files/artifacts changed;
- focused verification result;
- full/rollout verification if applicable;
- known exclusions/non-goals;
- next safe step.

If only part of a larger plan was requested, distinguish it:

```text
요청 범위 기준으로는 완료.
전체 계획 기준으로는 다음 단계가 남음: <next step>
```

For the user's preferred concise Telegram style, avoid long victory essays. Use result numbers, remaining failures, and one next action.

## Tool-Progress Feed Diagnostics

When a user reports no visible progress, separate these layers:

1. **Typing indicator** — platform `send_chat_action`; can fail without killing processing.
2. **Tool/skill progress feed** — gateway callback/formatter/display settings.
3. **Final delivery** — platform `send_message`; can time out even after work completed.
4. **Stale long-task output** — older run delivering after a newer run or queue turn.

Fast classification:

| Symptom | Likely layer |
|---|---|
| No `typing...` | Telegram typing keepalive/network path |
| No `┊ tool` or action-log progress | gateway progress callback/display mode |
| Ugly `¦ terminal` bubbles only | formatter/style mismatch or preview config |
| Task completed but no final answer | final delivery/network/model crash |
| Old result appears in newer conversation | stale-run generation guard issue |

Do not blame the model until gateway/service/log evidence rules out platform or callback issues.

## Safe Diagnostics

Use non-spammy checks first:

- service status/logs for gateway health;
- display config for progress settings;
- callback wiring if progress feed disappeared;
- `getMe`-style connectivity smoke tests rather than `sendMessage`, unless the user approves a visible test message.

Never print bot tokens, request URLs containing tokens, `.env` contents, cookies, or chat IDs beyond what the user already provided.

Generic command shapes:

```bash
systemctl --user status hermes-gateway.service --no-pager -n 20
journalctl --user -u hermes-gateway.service --since '2 hours ago' --no-pager | \
  grep -Ei 'TimedOut|ConnectTimeout|send_chat_action|typing|Failed to send'
```

Adapt the service name/profile path to the actual deployment before running.

## Stop / Cleanup Contract

If the user says `마`, `멈춰`, `그만`, or clearly changes scope mid-implementation:

1. Stop starting new broad work.
2. Identify files created solely for the current interrupted attempt.
3. Remove current-turn temporary scaffolds when safe, especially failing RED test stubs created only for an abandoned plan.
4. Do **not** touch pre-existing dirty worktree files.
5. Report what was attempted, what was removed, and what remains.

## Side-Effect Approval Boundary

Always ask or confirm before:

- sending/posting/replying publicly;
- deleting files, messages, branches, jobs, or data;
- submitting forms or contest entries;
- deploying/restarting services;
- buying/subscribing/changing billing;
- exposing credentials, tokens, cookies, or private chat data;
- starting recurring jobs that will message the user repeatedly.

For read-only inspection, tests, local patching, and patch notes inside the requested scope, act directly.

## Common Pitfalls

1. **Promise without action.** If you say you will check/run/create, immediately use tools.
2. **Progress spam.** Many tiny generic updates are worse than one concrete state update.
3. **Confusing task success with notification success.** A patch can pass tests while Telegram delivery is flaky; report separately.
4. **Hidden retries on final messages.** Retrying final `sendMessage` after a timeout can duplicate messages; prefer observability/idempotency before retries.
5. **Preview leaks.** Tool previews can expose command paths or secrets; use conservative preview settings unless the user wants richer logs.
6. **Dirty-tree cleanup.** Clean only current-turn temporary files; never “tidy” unrelated user work.

## Verification Checklist

- [ ] User control phrase was mapped to steer/queue/verify/plan/stop correctly.
- [ ] Side-effect boundary was honored.
- [ ] Long task had a concrete completion report.
- [ ] Failures were surfaced rather than hidden.
- [ ] Any gateway diagnostics separated typing, progress feed, final delivery, and stale-run behavior.
- [ ] Any code patch used focused tests and rollout checks appropriate to the touched area.
