---
phase: 03-w2-cpp-integration-of-durable-jobs
plan: 01
requirements: [UAEF-W2-INT]
status: complete
commit: 41ce8d4c4
key-files:
  created: [modules/durable_job/integration.py, tools/test_durable_job_int.py]
  modified: [vault/liveness/reachability_registry.json]
---

# 03-01 Summary: durable_job integration adapter

`modules/durable_job/integration.py` is the one surface CPP call sites use to reach the W1 store:
`register_obligations`, `store_verdict`, `card_lines`, and the claimed-run helper. Every entry point
returns its neutral value when `CPP_DURABLE_JOB=off` or when the store raises.

## Must-haves, with the gate that observed each (re-run 2026-12-11, epoch 7: 24/24)

| Truth | Gate |
|---|---|
| register is idempotent (same ids, one row each) | V-DJ-INT-REGISTER-IDEMPOTENT, -REGISTER-CLASS |
| live RUNNING job and unconsumed result HOLD; QUEUED with no process is RECOVERABLE | V-DJ-INT-LIVE-HOLDS, -UNCONSUMED-HOLDS, -RECOVERABLE-NOT-HOLD |
| dead or recycled pid does not HOLD | V-DJ-INT-DEAD-NO-HOLD, -RECYCLED-PID-NO-HOLD |
| card lists outstanding work with the job.py command; empty store gives [] | V-DJ-INT-CARD-LISTS, -CARD-EMPTY |
| a fresh process given only the DB path claims, reads, records, acks; verdict CLEAR afterwards | V-DJ-INT-FRESH-AGENT-RESUME |
| kill switch neutralises every entry point | V-DJ-INT-KILL-SWITCH |
| mutation: ignoring liveness turns DEAD-NO-HOLD red | V-DJ-INT-MUT-LIVENESS |
| claimed run lands OK / OUTCOME_UNKNOWN on timeout | V-DJ-INT-RUN-OK, -RUN-CLAIMED, -RUN-TIMEOUT-UNKNOWN |

## Deviations

None in scope. The module was declared in the reachability registry at 03-01 time; 03-02 wired it into
live call sites, and `python modules/liveness/reachability.py` exits 0.
