---
phase: 02-w1-certified-durable-job-primitive
plan: 02
subsystem: durable-job
tags: [uaef, durable-job, fencing, lifecycle, idempotency, process-identity, mutation-drills]
requires: [02-01]
provides: [modules/durable_job, tools/job.py]
affects: [W2 gsd_epoch child hold, W2 gsd_mission obligations]
key-files:
  created: [modules/durable_job/__init__.py, modules/durable_job/store.py, modules/durable_job/procident.py, tools/job.py, tools/test_durable_job.py]
  modified: [vault/liveness/reachability_registry.json]
key-decisions:
  - "durable_job declared PLANNED in the liveness registry; consumer = W2 wiring (gsd_epoch, gsd_mission). tools/ is outside the scanner's aperture, so tools/job.py does not count as a reaching surface."
  - "LeaseStore left as is: the registry already declares lease/* PLANNED with an Owner-queue item, and provider_routing/ledger imports lease/store."
metrics:
  commit: 54ef4bc55
  completed: 2026-12-10
---

# Phase 2 Plan 02: durable_job store + CLI - Summary

Fenced SQLite job store, process identity and the `tools/job.py` CLI, certified by V-DJ-* gates with three mutation drills.
The code was written by epoch 5, which hit the token cap before committing it. Epoch 6 re-ran the gates and committed it in `54ef4bc55`.

## Evidence (epoch 6, 2026-12-10)

- `python tools/test_durable_job.py` -> `23 passed, 0 failed`, exit 0. Rows:
  IDEMPOTENT-ENQUEUE, JOBID-DERIVED, FENCE-STALE-REFUSED, FENCE-HOLDER-OK, LIFECYCLE-ILLEGAL-REFUSED, EVENT-TRAIL,
  CLASS-TIMEOUT, UNSAFE-NEVER-AUTO-RETRIED, RECOVER-BY-CLASS, CANCEL-IS-A-FLAG, RESULT-IMMUTABLE,
  INPUT-VERSION-INVALIDATES, ACK-SEPARATION, DURABLE-REOPEN, PROCIDENT-RECYCLE, KILL-ONLY-OWN,
  CLI-ENQUEUE-RUN, CLI-JSON-READS, CLI-TIMEOUT-KILLS-TREE, CLI-CANCEL, MUT-FENCE, MUT-INPUT-VERSION, MUT-ACK-SEPARATION.
- Each mutation drill flips its module-level switch (`_FENCE_SQL`, `_CHECK_INPUT_VERSION`, `_REQUIRE_DELIVERED_BEFORE_CONSUMED`)
  and its named probe turns red, so the gates can return the other answer.
- `python modules/liveness/reachability.py`: before the registry entry, exit 1 with 3 gate offenders
  (`durable_job/__init__`, `/procident`, `/store`); after it, exit 0 with 0 offenders (558 modules, 399 reachable, 159 orphan, unchanged).

## Deviations

None in code. The commit leaves out the hook-generated `docs/{arch,changelog,constitution,prd}/*durable_job*` and `*job.py*` stubs,
following prior UAEF commits, which also left them out.

## Self-Check: PASSED
