# Phase 3 evidence (ids, verdicts and counts only)

ORCAX_BASE: 60dfe963bca94e1219fdbe27133147837c2c0928
ORCAX_HEAD: 958926324f3bed5e2860a886c6d43031b40dcf83
ORCAX_BRANCH_COMMITS: 12 on the reference branch since the base (5 of them belong to plan 03-04)

Sanitized record for this repository. The detail, the commit list and the full baseline comparison live in the private repository on its reference-slice branch at the head above. This file holds ids, verdicts, counts and enumerated values only.

## Tokens

PRODUCER_STATE: NO_LIVE_PRODUCER
INVENTORY_STATUS: COMPLETE
E2E_VERDICT: PASS
ROW09_ACTIVITY_HALF: DONE_E2E_VERIFIED
RECEIPT_VERDICT: NO_PRODUCER

## Gates of tools/test_orcax_reference_slice.py (worktree, base and final flag supplied)

| Gate | Verdict | Observed |
|------|---------|----------|
| V-OXRS-FIXTURE-SCHEMA | PASS | 22 cases |
| V-OXRS-PYTHON-EXPECTED | PASS | 22 cases re-judged by the real verifier, accepted and rejected both observed |
| V-OXRS-MONOTONE | PASS | builder never looser, 7 stricter-tagged |
| V-OXRS-COVERAGE | PASS | 19 required classes, 7 stricter-tagged |
| V-OXRS-COPY-IDENTICAL | PASS | byte-identical to the downstream copy |
| V-OXRS-SUMMARIES | PASS | all four summaries and this file present under the final flag |
| V-OXRS-NOPRIVATE-CONTROL | PASS | planted sample detected, clean sample passes |
| V-OXRS-NOPRIVATE | PASS | no downstream path pattern in any scanned document |
| V-OXRS-NOPRIVATE-NAMES | PASS | no real name and no changed-file name in any scanned document |
| V-OXRS-NO-VERBATIM-CONTROL | PASS | planted sample detected, clean sample passes |
| V-OXRS-NO-VERBATIM | PASS | no overlap with the qualifying added lines |
| V-OXRS-CORRUPTION-C1 to C6 | PASS (6 of 6) | each planted corruption turned its target gate red |

Counter line, run without the worktree: OXRS_PASS=12/17 FAIL=0 UNKNOWN=5 (copy, names, verbatim, C5, C6 report UNKNOWN, never green). Counter line, run with the worktree, the base and the final flag: OXRS_PASS=17/17 FAIL=0 UNKNOWN=0.

Mutants of plan 03-04: C1 RED observed, C2 RED observed, C3 RED observed, C4 RED observed, C5 RED observed, C6 RED observed, E1 RED observed (the end-to-end mutant: a constant elapsed property re-added to the chosen-agent emission, bundle rebuilt, the spec went red, then restored and green again).

## Other legs

| Leg | Verdict | Observed |
|-----|---------|----------|
| downstream conformance test | PASS | 22 tests |
| downstream tests of the phase (11 files) | PASS | 248 tests |
| downstream typecheck | PASS | rc 0 |
| downstream lint on changed files | PASS | rc 0 |
| downstream lint aggregate | FAIL, not worse than baseline | the same 7 failing sub-checks as the baseline |
| downstream end-to-end spec | PASS | 1 test, 11 wizard events recorded |
| downstream package manifest and lock diff | PASS | empty |
| CPP human-first-value gate | PASS | HF_PASS=71/71 |
| CPP tower candidate gate | PASS | TCAND_PASS=61/61 |
| CPP liveness listing | PASS, not worse than baseline | no new name |
| main downstream checkout fingerprint | PASS | equal to the pre-phase value |

Gates no worse than the 03-01 baseline: 11 of 11 compared (the six baseline test files, the downstream aggregate, typecheck, changed-file lint, the line-count ratchet, the gate-coverage check, the secrets check, the fixture-binding check, the CPP gates and the liveness listing). One real fault of this phase was found by the final regression and fixed (a shared test battery was walked by an earlier gate once both ran together).

## Final row statuses

| Row | Status | Reason |
|-----|--------|--------|
| OX-HF-01 | DONE_INVENTORY | - |
| OX-HF-02 | PARTIAL_UNIT_VERIFIED | NEEDS_LIVE_PRODUCER |
| OX-HF-03 | PARTIAL_UNIT_VERIFIED | - |
| OX-HF-04 | UNKNOWN | NEEDS_REAL_DEVICE |
| OX-HF-05 | DEFERRED | NEEDS_RESULT_SURFACE_UI |
| OX-HF-06 | DEFERRED | PREEMPTION_RULE |
| OX-HF-07 | DEFERRED | NEEDS_LIVE_PRODUCER |
| OX-HF-08 | UNKNOWN | NEEDS_REAL_DEVICE |
| OX-HF-09 | PARTIAL_UNIT_VERIFIED | - |
| OX-HF-10 | PARTIAL_UNIT_VERIFIED | - |
| OX-HF-11 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-12 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-13 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-14 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-15 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-16 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-17 | DEFERRED | PRIORITY_P1_P2 |
| OX-HF-18 | DEFERRED | PRIORITY_P1_P2 |

Row 02 stays partial because the producer token is NO_LIVE_PRODUCER: the builder, the refusal rules and the registry exist, nothing emits the value event, and the end-to-end result never upgrades it. Row 09 is partial: its activity-honesty half is done and verified end to end (ROW09_ACTIVITY_HALF above); its value-event half waits on a producer. Row 03 is partial: the runtime leg ran (E2E_VERDICT above), the remaining surfaces are not covered. Row 10 is partial: conformance and mutants are unit verified.

## Open UNKNOWN list

| Id | Reason code |
|----|-------------|
| OX-HF-04 | NEEDS_REAL_DEVICE |
| OX-HF-08 | NEEDS_REAL_DEVICE |
| OX-HF-10 real-leg residual | NEEDS_LIVE_PRODUCER |
