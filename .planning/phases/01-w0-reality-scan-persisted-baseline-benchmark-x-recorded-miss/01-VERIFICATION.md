---
phase: 01-w0-reality-scan-persisted-baseline-benchmark-x-recorded-miss
status: passed
verified: 2026-12-10
verifier: worker epoch 6 (inline; goal-backward against the two plans' must-haves)
---

# Phase 1 Verification: W0 reality scan, baseline X, mission launched

## Goal-backward check

| Must-have | Evidence (re-run by epoch 6, 2026-12-10) | Result |
|---|---|---|
| Approved campaign plan persisted | `vault/plans/uaef-campaign-20261210.md` tracked in git | PASS |
| Baseline instrument exists and its probes are driven from both poles | `python tools/test_uaef_baseline.py` -> `31 passed, 0 failed`, exit 0 (01-02 recorded 28; 02-01 added 3 poles for the fixed code) | PASS |
| Baseline X recorded on pre-fabric code and validated | `python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X.json` -> 13 PASS rows, `INFO instrument_sha_matches_current=True`, exit 0 | PASS |
| X frozen after record | `git diff --quiet 9d4f9a6e8 HEAD -- vault/programs/uaef/baseline-X.json` -> exit 0 (unchanged through phase 2) | PASS |
| Mission launched and acked | mission `m-d42e24d16091` RUNNING (acked epochs 3, 5; this is epoch 6) | PASS |
| Launch findings committed | `vault/plans/uaef-launch-findings-20261210.md` tracked (commit 52a04ee89) | PASS |

## Gaps

None. Both plans have a SUMMARY (01-01, 01-02).

## Note

The instrument now reads the opposite pole of F1/F2/F3 on current code, because phase 2 plan 01 fixed them.
X stays the pre-fabric reading, so the W7 X-prime comparison has its reference.
