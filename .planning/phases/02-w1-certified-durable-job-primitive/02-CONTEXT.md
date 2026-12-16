# Phase 2 (W1): Certified Durable Job Primitive -- Context

Source of truth: `vault/plans/uaef-campaign-20261210.md`, sections "Architecture decision" (items 1-7)
and the W1 row of "Execution waves". Discuss skipped (workflow.skip_discuss=true); decisions below are
derived from that approved plan, not new preference.

## Done-gate (from the plan)
`tools/test_durable_job.py` (V-DJ-*) exit 0, including mutation drills: removing the fence check,
the input_version check, or the delivery/consumption ack separation each turns a named gate red.
F1, F2, F3 fixed, each proven by `tools/uaef_baseline.py` probes reading the other pole
(F1 FENCED, F2 FSYNC_PRESENT, F3 WRITTEN/...), without changing the committed baseline X.

## Decisions
- D1. Store: SQLite WAL + `BEGIN IMMEDIATE`, same pattern as `modules/knowledge_acquisition/store.py`.
  stdlib only.
- D2. Identity: `job_id = sha256(mission_id|kind|idempotency_key|input_version)[:32]`; `enqueue` of an
  existing job returns it (idempotent repeat call). `attempt` rows carry a monotonic `fence`
  (per-job counter); every attempt-scoped mutation is a single UPDATE guarded by `fence = ?`.
- D3. Lifecycle states: QUEUED, ADMITTED, RUNNING, SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN,
  WAITING_DEP, BLOCKED_AUTH, INVALIDATED. Illegal transitions raise. `cancel_requested` is a flag,
  not a state. Timeout of an effectful class -> OUTCOME_UNKNOWN, never FAILED.
- D4. Job classes: pure, checkpointable, effectful-idempotent, effectful-unsafe. `retry_allowed()`
  answers per class; effectful-unsafe in OUTCOME_UNKNOWN is never retried automatically.
- D5. Results: immutable rows (result_id, sha256, manifest json, input_version). Acks are a separate
  table keyed (result_id, consumer_id, kind in {delivered, consumed}). Consumed requires delivered.
  A result whose input_version != the job's current input_version reads as INVALIDATED, never current.
- D6. Process identity: (pid, creation time, cmdline sha256). `same_process()` compares all three.
  Windows creation time via `wmic`-free path: `psutil` if importable, else ctypes GetProcessTimes;
  POSIX via /proc/<pid>/stat. Tree kill: `taskkill /T /F` on Windows, killpg on POSIX, only for
  pids the store recorded as its own workers.
- D7. Dependencies and admission (DAG, resource_admission) are W4 per the waves table; W1 only adds
  the `depends_on` column so W4 needs no migration.
- D8. CLI `tools/job.py`: enqueue | status | list | cancel | run (local subprocess, single attempt),
  `--json` on read verbs. W5 freezes the JSON contract; W1 just emits stable keys.
- D9. LeaseStore (`modules/lease/store.py`): decided in 02-02 from the liveness registry; recorded in
  STATE.
- D10. The launch findings (`vault/plans/uaef-launch-findings-20261210.md`) belong to W2/W7/W8 and
  are not touched here (Owner directive).
