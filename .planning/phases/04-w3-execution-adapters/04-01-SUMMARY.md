---
phase: 04-w3-execution-adapters
plan: 01
status: complete
completed: 2026-12-11
commits: [df16d28ac]
covers: [D1, D2, D3, D7]
---

# 04-01 SUMMARY: adapter contract, local adapter, carrier adapter

Built by epoch 8 (committed as `wip(04)` df16d28ac), re-verified by epoch 10 with no code change.

## What landed
- `modules/durable_job/adapters/base.py`: row vocabulary PASS/BLOCKED/UNVERIFIED; `count_pass` counts only PASS;
  abstract `Adapter` (capabilities/submit abstract; poll/cancel/result read the fenced store).
- `adapters/local.py`: subprocess in its own process group, CHILD ProcIdent recorded on the attempt; timeout or
  cancel kills the tree and lands OUTCOME_UNKNOWN (effectful) / FAILED (pure); exit 0 -> SUCCEEDED + stdout result;
  repeat idempotency key returns the existing job.
- `adapters/carrier.py`: `claude` on PATH -> PASS else UNVERIFIED; submit delegates to `agent_carrier_run.run`,
  which registers the single `carrier_run` job; the adapter finds it, never enqueues a second.
- `tools/test_durable_job_adapt.py`: 11 V-DJ-ADAPT gates (BASE, LOCAL, CARRIER), both poles each.

## Evidence (epoch 10, 2026-12-11, this host)
- `python tools/test_durable_job_adapt.py` exit 0, 11/11 (grandchild of a timed-out effectful job verified dead).
- `python tools/test_durable_job.py` exit 0; `python tools/test_durable_job_int.py` exit 0.
- `python modules/liveness/reachability.py` exit 0.

## Deviations
None from the plan. Carrier live run is UNVERIFIED on a host without `claude` on PATH; it is never counted as PASS.
