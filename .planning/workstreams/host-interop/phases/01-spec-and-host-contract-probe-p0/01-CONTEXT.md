# Phase 1: Spec and host contract probe (P0) - Context

**Gathered:** 2026-11-22
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss)

<domain>
## Phase Boundary

The integration is designed from verified Codex contracts, not from memory. Deliver `vault/specs/host-interop.md`
(PRD, architecture, AC per phase, rollback, covers tokens); Codex contracts (AGENTS.md lookup, skills, hooks incl.
whether PostToolUse can replace output, MCP config, subagents) each recorded PROVEN/UNKNOWN from the installed binary
and official docs; observed CCR mode on Claude Code 2.1.330 recorded. Requirements R3, R5, R9.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
All implementation choices are at Claude's discretion. The architecture decision in the workstream ROADMAP.md
(per-surface functional parity, policy.ts single authority, per-host COMPAT, no gateway) is SETTLED - do not re-open.
Operating constraints in ROADMAP.md apply (worktree only, no push, ~/.codex writes only with dry-run+backup, Codex run cap 30).

</decisions>

<code_context>
## Existing Code Insights

Gathered during plan-phase research (see ROADMAP "Reality at arm time").

</code_context>

<specifics>
## Specific Ideas

Refer to ROADMAP.md Phase 1 success criteria and REQUIREMENTS.md.

</specifics>

<deferred>
## Deferred Ideas

None.

</deferred>
