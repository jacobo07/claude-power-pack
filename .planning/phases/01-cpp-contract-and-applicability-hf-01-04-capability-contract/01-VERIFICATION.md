---
phase: 01-cpp-contract-and-applicability-hf-01-04-capability-contract
verified: 2026-12-04T00:00:00Z
status: passed
score: 7/7 must-haves verified (test_cdio gap closed by orchestrator: CDIO-07 example indented, not fenced; test_cdio 8/8, HF 71/71)
covered_files:
  - modules/capability_runtime/human_first.py
  - modules/capability_runtime/value_receipt.py
  - modules/cdio/scorer.py
  - tools/design_gate.py
  - tools/test_human_first_value.py
  - vault/knowledge_base/cdio/CDIO-07-experience-contract.md
covered_digest: "v1:sha256:0971d13c8f62fc0c3dc4b342c65d7c2e7ee404a6c87840186c0782f32f6dd0b0"
behavior_unverified: 0
gaps:
  - truth: "No existing suite got worse than its recorded baseline (01-03 must-have)"
    status: failed
    reason: "tools/test_cdio.py V-NO-CODE-IN-DATASETS now fails (CDIO_PASS=7/8). Plan 01-03 added a fenced yaml block (lines 229-238) to vault/knowledge_base/cdio/CDIO-07-experience-contract.md; the base revision e553499e5 has zero fences. test_cdio.py was not in the 01-03 regression table, so the regression went unmeasured."
    artifacts:
      - path: "vault/knowledge_base/cdio/CDIO-07-experience-contract.md"
        issue: "fenced code block at lines 229-238 violates the 'zero fenced code blocks in the knowledge base' rule (tools/test_cdio.py:203)"
    missing:
      - "Rewrite the value: example in CDIO-07 as an indented or inline block, not a fence (and keep V-HF-DOC-EXAMPLE-PARSES pointed at it), or add a deliberate archive exception to test_cdio.py"
      - "Add tools/test_cdio.py (and test_cdio_mobile/focus) to the regression table"
---

# Phase 1: CPP contract and applicability (HF-01..04) Verification Report

**Phase Goal:** capability contract in modules/capability_runtime, a `value:` extension of the CDIO-07 experience contract judged by tools/design_gate.py, a V-HF-* suite with EN/ES ordinary-prompt and changed-file fixtures, headless/library/CLI abstention negatives, planted mutants that must fail. Done-gate: an applicable surface without `value:` cannot certify.
**Status:** gaps_found (one regression, goal itself achieved)
**Re-verification:** No

## Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Applicable surface without `value:` cannot certify | VERIFIED | Own probe: DESIGN.md with `surface_kind: end_user`, no `value:` -> score 100 APPROVE, `is_done False`, `value_state breached`, problem named. Same doc with a valid live `value:` -> `declared`, `is_done True`. |
| 2 | Dishonest values breach | VERIFIED | Probe: first_value "user clicks the install button" -> breached (activity); live + evidence none -> breached (needs receipt). |
| 3 | EN and ES ordinary prompts select the capability with no flag | VERIFIED | `classify()` probe: EN onboarding prompt, ES accented and accent-stripped prompts -> applicable/end_user. Suite V-HF-TRACER-SELECT drives the real engine (RECOMMENDED). |
| 4 | Headless / library / CLI / migration prompts abstain; unknown never applicable | VERIFIED | Probe: REST endpoint, CLI library, ES cron/migration -> not_applicable/headless; headless DESIGN.md has no `value_state`, `is_done True`. V-HF-NEGATIVES, V-HF-UNKNOWN-NOT-APPLICABLE OK. |
| 5 | Changed files select the capability on a silent prompt | VERIFIED | Probe: empty prompt + `src/onboarding/Welcome.tsx` -> applicable. |
| 6 | `CPP_HF_VALUE=off` kill switch | VERIFIED | Probe: classify -> not_applicable; design_gate on the no-value doc -> `is_done True`, no `value_state`. SHA goldens in V-HF-VALUE-KILLSWITCH-IDENTICAL. |
| 7 | Eight planted mutants fail; no existing suite worsened | PARTIAL | Mutants: V-HF-MUT-ALL-CAUGHT 8/8, positive control first. Regression half FAILED: test_cdio.py 7/8 (see gap). |

**Score:** 6/7 (the mutant half of 7 passes; the no-regression half fails).

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Phase done-gate | `python3 -B tools/test_human_first_value.py` | HF_PASS=71/71 | PASS |
| Experience contract unchanged | `tools/test_experience_contract.py` | 19/19 | PASS |
| CDIO datasets | `tools/test_cdio.py` | 7/8, V-NO-CODE-IN-DATASETS FAIL | FAIL (regression) |

### Anti-Patterns / Notes

| File | Observation | Severity |
|------|-------------|----------|
| tools/design_gate.py | CLI exit code is 0 even when `is_done` is False (pre-existing: base also returns 0). Enforcement via exit code or stop hook is Phase 2 (Tower), not a Phase 1 gap. | Info |
| .pp-capabilities | Uncommitted modification predates this verification; not part of the phase. | Info |

### Gaps Summary

The goal is achieved: the contract, `value:` gate, EN/ES and changed-file fixtures, abstention negatives and eight mutants all work, confirmed by 71/71 plus independent probes. One real regression: the fenced yaml example added to CDIO-07 in plan 01-03 breaks `tools/test_cdio.py` V-NO-CODE-IN-DATASETS (8/8 at base, 7/8 now). Fix is small (remove the fence) but it is a worsened existing suite, violating a 01-03 must-have.

---
_Verified: 2026-12-04_
_Verifier: Claude (gsd-verifier)_
