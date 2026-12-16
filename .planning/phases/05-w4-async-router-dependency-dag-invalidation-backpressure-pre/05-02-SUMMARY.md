---
phase: 05-w4-async-router-dependency-dag-invalidation-backpressure-pre
plan: 02
status: complete
completed: 2026-12-11
commits: [fbd461fca, 298ab46cc, a88d7d618]
covers: [B1, B2, B3, B4, C1, C2, C3, C4]
requirements: [UAEF-W4]
---

# 05-02 SUMMARY: Dependency DAG, closure invalidation, admission and phase timings

## What landed
- **`modules/durable_job/store.py`** (no schema change, still `durable-job/1`):
  - **Cycle refusal at enqueue (B1)** covers the stored edges plus the new ones; a refused enqueue writes
    nothing.
  - **Initial state** follows the deps:
    - CANCELLED if a dep is cancelled;
    - INVALIDATED if a dep is invalidated;
    - WAITING_DEP if a dep is missing or not yet SUCCEEDED;
    - QUEUED otherwise.
  - **Unlock (B2):** the last dep's SUCCEEDED moves the dependent to QUEUED, inside `finish`'s transaction.
  - **Cancel cascade (B2):** runs from `request_cancel`, from `transition(CANCELLED)`, from `finish(CANCELLED)`,
    and from a job born CANCELLED. Each cascaded event's reason names the dep.
  - **FAILED and OUTCOME_UNKNOWN cascade nothing.**
  - **Transitive invalidation (B3):** the per-key supersede now reaches the whole chain of dependents. A RUNNING
    dependent is invalidated with `cancel_requested=1`.
  - **B4:** a result whose job is INVALIDATED reads INVALIDATED.
  - **New helpers:** `blocking_deps()` (MISSING for ids not enqueued yet), `note()` and `phase_timings()` (C3).
  - **Drill switches:** `_CHECK_CYCLES` and `_INVALIDATE_CLOSURE`.
- **`modules/durable_job/admission.py`:**
  - `cap()` implements C1 exactly. It reads RAM only through `resource_admission.read_available_mb`, uses the
    dict shape, and carries the source into its reasons.
  - `admit()` first releases stale ADMITTED reservations: a reservation older than `admitted_ttl_s`, measured
    from its latest event into ADMITTED. It then admits in created order under the cap, asking
    `resource_admission.refusal()` for each admission (C2).
  - When the RAM floor is what closed the cap, the event names the verdict (REFUSE_LOW_MEMORY or
    UNKNOWN_REFUSE), never a bare "full".
  - `CPP_RESOURCE_ADMISSION=off` skips the RAM term only (C4).
  - Drill switch: `_ENFORCE_CAP`.
- **`tools/job.py`:**
  - `enqueue --depends-on ID...`;
  - a new `admit [--json]` verb;
  - `run` admits a QUEUED job before claiming it. On refusal it exits 2, leaves the job QUEUED, and prints the
    verdict, the cap readout and the escape `CPP_RESOURCE_ADMISSION=off`;
  - `status` now includes `blocking_deps` and `timings`.
- **`tools/test_durable_job.py`:** its `cli()` helper sets `CPP_RESOURCE_ADMISSION=off` for the child, because
  those gates test the CLI, not this host's RAM. The CPU cap still applies. Admission itself is covered by
  V-DJ-ROUTE-CLI-RUN-ADMITS.

## Evidence (epoch 12, 2026-12-11, this host)
- `python tools/test_durable_job_route.py` exit 0, **31/31**. This plan added 19 rows:
  - DAG-CYCLE, DAG-WAITING, DAG-UNLOCK, DAG-CANCEL-CASCADE, DAG-FAILED-HOLDS;
  - RESULT-INVALIDATED (with a CURRENT pole), INVALIDATE-CLOSURE, INVALIDATE-SIBLING;
  - CAP-FORMULA (six poles: `available_mb` None, a reader that raises, cpu 0);
  - ADMIT-CAP, ADMIT-REFUSAL-RECORDED, ADMIT-OFF-RAM-ONLY, ADMIT-STALE-RESERVATION;
  - CLI-RUN-ADMITS, CLI-STATUS-BLOCKING, TIMINGS;
  - three drills, MUT-CYCLE, MUT-CLOSURE and MUT-CAP. Each one went red. MUT-CLOSURE's sibling control stayed
    green.
- `test_durable_job.py` 23 passed, 0 failed. `test_durable_job_adapt.py` 30/30. `test_durable_job_int.py`
  24 passed, 0 failed.
- `python modules/liveness/reachability.py` exit 0, after `durable_job/admission` was declared PLANNED. Plan
  05-03 removes that entry by name.
- **Real-host readout, unpinned** (`python tools/job.py --db <temp> admit --json`, with CPP_RESOURCE_ADMISSION
  unset):
  - available_mb 2754.1 (GlobalMemoryStatusEx), floor_mb 3000, per_job_mb 1500, cpu_count 16;
  - ram_term -1, so **cap 0**.

  At the time of the readout, this laptop was below the RAM floor, and `job.py run` would refuse with exit 2
  and the escape hint. This is the designed fail-closed behaviour. It means the durable `run` path on this
  host depends on free RAM, which is exactly what the 05-02 warning 3 predicted.

## Deviations
- **Tasks 1 and 2 share one commit (fbd461fca).** Both edit the same enqueue transaction in `store.py`.
- **A job born CANCELLED or INVALIDATED gets `cancel_requested=1`.** A job born CANCELLED also cascades to any
  dependent that was already waiting on its id.
- **Executed in the main thread.** See the 05-01 SUMMARY for why.

## Limits
- Dependents are found with a LIKE prefilter on the `depends_on` JSON, confirmed by decoding it. This is a
  table scan per transition, which is fine at the store's current size. An edge table would be the change if
  this ever grows.
