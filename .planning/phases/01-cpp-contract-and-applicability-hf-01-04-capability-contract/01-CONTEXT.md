# Phase 1: CPP contract and applicability (HF-01..04) - Context

**Gathered:** 2026-12-04
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss)

<domain>
## Phase Boundary

Capability contract in modules/capability_runtime, a `value:` extension of the CDIO-07 experience
contract judged by tools/design_gate.py, a V-HF-* suite with EN/ES ordinary-prompt and changed-file
fixtures, headless/library/CLI abstention negatives, planted mutants that must fail.
Source of truth: vault/specs/human-first-value-realization.md and vault/specs/HFPE-PHASES.md.
</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
No new store, bus, scorer, telemetry or orchestrator (spec architecture decision). Extend existing
capability_runtime/applicability.py, design_gate.py experience handling (design_gate.py:700), CDIO-07 Lens 7.
An applicable surface without `value:` cannot certify; headless/library/CLI abstain. Absence stays
`unassessed` for non-applicable surfaces. Kill switch via the existing applicability veto.
</decisions>

<code_context>
## Existing Code Insights
Gathered in plan-phase research.
</code_context>

<specifics>
## Specific Ideas
Done-gate: `python tools/test_human_first_value.py` (V-HF-*) exit 0, plus existing test_experience_contract.py and test_design_gate.py still green.
</specifics>

<deferred>
## Deferred Ideas
None.
</deferred>
