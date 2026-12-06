# Phase 2: Tower candidate and inheritance (HF-11, HF-23 partial) - Context

**Gathered:** 2026-12-04
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss)

<domain>
## Phase Boundary

CANDIDATE obligation in modules/tower, enforced only through the existing tools/family_donegate_stop.py
after promotion; a fresh-scaffold inheritance test; a weakening generation refused.
Source: vault/specs/human-first-value-realization.md, vault/specs/HFPE-PHASES.md.
</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
No new enforcement hook: reuse family_donegate_stop (hooks/hook-dispatcher.js:304). Obligation applies only
to families whose surface is user-facing (reuse Phase 1 applicability) and stays CANDIDATE until promoted.
Depends on Phase 1 contract.
</decisions>

<code_context>
## Existing Code Insights
Gathered in plan-phase research.
</code_context>

<specifics>
## Specific Ideas
Done-gate: fresh scaffold inherits the candidate; a weakening generation is refused; existing tower tests stay green.
</specifics>

<deferred>
## Deferred Ideas
None.
</deferred>
