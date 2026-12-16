---
phase: 04-w3-execution-adapters
plan: 02
status: complete
completed: 2026-12-11
commits: [62483b444]
covers: [D4, D5, D6, D8, D9]
---

# 04-02 SUMMARY: Messages API async-tools loop and Managed Agents contract

## What landed
- `modules/durable_job/adapters/messages_async.py`: `MessagesAsyncLoop`, a manual loop over an injected
  transport. Slow tool calls start a durable local job (`LocalAdapter.submit(wait=False)`) and are answered
  at once with `status:"running"` naming the durable job id; the job's terminal state is the late result.
  `MessagesAsyncAdapter`: contract row PASS, live row BLOCKED. `make_live_transport` builds a client with
  `max_retries=10` and is never called on this host.
- `modules/durable_job/adapters/managed_agents.py`: SDK detection, `session_defaults()` forces
  `async_tools: {"type": "enabled"}`, `submit` returns the body it would send and sends nothing.
- 16 new gates in `tools/test_durable_job_adapt.py`: V-DJ-ADAPT-MSG-1..10 (one per D5 rule), MSG-CAP,
  MA-CONTRACT, MA-LIVE-BLOCKED, and the three D8 drills (MUT-END-TURN-RUNNING, MUT-STATUS-AND-IS-ERROR,
  MUT-WAIT-TOOL-DROPPED). Each drill flips a module switch and must turn its gate red.

## D9 resolution
`anthropic` 2.10.0 (installed) has no `wait_20261101` tool type and `ToolResultBlockParam` has no `status`
(keys: tool_use_id, type, cache_control, content, is_error, toolset_name). Plain dicts are used; no upgrade.
Wire format checked against the claude-api skill `shared/async-tools.md`, read 2026-12-11.

## Evidence (epoch 10, 2026-12-11, this host)
- `python tools/test_durable_job_adapt.py` exit 0, 27/27 (11 from 04-01 + 16 new); all 3 mutants caught.
- `python tools/test_durable_job.py` exit 0; `python tools/test_durable_job_int.py` exit 0.
- `python modules/liveness/reachability.py` exit 0 (messages_async, managed_agents declared PLANNED, consumer W4).

## Limits (stated, not hidden)
- Certification is against a recorded transport (fixtures + recorded request bodies). No live API call was
  made: no credential and no spend authorization. Live rows are BLOCKED and never counted as PASS.
- The loop does not relay new user messages during a hold and does not emit progress updates from job
  output. The replace table's progress rows are covered by `merge_result` unit cases, not by a live loop.
