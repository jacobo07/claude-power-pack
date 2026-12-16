---
name: harness-unhobbling
description: Load when writing, editing, reviewing or "improving" anything a Claude model reads as instructions - a prompt file, system prompt, CLAUDE.md, rule file, skill, slash command, subagent definition, tool description, or harness code that wires agents together. Also when the Owner pastes a prompt and asks to make it better or stronger.
---

# Harness unhobbling (Anthropic, "Unhobbling agent harnesses", 2026-12-08)

Source: https://claude.dev/blog/unhobbling-agent-harnesses/ (read 2026-12-10). Full audit procedure, vendored from
Anthropic's `claude-api` skill: `vault/knowledge_base/cdio/web-pack/vendor/anthropics__skills/skills/claude-api/shared/prompt-audit.md`
in the Power Pack repo.

Structure that used to patch weaker models now mostly adds cost on current ones. On Anthropic's toy support-desk
benchmark, single patterns raised cost per ticket 11-89% with no accuracy gain. Those numbers come from one
benchmark with planted patterns, so treat them as direction, not a guarantee for every harness.

## The nine patterns and what replaces them

| Pattern | Replace with |
|---|---|
| Verification rituals ("double-check your work", re-fetch after every action) | One check against explicit completion criteria; send specific failures back; cap retries. (+23%) |
| Reviewer on every step or tool call | One completion check on the final result. (+89%) |
| Scripted reasoning ("think step by step", `<brainstorm>` tags, think tools, "show your reasoning") | Native thinking plus the `effort` setting. Asking Opus 5.5 to write out its reasoning can get the request declined. |
| Fixed process (STEP 1..N for judgment work, rules decided in advance) | The goal, the reason, and the completion criteria. Number steps only where order or completeness matters. |
| Narrow single-purpose tools | General tools (shell, SQL, git). Keep a narrow tool when it enforces a boundary or testing shows it helps. |
| Mandatory sub-agents, org-chart roles | Say when delegation is worth it and let the model split work by the context each part needs. (+55%) |
| Undersized token budgets | Show the real limits; hard caps stay as backstops only. (6k budget: 41% resolved; 40k: 100%) |
| Hidden timeouts | Show elapsed time against the limit, and say whether speed or thoroughness matters more. |
| Boosters (IMPORTANT, MUST, CRITICAL, ALL CAPS, "be extra careful") | Plain wording with the reason beside it; tune depth with `effort`. (+11%) |

## What stays

- Hard limits on time and tokens, as backstops.
- Required approvals: a person's yes before sending, deleting, deploying or spending. Name the stops to keep and
  the stops to avoid.
- Rules that still carry weight, each with when it applies and why. In this estate that covers the HR-* bug stops,
  the Owner's person and relationship rules, and anything a hook enforces. Rewrite their register if needed; never
  delete one because it "sounds like a booster".
- Exact scripts for fragile operations (destructive commands, auth, deploys) where only one sequence is safe.
- Context only the author knows: audience, product, environment facts, quality bar.
- Trigger text (a skill's `description`) may keep calibrated urgency, since skills under-trigger. Shouting in a
  body is the defect.
- A tool or channel for unattended agents to report problems (missing file, broken credential, a tool failing
  silently).

## How to apply it

1. When you write new instruction text, write it this way from the start: goal, reason, completion criteria,
   normal volume.
2. When you edit existing instruction text, run the linter on it first:
   `python -I tools/prompt_antipattern_lint.py <file-or-dir>` (from the Power Pack repo root). It flags candidates
   by signal; it does not judge. Classify each hit against the keep list before touching it.
3. For a full audit of a repo's prompt surface, follow the vendored `prompt-audit.md`: report plus proposed diff,
   applied only when the request asks for changes.
4. A removal is a hypothesis. Where an eval or a before/after run exists, compare score and cost. The Owner's own
   prompt files in `Downloads\Promptsss` are his: propose the rewrite, and apply it when he asks.

Claude Code's built-in `/doctor prompt-audit` and `/claude-api prompt-audit` / `harness-audit` do the same
interactively; the Owner can run them after `claude update`.
