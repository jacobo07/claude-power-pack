# Phase 3 (W2): CPP integration of durable jobs -- Context

Source of truth: `vault/plans/uaef-campaign-20261210.md`, "Convergence edges" (lines 87-92) and the W2 row
(line 120). Discuss skipped (workflow.skip_discuss=true); research skipped (the plan's Reality Scan plus the
call sites read by epoch 6 are the research). Launch findings: `vault/plans/uaef-launch-findings-20261210.md`.

## Done-gate (from the plan)
`tools/test_gsd_epoch.py`, `tools/test_mission_continuity.py` and `tools/test_gsd_mission.py` stay green. The new
V-DJ-INT-* gates include a **fresh-agent resume** test that works from the store alone, with no transcript and no conversation.

## Call sites (read at HEAD 25c8e26f7)
- `tools/gsd_mission.py:2943` `_save_child_obligations`: on a failed worker, pending children become
  `KILLED_WITH_PARENT` obligations through `mission_binding.capture_obligations` (`tools/mission_binding.py:374`).
- `tools/gsd_epoch.py:316` `child_work` (transcript-only verdict CLEAR/HOLD/EXPIRED/UNKNOWN) and `:442`
  `decide_turn_end`, which records EXPIRED children as `children_lost` (`:460-462`).
- `tools/gsd_mission.py:5148` `render_card` -> `mb.card_lines(rec)` (`tools/mission_binding.py:428`).
- `tools/agent_carrier_run.py:316` `run` (subprocess.run with a timeout, then the result goes only to a returned dict).
- `tools/background_verifier_run.py:367` `main` (a detached Stop-hook child, fail-open).

## Decisions
- D1. One adapter module, `modules/durable_job/integration.py`. Every call site calls it through a fail-open
  wrapper: an exception or `CPP_DURABLE_JOB=off` leaves the current behaviour byte-identical. No second authority.
- D2. Obligation -> job: `kind="child_obligation"`, `idempotency_key=<tool_use_id>`, `input_version="1"`, class
  `checkpointable` (the residual can be re-run from its saved prompt). The payload carries `prompt_ref`, `what` and the child kind.
  Repeat registration returns the same job_id (W1 idempotency).
- D3. Store-backed child verdict:
  - HOLD when the store has a RUNNING job of the mission whose recorded process is still alive (procident), or a
    result delivered to the mission's consumer and not consumed.
  - QUEUED obligation jobs with no live process are RECOVERABLE. They never HOLD, so a dead executor cannot stall the mission.
  - `decide_turn_end` records `children_recoverable` (job ids) in place of `children_lost` when the store has those children.
  - The transcript verdict still runs first and is unchanged. The store can only add a HOLD or turn "lost" into "recoverable".
- D4. Card section "DURABLE JOBS": outstanding jobs (state, class, prompt_ref) and unconsumed results, at most 5
  each, plus the exact `tools/job.py` commands to claim or ack them.
- D5. Fresh-agent resume = `integration.resume_next(mission_id, worker)`. It claims the oldest RECOVERABLE job and returns
  its fence and payload (`prompt_ref`). The successor runs it, then `put_result` + `finish` + delivered/consumed acks. The test runs this
  in a NEW python process that opens only the DB path.
- D6. Carrier and verifier registration: `agent_carrier_run.run` registers a `carrier_run` job (class
  `effectful-unsafe`: it spends tokens and may write files), claims it, and finishes it SUCCEEDED/FAILED, or
  OUTCOME_UNKNOWN on timeout (W1 timeout semantics). The reply sha goes in as the result. `background_verifier_run.main` registers
  a `pure` `background_verifier` job per run.
- D7. Launch findings: the wall-below-fresh-floor guard is the only code item that fits W2 (it sits on the rotation path).
  UKDL entries go to W8, certification cases to W7. The fixed commits on feature/knowledge-acquisition are not re-fixed.
- D8. DB location: `store.default_db_path()` (env `CPP_DURABLE_JOB_DB`); tests always pass a temp path.
