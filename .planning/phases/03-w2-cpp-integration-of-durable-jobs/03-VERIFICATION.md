---
phase: 03-w2-cpp-integration-of-durable-jobs
status: passed
verified: 2026-12-11
verifier: worker epoch 7 (inline; commands re-run in this session)
---

# Phase 3 Verification: W2 CPP integration of durable jobs

## Goal

Make durable jobs a working part of CPP: obligations, the gsd_epoch child hold, the rehydration card, the carrier
and the verifier. Fold in the W2 share of the launch findings (CONTEXT D7).

## Plans

| Plan | Summary | Result |
|---|---|---|
| 03-01 integration adapter | 03-01-SUMMARY.md | V-DJ-INT 24/24 (adapter gates included) |
| 03-02 wiring into live paths | 03-02-SUMMARY.md | V-DJ-INT-WIRE/CARRIER/VERIFIER green; mission suites green |
| 03-03 fresh-floor guard (D7) | 03-03-SUMMARY.md | ROT 25/25 incl. mutation drill |

## Commands observed in this session

| Command | Result |
|---|---|
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_gsd_epoch.py` | EPOCH_PASS=111/111 |
| `python tools/test_mission_continuity.py` | AMCR_PASS=38/38 |
| `python tools/test_gsd_mission.py` | MC_PASS=248/248 (before and after 03-03) |
| `python tools/test_agent_carrier_run.py` | ACR_PASS=19/19 |
| `python tools/test_agent_run_accounting.py` | AGENT_RUN_PASS=19/19 |
| `python tools/test_rotation_invariant.py` | ROT_PASS=25/25, 1 INCONCLUSIVE (replay transcript absent on host) |
| `python tools/test_arm_preflight.py` | PRE_PASS=23/23 |
| `python modules/liveness/reachability.py` | exit 0 |

## Mutation evidence

- V-DJ-INT-MUT-LIVENESS: a store_verdict that ignores process liveness turns DEAD-NO-HOLD red.
- V-ROT-FLOOR-MUTATION-DRILL: a guard that never raises turns FLOOR-RAISES red.

## Launch findings routing (Owner directive)

- Finding 2 (wall below the fresh floor): guard built in 03-03.
- Findings 1, 3 and 4: already fixed on feature/knowledge-acquisition (014283a9e, a68836237, 7d1603178) or on
  uaef/v1 (20ff285e4). Not re-fixed. UKDL entries go to W8 (phase 9) and certification cases to W7 (phase 8).

## Gaps / debt

- `tools/test_autocompact_per_session.py` 33/38 on this host. It is outside phase 3's files and never imports
  them.
- The push to origin is refused by ovo-push-gate (recorded by epoch 6). Commits are local on uaef/v1.
