---
name: agent-sdlc-orchestrator-absorption
description: Use when converting Claude Code, Codex, GitHub Agentic Workflows, Agent Skills, MCP, or subagent workflow material into Hermes-native operating rules without installing duplicate runtimes.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [agent-workflow, sdlc, codex, claude-code, skills, automation]
    related_skills: [writing-plans, subagent-driven-development, requesting-code-review, test-driven-development]
---

# Agent SDLC Orchestrator Absorption

## Overview

Convert useful external agent-workflow material into Hermes-native behavior, skills, notes, checks, and evidence gates. This skill is for absorbing patterns from Codex/Claude/GitHub/MCP/Agent Skills presentations, articles, repositories, or social posts without adopting another agent runtime wholesale.

**Core rule:** do not invent a new Hermes philosophy when the external agent ecosystem has already converged on a smaller operational pattern. Ground the rule in source-backed practice, then map it thinly into Hermes owners.

## When to Use

Use this skill when:

- A user asks what Hermes should learn from Codex, Claude Code, GitHub Agentic Workflows, Agent Skills, MCP, or subagent workflow material.
- A proposed Hermes operating rule risks feeling like AI slop unless grounded in external practice.
- A workflow should become reusable, but it is unclear whether it belongs in AGENTS.md/project rules, a Hermes skill, Obsidian, Memento, cron, webhook automation, or runtime code.
- You need to explain Hermes gaps as operating-rail gaps instead of pretending every external feature maps to a missing product feature.

Do **not** use this skill to install external products, replace Hermes runtime/gateway/memory, or add always-on hooks. Use it first for docs/skills-only absorption and evidence-gated planning.

## Source-Backed Operating Contract

Use this mapping instead of self-authored rule sprawl:

| External convergence | Hermes mapping |
|---|---|
| AGENTS.md / CLAUDE.md project files | Project or vault operating rules: structure, exact commands, tests, boundaries, PR/report rules |
| Agent Skills / `SKILL.md` | Hermes skills for repeatable cross-task workflows, with triggers, steps, pitfalls, verification, and references |
| Plan mode / Goals | Plan-only gate for uncertain work; every long goal needs scope, non-goals, verifier, artifact, and risk/approval notes |
| Agentic Workflow frontmatter | Hermes cron/webhook job spec: trigger, tools, permissions, output, approval boundaries, and stop condition |
| Copilot memory citations | Obsidian source links and Memento facts with provenance; re-check stale repo facts before relying on them |
| Side-panel artifact review | Hermes fallback loop: create artifact → inspect with browser/files → screenshot or MEDIA when useful → revise |

Default long-task card:

```text
goal / scope / non-goals / verifier / artifact / approval-required actions / memory-routing
```

Do not turn this into a ceremonial preamble for trivial one-line tasks. Use it when work is broad, recurring, risky, or likely to persist across sessions.

## Current External Pattern Routes

When absorbing recent agent/tooling projects into Hermes, use these default routes unless a fresh code review proves a different owner is safer:

| External pattern | Hermes route | Non-goal |
|---|---|---|
| Hallmark / design anti-slop | Design skills such as `claude-design`: final audit gate for fake metrics, generic labels, weak hierarchy, and screenshot verification | Do not add a separate design runtime |
| Darc / evidence recall | Improve `session_search` and `state.db` evidence anchors, bookends, and platform-message pivots | Do not add another transcript database |
| Tirith / prompt-injection security | Add narrow guardrails for homograph URLs, invisible/bidi Unicode, control-plane file writes, and high-risk browser/terminal actions | Do not replace Hermes' file-safety or approval system |
| Waza / skill quality | Skill authoring/curation rubric: trigger clarity, verification, pitfalls, overlap, and context hygiene | Do not install a competing skill marketplace |
| Spreadsheet-RL | Spreadsheet verification harness: CSV/XLSX diff, formula preservation, and expected-output checks | Do not start RL training as a default path |
| Herdr | `/agents`, TUI, gateway, and process status-board UX only | Do not replace `delegate_task`, process registry, or kanban |
| bb-browser | Read-only site adapter manifests with domain/action allowlists and explicit approval for write actions | Do not grant logged-in browser write authority by default |

If upstream Hermes already owns the concern, absorb only the missing checklist/rubric/helper seam. Do not create a parallel memory, runtime, browser, scheduler, or observability subsystem.

## External Source Classes

Before promoting a rule, classify the source:

1. **Authoritative source** — official docs, project repository, specification, or source code.
2. **High-signal implementation** — maintained repo with concrete files/tests/examples.
3. **Social trend signal** — X/blog/video snippets; useful for spotting convergence, not enough for final authority.
4. **Marketing/demo claim** — treat as hypothesis until verified by docs or code.

When a user explicitly asks for X search, use Hermes' configured X search path if available. If only web/Tavily snippets are available, label them as secondary trend signals.

See [`references/external-agent-operating-rule-sources.md`](references/external-agent-operating-rule-sources.md) for the source list and concise takeaways.

## Hermes Ownership Routing

Route each piece of absorbed knowledge to the smallest durable owner:

| Candidate | Route to | Do not route to |
|---|---|---|
| Project-specific commands, tests, file roles, branch rules | `AGENTS.md` / repo docs / vault operating note | Built-in memory or a generic skill |
| Repeatable cross-task process | Hermes skill | Always-on instructions |
| Long synthesis, external-source analysis, project status card | Obsidian / repo docs | Built-in memory |
| Short durable decision, gotcha, procedure | Memento | Long-form note |
| Temporary task state, completed-work log, PR/commit/status | Session transcript / patch note | Built-in memory |
| Scheduled or event-driven loop | cron/webhook with explicit trigger/tools/permissions/approval | Hidden background behavior |
| Runtime/gateway/tool behavior | Code seam with tests | Skill-only claim |

