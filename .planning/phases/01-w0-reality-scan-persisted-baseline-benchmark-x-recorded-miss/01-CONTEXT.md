# Phase 1: W0 Reality scan persisted, baseline benchmark X recorded, mission launched - Context

**Gathered:** 2026-12-10 Â· **Status:** Ready for planning Â· **Mode:** Auto-generated (discuss skipped via workflow.skip_discuss)

### Phase boundary
W0 of `vault/plans/uaef-campaign-20261210.md`. Done-gate: plan + baseline benchmark JSON exist; mission RUNNING with a
`worker_acked` ledger row. Already true: plan persisted (d09cc1ad5); worktree/branch/ROADMAP/UAEF-RESUMPTION (20ff285e4);
mission acked (above). Remaining: **baseline benchmark X**, the pre-fabric measurement W7 compares X' against.

### Decisions (Claude's discretion)
- Measure CURRENT code (before `modules/durable_job/` exists), n>=3 trials per workload, including at least one workload
  where async must NOT be chosen (short sync command).
- Rows record what the machinery does today: sync vs `run_in_background`-style wall time; repeat call duplicates work
  (no idempotency); a stale worker can complete a re-claimed knowledge_acquisition job (F1, store.py:306-320) as a
  measured fact; `continuation_transport.write_job` has no fsync (F2); `gsd_epoch` marks children EXPIRED after
  CHILD_WAIT_S=30 min (gsd_epoch.py:454-462, read not waited); `hooks/async_wrapper.js` discards its payload (F3).
- Output `vault/programs/uaef/baseline-X.json` + the instrument `tools/uaef_baseline.py`, so W7 reruns the same instrument.
- No paid API; kill only processes the benchmark spawns.
