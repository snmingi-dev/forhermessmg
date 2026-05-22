# External Agent Operating Rule Sources

Use this reference when proposed Hermes operating rules may feel like AI slop. Ground rule updates in convergent external practices, then map only the stable parts into Hermes-native owners.

## High-Signal Sources

- **AGENTS.md open format** — https://github.com/agentsmd/agents.md
  - Treat `AGENTS.md` as a README for agents.
  - Keep project-specific commands, testing instructions, PR instructions, and boundaries in a predictable file.

- **GitHub Blog: writing great agents.md from 2,500+ repos** — https://github.blog/ai-and-ml/github-copilot/how-to-write-a-great-agents-md-lessons-from-over-2500-repositories
  - Effective agent files include exact commands, testing, project structure, style examples, git workflow, and clear boundaries.
  - Avoid vague helper-persona prose.

- **Anthropic Claude Code Best Practices** — https://www.anthropic.com/engineering/claude-code-best-practices
  - Give the agent a way to verify work: tests, linters, bash commands, expected outputs, screenshots, or browser/UI validation.
  - Prefer Explore → Plan → Implement → Verify for unclear or multi-file work.

- **GitHub Agentic Workflows (`gh-aw`)** — https://github.com/githubnext/gh-aw and https://github.github.com/gh-aw/introduction/how-they-work/
  - Agentic automations use Markdown instructions plus frontmatter for triggers, permissions, and tools.
  - The editable Markdown is source of truth; compiled lock/workflow output is the executable artifact.
  - Security posture: minimal permissions, no write access by default, tool allowlists, safe outputs, and human approval for critical actions.

- **GitHub Copilot / VS Code Agent Skills docs**
  - https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills
  - https://code.visualstudio.com/docs/copilot/customization/agent-skills
  - Skills are task-specific folders with `SKILL.md` plus optional scripts/examples/resources.
  - Skills use progressive disclosure: lightweight metadata first, full instructions only when relevant.
  - Pre-approving shell/bash is risky; only do it for trusted reviewed skills.

- **Agent Skills open format** — https://agentskills.io/skill-creation/quickstart
  - A skill folder contains `SKILL.md`; `name` and `description` drive discovery/activation.

- **GitHub Copilot Memory design** — https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot
  - Memory should be citation-backed and verified just-in-time because repo facts go stale across branches and time.

- **Skill-library examples**
  - Redis: https://github.com/redis/agent-skills/blob/main/AGENTS.md
  - Vue: https://github.com/vuejs-ai/skills/blob/main/AGENTS.md
  - Useful conventions: keep `SKILL.md` concise, put deeper details in references, include trigger descriptions, correct/incorrect examples, and run relevant checks after changes.

## X / Social Trend Signals to Treat as Secondary

When X search is requested, use the configured Hermes X search path if available. If only web/Tavily snippets are available, treat them as trend signals rather than authoritative sources.

Observed recurring X signals around Codex/Claude workflows:

- `Plan mode + AGENTS.md + .env` as a foundation.
- Skills turn one-off chats into reusable recipes.
- Use plan mode before building when task direction is uncertain.
- Verification should be explicit in prompt, skill, and project instruction files.
- Broad cross-project workflows belong in skills; repo-specific rules belong in AGENTS/CLAUDE-style project files.

## Hermes Mapping

Use external terms only as source patterns; map them into Hermes owners:

- `AGENTS.md` / project instructions → repo or vault operating rules.
- `SKILL.md` / Agent Skills → Hermes skills for repeatable class-level workflows.
- Agentic Workflow frontmatter → Hermes cron/webhook job specs: trigger, tools, permissions, output, approval boundaries, stop condition.
- Claude/Codex plan mode → Hermes plan-only or goal/verifier gate.
- Copilot memory citations → Obsidian source links and Memento facts with provenance, rechecked before use.

## Anti-Slop Answer Pattern

If the user challenges whether a proposed rule is self-invented AI slop:

1. Agree with the concern.
2. Search for external convergence across GitHub/official docs/X trend signals.
3. Separate authoritative sources from social trend snippets.
4. Extract only small stable patterns.
5. State what Hermes will **not** adopt: no duplicate runtime, no new memory backend, no wholesale external product install.
6. Patch the relevant Hermes skill/rule with a thin mapping, not a new philosophy document.