## Recommended Absorption Workflow

### 1. Ground first

For any proposed operating rule:

1. Search official docs or repository sources first.
2. Use X/social results only as trend confirmation.
3. Pull the smallest stable pattern, not the whole product.
4. Name what is **not** being adopted.

Good non-goals:

```text
- Do not install another agent runtime.
- Do not add a second memory backend.
- Do not create a new scheduler/daemon.
- Do not add always-on hooks for a docs-only workflow rule.
- Do not claim production readiness without tests/logs/security/rollback evidence.
```

### 2. Decide owner

Ask:

- Is it project-specific? → project/vault operating rules.
- Is it repeatable across projects? → Hermes skill.
- Is it a long artifact? → Obsidian/repo docs.
- Is it a short durable fact/procedure/gotcha? → Memento.
- Is it automation? → cron/webhook spec with explicit permissions and stop condition.
- Is enforcement required? → code seam + tests, not markdown only.

### 3. Define verifier before implementation

For long work, specify at least one objective check:

- focused tests, rollout script, lint, `git diff --check`;
- official source link or raw-data check;
- screenshot/browser visual inspection;
- benchmark or repro case;
- validation matrix or checklist;
- reviewer approval.

If no verifier exists, state that the work is exploratory, not complete.

### 4. Produce an artifact

Prefer a reviewable artifact over chat-only output:

- patch note;
- Markdown evidence note;
- plan file;
- HTML/PPT/dashboard;
- screenshot/contact sheet;
- validation matrix;
- tested code diff.

### 5. Patch a skill only when the workflow changes

If the task revealed a reusable procedure, patch or create a skill. Do not save task progress or one-off status into memory.

## Telegram / Conversational Control Mapping

When mapping user control phrases, do not invent a separate command language. Thinly map to existing Hermes/Codex/Claude control concepts:

| User phrase | Control model |
|---|---|
| `수정:` | steer current direction before continuing broad work |
| `다음:` | queue follow-up after current scope completes |
| `완료후:` | post-task queue/report/attachment instruction |
| `검증:` | verify-only mode; run checks/evidence validation without broad implementation |
| `계획:` | plan-only mode; produce/update the plan artifact before implementation |
| `마`, `멈춰`, `그만` | stop implementation and clean current-turn temporary scaffolding when safe |

Side effects still require explicit approval: sending, deleting, submitting, posting, buying, deploying, credential changes, destructive filesystem operations, and service restarts.

## Automation Contract

For cron/webhook/agentic recurring jobs, use an explicit spec inspired by Agentic Workflow frontmatter:

```yaml
trigger: every 6h
scope: monitor-and-draft
allowed_tools: [web, browser, file]
permissions: read-only
output: telegram-summary
human_approval_required_for:
  - sending
  - deleting
  - submitting
  - posting
  - buying
  - deploying
stop_condition:
  - no new high-signal items
  - user approval needed
```

Rules:

1. Prefer monitor → summarize → draft → approval → execute.
2. Do not silently send, delete, submit, post, buy, deploy, or restart services.
3. Jobs must be self-contained because future cron runs have no current-chat context.
4. Empty/no-change watchdog jobs should stay quiet unless the user asked for heartbeat messages.

## Memory Contract

Use citation-backed memory discipline:

- Obsidian/repo docs should include source links, file paths, dates, or raw-data references.
- Memento facts should be short, self-contained, and include provenance when possible.
- Built-in memory is only for always-injected anchors, not task logs or patch status.
- Before relying on stale repo facts, re-read the cited source when feasible.
- If a memory conflicts with current files/source data, preserve the conflict explicitly and update/supersede the old fact rather than silently trusting it.

## Anti-Rationalization Table

| Temptation | Do instead |
|---|---|
| “This sounds useful, install the product.” | Extract the pattern first; install only after a separate integration decision. |
| “Put all rules into AGENTS.md.” | Put always-needed project rules in AGENTS.md; put repeatable procedures in skills. |
| “Memory will remember it.” | Store long context in Obsidian/repo docs; store only short durable facts in Memento. |
| “Goal is enough.” | Attach a verifier and artifact. |
| “Automate the whole thing.” | Start with monitor/draft; require approval for side effects. |
| “X posts say everyone does this.” | Treat X as trend signal; verify with docs/repo/spec before changing behavior. |
| “Make it always-on so the agent never forgets.” | Prefer progressive disclosure: skill loads only when relevant. |

## Common Pitfalls

1. **Slop by self-authoring.** If a rule cannot be tied to source convergence or observed Hermes failure, keep it out or label it as a proposal.
2. **Duplicate ownership.** Do not create a second memory store, scheduler, agent runtime, or observability stack when Hermes already owns that concern.
3. **Over-broad skills.** A skill should have clear triggers and verifiers; broad manifestos belong in docs, not loaded workflow instructions.
4. **Hidden automation.** Recurring jobs need trigger, tools, permission, output, approval, and stop boundaries.
5. **Unverified completion.** Do not report a long task as done without tests/checks/source validation appropriate to the task.
6. **Context bloat.** Put deep references in `references/` and link them; do not paste giant external guides into always-loaded instructions.

## Verification Checklist

- [ ] External source class identified and authoritative sources separated from social trend signals.
- [ ] Non-goals state which external products/subsystems are not being adopted.
- [ ] Hermes owner selected: AGENTS/project rule, skill, Obsidian, Memento, cron/webhook, or code seam.
- [ ] Long-task card includes verifier and artifact.
- [ ] Side-effect approval boundaries are explicit.
- [ ] If a skill was changed, frontmatter and Markdown fences validate.
- [ ] If code/runtime changed, focused tests and rollout checks ran.
- [ ] Patch note records what changed, what did not change, and verification.
