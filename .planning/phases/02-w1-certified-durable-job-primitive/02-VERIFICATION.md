---
phase: 02-w1-certified-durable-job-primitive
status: passed
verified: 2026-12-10
verifier: worker epoch 6 (inline; goal-backward against campaign plan line 119 and both plans' must-haves)
---

# Phase 2 Verification: W1 Certified Durable Job Primitive

Packet done-gate (`vault/plans/uaef-campaign-20261210.md:119`): `tools/test_durable_job.py` (V-DJ-*), including mutation drills
where removing the fence check, the input_version check or the ack separation each turns a test red. F1, F2 and F3 are fixed.

| Must-have | Evidence (epoch 6, 2026-12-10) | Result |
|---|---|---|
| Store, fencing, lifecycle, classes, results/acks, process identity, CLI | `python tools/test_durable_job.py` -> 23 passed, 0 failed (rows listed in 02-02-SUMMARY) | PASS |
| Three mutation drills turn red | V-DJ-MUT-FENCE, V-DJ-MUT-INPUT-VERSION, V-DJ-MUT-ACK-SEPARATION PASS (each asserts its probe goes red under the mutant) | PASS |
| F1 fenced, F2 fsync, F3 payload delivered | `python tools/test_uaef_fixes.py` -> 8 passed; F3 driven through a real node run | PASS |
| No regression in the touched store | `python -m pytest -q tests/test_knowledge_acquisition_store.py` -> 21 passed | PASS |
| Baseline X untouched | `git diff --quiet 9d4f9a6e8 HEAD -- vault/programs/uaef/baseline-X.json` exit 0 | PASS |
| Liveness: no new undeclared module | `python modules/liveness/reachability.py` exit 0, gate offenders 0 (was 3: the durable_job modules) | PASS |
| LeaseStore decided and recorded (plan line 91) | Left PLANNED: `provider_routing/ledger` imports `lease/store`, so it cannot be retired, and the registry already carries its Owner-queue item. Recorded in STATE.md | PASS |

## Gaps carried forward (not phase-2 defects)

- `modules/durable_job` has no live consumer yet. W2 (phase 3) wires it into `gsd_epoch` child hold and `gsd_mission` obligations; the registry note names that consumer.
- The mission done-gate suites (`test_gsd_mission.py`, `test_mission_continuity.py`, `test_gsd_epoch.py`, `test_cpp_gsd_long_routing.py`) were not re-run. Phase 2 did not touch those files; W2 does, and runs them.
