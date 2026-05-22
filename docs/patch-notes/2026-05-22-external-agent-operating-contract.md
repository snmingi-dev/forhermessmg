# External Agent Operating Contract Absorption

Date: 2026-05-22 KST
Scope: profile skill/documentation update only; no runtime, gateway, model, memory-backend, or automation code changed.

## Why

The user flagged that self-authored Hermes operating rules can feel like AI slop. The safer approach is to ground workflow rules in externally convergent agent practices, then map only the stable parts into Hermes-native owners.

## Source basis

High-signal sources used:

- AGENTS.md open format: https://github.com/agentsmd/agents.md
- GitHub Blog, agents.md lessons from 2,500+ repositories: https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories
- Anthropic Claude Code Best Practices: https://www.anthropic.com/engineering/claude-code-best-practices
- GitHub Agentic Workflows: https://github.com/githubnext/gh-aw and https://github.github.com/gh-aw/introduction/how-they-work/
- GitHub Copilot / VS Code Agent Skills docs: https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills and https://code.visualstudio.com/docs/copilot/customization/agent-skills
- Agent Skills open format: https://agentskills.io/skill-creation/quickstart
- GitHub Copilot Memory design: https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot
- Redis and Vue skill-library conventions: https://github.com/redis/agent-skills/blob/main/AGENTS.md and https://github.com/vuejs-ai/skills/blob/main/AGENTS.md

X/social search was used only as secondary trend signal, not as the source of authority.

## Changes made

### `agent-sdlc-orchestrator-absorption` skill

Added/confirmed a source-backed operating contract:

- AGENTS.md / CLAUDE.md project files → project/vault operating rules.
- Agent Skills / `SKILL.md` → Hermes skills for repeatable workflows.
- Plan mode / Goals → plan-only gate plus explicit verifier/artifact/risk boundaries.
- Agentic Workflow frontmatter → Hermes cron/webhook specs with trigger/tools/permissions/output/approval/stop condition.
- Copilot memory citations → Obsidian links and Memento provenance, rechecked before use.
- Side-panel artifact review → Hermes artifact → browser/file inspection → screenshot/MEDIA → revision loop.

Default long-task card:

```text
goal / scope / non-goals / verifier / artifact / approval-required actions / memory-routing
```

### `telegram-long-task-completion-ux` skill

Added Korean Telegram control-word mapping onto existing Hermes/Codex/Claude-style control concepts:

- `수정:` → steering instruction.
- `다음:` → queued follow-up.
- `완료후:` → post-task queue/report/attachment instruction.
- `검증:` → verify-only mode.
- `계획:` → plan-only mode.
- `마`, `멈춰`, `그만` → stop implementation and clean current-turn temporary scaffolding when safe.

Also reiterated approval boundaries for side-effect actions: sending, deleting, submitting, posting, buying, deploying, credential changes, and service restarts.

## Non-goals

This patch intentionally did not:

- install Codex, Claude Code, GitHub Agentic Workflows, or another agent runtime;
- add a new memory backend, scheduler, daemon, or observability stack;
- modify Hermes runtime/gateway/tool code;
- make new always-on project rules beyond the existing profile skills;
- auto-start any cron/webhook automation.

## Verification

- Loaded and inspected the relevant existing Hermes skills.
- Verified external-source reference files exist in both the profile-local source and promoted repo skill path.
- Patched profile skill Markdown, promoted repo skill Markdown, and this patch note.
- No runtime tests required because no Python/runtime/gateway code changed.

## Repository promotion

Promoted the contract into the repo skill bundle as distribution-ready skills:

- `skills/software-development/agent-sdlc-orchestrator-absorption/SKILL.md`
- `skills/software-development/agent-sdlc-orchestrator-absorption/references/external-agent-operating-rule-sources.md`
- `skills/autonomous-ai-agents/telegram-long-task-completion-ux/SKILL.md`

The repo versions are sanitized for distribution: they keep the source-backed operating contract and Telegram control semantics, but avoid profile-local absolute paths and user-private operational details.

## Next safe step

If this should become a committed repository change, review the diff and create a commit. No service restart or runtime reload is needed because these are docs/skill files only.
