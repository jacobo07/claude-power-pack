---
phase: 03-w2-cpp-integration-of-durable-jobs
plan: 02
requirements: [UAEF-W2-WIRE]
status: complete
commit: d79d112e5
key-files:
  modified: [modules/durable_job/integration.py, tools/gsd_epoch.py, tools/gsd_mission.py, tools/mission_binding.py,
             tools/agent_carrier_run.py, tools/background_verifier_run.py, tools/test_durable_job_int.py,
             tools/test_agent_run_accounting.py]
---

# 03-02 Summary: wiring durable_job into the live paths

The adapter from 03-01 now sits on five live paths: saved child obligations register as durable jobs,
`decide_turn_end` consults the store (HOLD on a live child or an unconsumed result, `children_recoverable`
instead of `children_lost`), the rehydration card carries a DURABLE JOBS section, `agent_carrier_run.run`
registers an `effectful-unsafe` `carrier_run` job, and `background_verifier_run` registers a `pure` job per run.
Each call site is wrapped so a store exception or `CPP_DURABLE_JOB=off` leaves its old behaviour.

## Must-haves, with evidence (re-run 2026-12-11, epoch 7)

| Truth | Evidence |
|---|---|
| saved obligations register, same ids on repeat | V-DJ-INT-WIRE-REGISTER |
| HOLD when transcript says CLEAR but the store holds a live child / unconsumed result | V-DJ-INT-WIRE-EPOCH-HOLD, -WIRE-EPOCH-RELEASE |
| `children_recoverable` instead of `children_lost` | V-DJ-INT-WIRE-EPOCH-RECOVERABLE |
| card carries DURABLE JOBS | V-DJ-INT-WIRE-CARD |
| carrier lands SUCCEEDED/FAILED or OUTCOME_UNKNOWN on timeout; verifier registers a pure job | V-DJ-INT-CARRIER-FAILED-RECORDED, -CARRIER-TIMEOUT-UNKNOWN, -VERIFIER-RECORDED |
| kill switch / store exception leave call sites unchanged | V-DJ-INT-WIRE-KILL-SWITCH |
| mission suites stay green | test_gsd_epoch 111/111, test_mission_continuity 38/38, test_gsd_mission 248/248, test_agent_carrier_run 19/19, test_agent_run_accounting 19/19 |
| durable_job reachable, gate exit 0 | `python modules/liveness/reachability.py` exit 0 |

## Deviations

- The commit was landed as `wip(03-02)` by epoch 6 at its context wall, before the mission suites were re-run.
  Epoch 7 re-ran all of them (numbers above) before writing this summary; no code changed.
- `test_agent_run_accounting.py` gained 2 lines pointing `CPP_DURABLE_JOB_DB` at a temp file, so the
  runs it replays never write job rows into the real store.
