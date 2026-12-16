---
phase: 01-w0-reality-scan-persisted-baseline-benchmark-x-recorded-miss
plan: 01
subsystem: uaef-baseline
tags: [uaef, baseline, instrument, two-pole-gates]
requires: []
provides: [tools/uaef_baseline.py, tools/test_uaef_baseline.py]
affects: [W7 X-prime comparison]
key-files:
  created: [tools/uaef_baseline.py, tools/test_uaef_baseline.py]
  modified: []
key-decisions:
  - "Only settings paths are displayed with `~`; a chooser outside the repo keeps its basename (`_settings_display`)."
metrics:
  commit: 02b4513f0
  completed: 2026-12-10
---

# Phase 1 Plan 01: Baseline instrument + V-UAEFB two-pole gates — Summary

The baseline instrument `tools/uaef_baseline.py` measures the pre-fabric machinery: three workloads
(short_sync, long_sleep, repeat_call; n>=3 each) and four facts (F1, F2, F3, CHILD_WAIT_EXPIRY).
Every probe is driven from both poles by `tools/test_uaef_baseline.py`. Committed in `02b4513f0`.

## Evidence (re-run 2026-12-10, worker epoch 4, before writing this SUMMARY)

Command: `python tools/test_uaef_baseline.py` → `22 passed, 0 failed`, exit 0.
`Test-Path modules/durable_job` → `False` (no fabric code yet).

Key rows:
- `V-UAEFB-F1-UNFENCED-ON-CURRENT verdict=UNFENCED final=COMPLETE src=modules/knowledge_acquisition/store.py:295-320`; pole `V-UAEFB-F1-FENCED-POLE verdict=FENCED`.
- `V-UAEFB-F2-NO-FSYNC-ON-CURRENT NO_FSYNC tools/continuation_transport.py:357-367`; poles FSYNC_PRESENT and NOT_FOUND.
- `V-UAEFB-CHILD-WAIT-1800-ON-CURRENT EXPIRES_AFTER_S=1800 tools/gsd_epoch.py:71 expired_line=408 lost_branch=[460, 462]`; poles 7200 and NOT_FOUND.
- `V-UAEFB-F3-DISCARDED-ON-CURRENT DISCARDED/UNREGISTERED`; poles WRITTEN and REGISTERED; the row carries the settings path only.
- `V-UAEFB-REPEAT-DUPLICATES-ON-CURRENT DUPLICATES [2, 2, 2]`; pole IDEMPOTENT.
- Chooser: CORRECT, WRONG_ASYNC and NO_CHOOSER all reachable.
- `V-UAEFB-TRIALS-FLOOR rc=2 exists=False` (n=2 refused, nothing written).
- `V-UAEFB-HYGIENE-NO-LEAK {"spawned": 11, "killed_at_exit": 0, "leaked": 0}`.
- Medians in the test run on this host: short_sync sync 155 ms vs background caller 15 ms;
  long_sleep (1 s) blocked a synchronous caller for 1151 ms vs 19 ms in the background.
- Forbidden-literal check at 01-01 commit time: `forbidden: []`.

## Deviations from Plan

**1. [Rule 1 - Bug] chooser path displayed as a `~/...` path**
- Found during: first gate run (`V-UAEFB-CHOOSER-CORRECT-SYNC` failed).
- Fix: `_settings_display` applies `~` only to settings paths; the rerun was 22/22.
- Commit: 02b4513f0.

## Self-Check: PASSED
- `tools/uaef_baseline.py` and `tools/test_uaef_baseline.py` exist; commit 02b4513f0 is in `git log`.
