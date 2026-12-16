---
phase: 05-w4-async-router-dependency-dag-invalidation-backpressure-pre
plan: 01
status: complete
completed: 2026-12-11
commits: [a901072c9, 8bb13e2c6]
covers: [A1, A2, A3, A4, D4]
requirements: [UAEF-W4]
---

# 05-01 SUMMARY: Async router, config and `job.py route`

## What landed
- `modules/durable_job/router.py`: `Route(modality, rule, reasons, inputs)` with `to_dict()`;
  `load_config`, `classify`, `expected_duration`, `decide`. Rules in A2 order: `off`, `durable-required`,
  `durable-duration`, `background-duration`, `sync-default`. Drill switches `_HONOR_OFF_SWITCH` and
  `_MIN_SAMPLES`. Inputs carry `command_sha256` only; the raw command never leaves the module (T-05-01).
- `vault/config/durable-job-router.json` (schema `durable-job-router/1`): background_s 30, durable_s 600,
  per_job_mb 1500, admitted_ttl_s 300, unknown_default_s 0. Class static defaults:
  - test-suite 120 s;
  - build 180 s;
  - audit 60 s;
  - install 120 s.

  All four are at or above 30 s, so an unmeasured long class routes BACKGROUND, never DURABLE on a guess.
- `tools/job.py route [--class] [--route-class] [--has-dependents] [--outlive-session] [--json] -- CMD...`,
  additive under contract `cpp-job-cli/1`. It passes the open store, so the measured history is used.
- `tools/test_durable_job_route.py`: the V-DJ-ROUTE gate file that 05-02 and 05-03 append to.

## Evidence (epoch 12, 2026-12-11, this host)
- `python tools/test_durable_job_route.py` exit 0, **12/12**:
  - TRACER, run as a real `job.py` subprocess;
  - SYNC, BACKGROUND, DURABLE-REQUIRED, DURABLE-DURATION, OFF, MEASURED-VS-STATIC, UNKNOWN-CLASS,
    CONFIG-FALLBACK, EXPLAINS;
  - MUT-OFF-SWITCH and MUT-MIN-SAMPLES: both mutants turned their probes red.
- `python tools/test_durable_job.py` 23 passed, 0 failed. `test_durable_job_adapt.py` 30/30.
  `test_durable_job_int.py` 24 passed, 0 failed.
- `python modules/liveness/reachability.py` exit 0, after `durable_job/router` was declared PLANNED (below).

## Deviations
- **Pattern boundary widened.** Class patterns now start with `(^|[\s\\/"'])` instead of `(^|\s)` and accept
  an optional quote after the interpreter. Without this, `C:\...\python.exe -m pytest` and `"python" tools/test_x.py`
  classified as `unknown`. Both forms are inside the Python/JS regex subset.
- **Lease-expired attempts are excluded from the median.** Their `ended_at` is the recovery time, not a run
  end, so it is not a duration sample.
- **New `--route-class` flag on `route`.** It lets a caller name the class directly (a carrier's own kind). This
  is additive.
- **`durable_job/router` declared PLANNED in `vault/liveness/reachability_registry.json`.** Today `tools/job.py`
  is its only caller, and it sits outside the scanner's aperture. Plan 05-03 wires the ordinary paths (the hook
  and the `/cpp-gsd-long` route line) and removes the entry by name.
- **Executed in the main thread, not by a gsd-executor subagent.** This follows the documented pattern of
  epochs 3, 6 and 10. The harness worktree isolation would branch from origin/main, which has none of the uaef
  work, so the base-check guard would refuse the dispatch.

## Limits
- The median uses up to 50 of a class's newest finished attempts, classified by `payload.argv` or by
  `payload.route_class`. Jobs enqueued without an argv count only when they carry `route_class`.
