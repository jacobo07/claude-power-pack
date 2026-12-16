---
phase: 01-w0-reality-scan-persisted-baseline-benchmark-x-recorded-miss
plan: 02
subsystem: uaef-baseline
tags: [uaef, baseline, check-validator, w0-done-gate]
requires: [01-01]
provides: [vault/programs/uaef/baseline-X.json, "tools/uaef_baseline.py --check"]
affects: [W7 X-prime comparison]
key-files:
  created: [vault/programs/uaef/baseline-X.json]
  modified: [tools/uaef_baseline.py, tools/test_uaef_baseline.py]
key-decisions:
  - "baseline-X.json was recorded by worker epoch 4 (file mtime 2026-12-10 23:09 local) and left uncommitted; epoch 5 validated it rather than re-recording, because re-running until it agrees is forbidden and the instrument sha still matches."
metrics:
  commit_task1: 40af1544f
  completed: 2026-12-10
---

# Phase 1 Plan 02: `--check` validator + baseline X - Summary

Task 1 (`--check` + six V-UAEFB-CHECK gates) landed in `40af1544f`. Task 2 recorded X into
`vault/programs/uaef/baseline-X.json` on pre-fabric code; this summary carries its evidence.

## Evidence (all re-run by worker epoch 5, 2026-12-10)

- `Test-Path modules/durable_job` -> `False` (X is pre-fabric).
- `python tools/test_uaef_baseline.py` -> `28 passed, 0 failed`, exit 0.
- `python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X.json` -> 13 `PASS` rows
  (schema, label, instrument_sha256, short_sync_present, workload:short_sync/long_sleep/repeat_call,
  fact:F1/F2/F3/CHILD_WAIT_EXPIRY, child_wait_not_waited, hygiene), `INFO instrument_sha_matches_current=True`, exit 0.
- Home-path check (plan's one-liner) -> `home-path hits: 0`.

## Readings in X (from the JSON, all n=5)

| Item | Reading | Expected | Match |
|---|---|---|---|
| F1 | UNFENCED (stale worker-A completion overwrote worker-B's lease, no error) | UNFENCED | yes |
| F2 | NO_FSYNC | NO_FSYNC | yes |
| F3 | DISCARDED/UNREGISTERED | DISCARDED/UNREGISTERED | yes |
| CHILD_WAIT_EXPIRY | EXPIRES_AFTER_S=1800 | 1800 | yes |
| short_sync | chooser ABSENT, expected sync; median sync 206.7 ms, bg total 170.2 ms, bg caller blocked 20.9 ms | chooser ABSENT | yes |
| long_sleep (2 s) | chooser ABSENT; median sync 2162.6 ms, bg total 2154.1 ms, bg caller blocked 16.8 ms | - | - |
| repeat_call | DUPLICATES (subprocess.run, no job registry) | DUPLICATES | yes |
| process hygiene | spawned 10, leaked 0 | leaked 0 | yes |

No reading differs from the expected current-code facts.

## W0 done-gate (campaign plan line 118)

- `Test-Path vault/plans/uaef-campaign-20261210.md` -> `True`.
- Baseline JSON exists and passes `--check` (above).
- Ledger one-liner -> `worker_acked rows: 2`, exit 0.
- Mission record `m-d42e24d16091`: was `LAUNCHING` epoch 5 at wake; this worker acked it via
  `gsd_mission.py session-start`; now `RUNNING` epoch 5.
- Launch findings (`vault/plans/uaef-launch-findings-20261210.md`) were committed in `52a04ee89`.

## Deviations

None in code. The JSON was produced by the previous epoch and only validated here.

## Self-Check: PASSED
