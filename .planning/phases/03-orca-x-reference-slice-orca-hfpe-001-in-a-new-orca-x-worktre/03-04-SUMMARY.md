---
phase: 03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre
plan: 04
subsystem: downstream-adopter-conformance-and-phase-evidence
tags: [hfpe, conformance, privacy-gate, mutant-proof, e2e, ox-hf-03, ox-hf-10]
requires: [03-03]
provides:
  - synthetic conformance fixture shared byte for byte by the CPP verifier gate and the downstream builder test
  - gate with positive controls for the privacy boundary between the two repositories and six planted corruptions
  - end-to-end check of the real first-launch wizard with a mutant observed red
  - final evidence in both repositories and the open UNKNOWN list
affects: []
requirements: [ORCA-HFPE-001, OX-HF-02, OX-HF-03, OX-HF-10]
status: complete
commits: 3
plan_head_before: 8d77a1075ca27aa97297848d1760210c0e853379
actuals:
  tokens: 40000
  tasks: 3
  commits: 3
---

# Phase 3 Plan 04: conformance, privacy gates, end-to-end leg and phase evidence Summary

The CPP receipt verifier and the downstream receipt builder now judge one shared synthetic fixture of 22 cases, with a stricter-only relation (the builder may refuse more than the verifier, never less). A CPP gate re-judges every case with the real verifier, checks the downstream copy is byte-identical, scans every phase document for downstream paths, names and copied source lines (each scan first proves it can detect a planted sample), and plants six corruptions that must each turn their target gate red. The end-to-end leg ran for real under a virtual display and passed, and its mutant was observed red. Only ids, shas, counts and verdicts are recorded here.

ORCAX_BASE: 60dfe963bca94e1219fdbe27133147837c2c0928
ORCAX_COMMITS: c558cf1ba (task 1), 31b768ae9 (task 2), 506bae0f5 (task 3, end-to-end spec), 86a3121e8 (task 3, fix found by the final regression), 958926324 (task 3, evidence)
ORCAX_HEAD: 958926324f3bed5e2860a886c6d43031b40dcf83
CPP_COMMITS: 691617066 (task 1), 45346bc48 (task 2), and the final evidence and summary commit (it cannot list its own sha; read it from the branch tip)
Downstream commits on the reference branch for this plan: 5. CPP commits for this plan: 3, measured with rev-list from the recorded plan head. Downstream files changed since the base across the phase: 25.

## Tasks

| Task | Type | Result |
|------|------|--------|
| 1 | tracer | one fixture, one gate and one downstream test over 3 cases; the coverage gate was observed red on the thin fixture first (16 classes missing); 3 downstream tests passed |
| 2 | auto | 22 cases covering 19 required classes plus 3 extra; 7 stricter-tagged; the real verifier matched all 22 predictions (0 mismatches) and the builder agreed with all 22 (no looseness found); coverage, privacy and corruption gates added; 22 downstream tests passed |
| 3 | auto | end-to-end leg (E2E_PROBE was GO); final regression; evidence in both repositories; this summary; final gate run |

## Gate counter lines

Without the downstream worktree: OXRS_PASS=12/17 FAIL=0 UNKNOWN=5, exit 2 (copy, names, verbatim, C5 and C6 report UNKNOWN; an unrun leg is never green).
With the worktree and the base: OXRS_PASS=17/17 FAIL=0 UNKNOWN=0, exit 0.
Final run (HFPE_OXRS_FINAL=1, after this summary and the evidence file existed): see the recorded line in the Self-Check below.

## Mutants

C1 RED observed (flipped expectation, caught by the verifier re-judge gate)
C2 RED observed (broken stricter-only relation, caught by the monotone gate)
C3 RED observed (a dropped required class, caught by the coverage gate)
C4 RED observed (planted path pattern, caught by the path scan)
C5 RED observed (planted copied source line, caught by the verbatim scan)
C6 RED observed (a changed-file name planted into a copy of a summary, caught by the path and name scan, proving the summaries are inside the scan inputs)
E1 RED observed (constant elapsed property re-added to the chosen-agent emission, bundle rebuilt, the end-to-end spec failed; then restored, rebuilt, green again; tracked source clean after)

Count RED observed: 7 of 7.

## End-to-end verdict

E2E_VERDICT: PASS
The first run failed on a selector (host-dependent tile label), fixed in the spec only; the second run passed (1 test, 11 wizard events recorded, names kept in the private evidence file). Station control: the recorder saw traffic. Recorder-sensitivity control: the recorder does see the value event when the renderer sends it. ROW09_ACTIVITY_HALF: DONE_E2E_VERIFIED.

## Final regression against the 03-01 baseline

Gates no worse than the baseline: 11 of 11 compared. The downstream lint aggregate still has exactly the 7 baseline failing sub-checks (not worse); whole-tree oxlint reports the same 219 error lines as the baseline, none in a file of this phase; the manifest and lock diff is empty; the main downstream checkout fingerprint equals its pre-phase value. CPP: HF_PASS=71/71, TCAND_PASS=61/61, liveness listing identical to the baseline (no new name).

## Row statuses (18 rows)

Counts per status token: DONE_INVENTORY 1, PARTIAL_UNIT_VERIFIED 4, UNKNOWN 2, DEFERRED 11, DONE_UNIT_VERIFIED 0, DONE_E2E_VERIFIED 0, PARTIAL_INVENTORY 0, EXISTING 0.
Row 01: DONE_INVENTORY (INVENTORY_STATUS: COMPLETE).
Row 02: PARTIAL_UNIT_VERIFIED, reason NEEDS_LIVE_PRODUCER (PRODUCER_STATE: NO_LIVE_PRODUCER).
Row 09: PARTIAL_UNIT_VERIFIED with ROW09_ACTIVITY_HALF: DONE_E2E_VERIFIED.
Rows 03 and 10: PARTIAL_UNIT_VERIFIED.

## Open UNKNOWN

| Id | Reason code |
|----|-------------|
| OX-HF-04 | NEEDS_REAL_DEVICE |
| OX-HF-08 | NEEDS_REAL_DEVICE |
| OX-HF-10 real-leg residual | NEEDS_LIVE_PRODUCER |

## Deviations from Plan

**1. [Rule 1 - Bug] A shared test battery from plan 03-03 was flagged by the constant-elapsed walk of plan 03-02**
- **Found during:** Task 3, final regression (both gates in one suite)
- **Issue:** the walk read every non-test source file, including the battery whose refusal cases carry the literal zero on purpose
- **Fix:** the walk skips battery files; the emitter files and the schema file are still walked and the station control still checks them
- **Commit:** 86a3121e8 (downstream)

**2. [Plan text] The end-to-end spec imports the value event name constant from the shared schema instead of reading the verdict file.** The name is therefore never typed in the spec, which is more robust than the plan text; the effect is the same.

**3. [Tooling] The fixture bytes are the downstream formatter's output.** The formatter collapses short arrays, so the canonical fixture is the formatted file, copied back into this repository with cp. The two copies are byte-identical (gate leg OK).

No other deviations.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or trust-boundary schema change in this repository; downstream, the value event stays main-owned and the renderer path drops it (pinned in plan 03-03).

## Self-Check

Self-Check: PASSED. The final run (HFPE_OXRS_FINAL=1, worktree and base supplied, after this summary and the evidence file existed) exited 0 with no UNKNOWN line: OK V-OXRS-SUMMARIES (4 phase summaries scanned), OXRS_PASS=17/17 FAIL=0 UNKNOWN=0. Both new CPP files and all three downstream test-and-evidence commits exist; the downstream tracked source tree and the main downstream checkout are clean.
