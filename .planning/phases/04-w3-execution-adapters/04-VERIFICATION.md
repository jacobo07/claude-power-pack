---
phase: 04-w3-execution-adapters
status: passed
verified: 2026-12-11
verifier: worker epoch 10 (main thread). An independent pp-code-reviewer pass was dispatched but its report did not return before the epoch-10 context wall; epoch 11 re-runs it.
---

# Phase 4 VERIFICATION: W3 execution adapters

## Goal (04-CONTEXT)
Adapters for local, carrier, Messages API async tools and Managed Agents; every outcome through the fenced
store; done-gate V-DJ-ADAPT-*; live API rows BLOCKED, never PASS.

## Decision coverage
| Decision | Where | Gate(s) | Result |
|---|---|---|---|
| D1 contract, store-only writes | adapters/base.py | BASE-ROWS, BASE-ABSTRACT | PASS |
| D2 local, ProcIdent, kill_tree, class landing | adapters/local.py | LOCAL-* (6) | PASS (live) |
| D3 carrier, one job, UNVERIFIED without claude | adapters/carrier.py | CARRIER-* (3) | PASS |
| D4 manual loop, recorded transport | adapters/messages_async.py | MSG-1..10 | PASS (contract) |
| D5.1-D5.10 async-tools rules | messages_async.py | MSG-1..MSG-10, one per rule | PASS |
| D6 Managed Agents detection + async_tools default | adapters/managed_agents.py | MA-CONTRACT, MA-LIVE-BLOCKED | PASS (contract) |
| D7 row vocabulary, BLOCKED never PASS | base.py | BASE-ROWS, MSG-CAP, MA-LIVE-BLOCKED | PASS |
| D8 three mutation drills | test file | MUT-END-TURN-RUNNING, MUT-STATUS-AND-IS-ERROR, MUT-WAIT-TOOL-DROPPED | each mutant caught |
| D9 SDK types | probe of anthropic 2.10.0 | (recorded in 04-02-SUMMARY) | absent -> plain dicts |

## Commands run (2026-12-11, this host)
- `python tools/test_durable_job_adapt.py` -> exit 0, 27/27
- `python tools/test_durable_job.py` -> exit 0
- `python tools/test_durable_job_int.py` -> exit 0
- `python modules/liveness/reachability.py` -> exit 0, gate offenders 0

## Rows that are not PASS (by design)
- Messages API live: BLOCKED (no ANTHROPIC_API_KEY / auth token, `ant` absent, no spend authorization).
- Managed Agents live: BLOCKED in every configuration (contract-only scope).
- Carrier live: UNVERIFIED where `claude` is not on PATH.
These go to the W8 done-gate as BLOCKED/UNVERIFIED rows. They are never counted as PASS.

## Deferred
Router/backpressure is W4 (phase 5) and the consumer of every adapter. Remote GEX44 is W5 (phase 6).
