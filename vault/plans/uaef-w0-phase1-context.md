# UAEF Phase 1 (W0): staged CONTEXT + worker handoff (epoch 3, 2026-12-10)

Written under the session budget breaker (closeout allowance), because the GSD phase dir write was refused.
Next worker: copy the block below to
`.planning/phases/01-w0-reality-scan-persisted-baseline-benchmark-x-recorded-miss/01-CONTEXT.md`, commit it,
then run `/gsd-plan-phase 1` (workflow.skip_discuss=true, so this IS the discuss output).

## Facts verified this epoch
- git: HEAD 20ff285e4 on `uaef/v1`; only `.pp-capabilities` untracked.
- GSD: 0/9 phases; phase 1 has_context=false, has_plans=false; `workflow.skip_discuss=true`.
- Mission m-d42e24d16091 was LAUNCHING (epoch 3, pending worker_start bg_id 0000e0b8). This worker acked it with
  `python tools/gsd_mission.py session-start --session 0000e0b8-2a84-49b6-9679-73da4a7a6631 --source worker-epoch3`
  at 2026-12-10T22:48:01+01:00 -> record shows `state=RUNNING epoch=3 owner=0000e0b8-...` (the `worker_acked`
  event W0's done-gate asks for).

## CONTEXT (paste as 01-CONTEXT.md)

# Phase 1: W0 Reality scan persisted, baseline benchmark X recorded, mission launched - Context

**Gathered:** 2026-12-10 · **Status:** Ready for planning · **Mode:** Auto-generated (discuss skipped via workflow.skip_discuss)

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
