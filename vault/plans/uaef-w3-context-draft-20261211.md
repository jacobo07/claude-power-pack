# Draft 04-CONTEXT (W3 execution adapters): epoch 7, 2026-12-11

Epoch 7's session budget breaker blocked writing `.planning/phases/04-w3-execution-adapters/04-CONTEXT.md`.
The next worker copies this file there verbatim (it was written as that file), commits it, then plans phase 4.
Source of truth: `vault/plans/uaef-campaign-20261210.md`, the W3 row and the Adapters table.
Done-gate: V-DJ-ADAPT-*; live API rows are marked BLOCKED and never PASS.

## Decisions

- D1. Location: `modules/durable_job/adapters/{base,local,carrier,messages_async,managed_agents}.py`. The base
  contract has `capabilities()` (detected, never assumed), `submit`, `poll`, `cancel` and `result`. Every
  outcome goes through the fenced store (`integration.start_run/end_run`). An adapter never writes job rows directly.
- D2. `local`: subprocess under `procident.popen_group_kwargs()`, with the ProcIdent recorded. On timeout or cancel,
  `kill_tree` runs and the state is OUTCOME_UNKNOWN for effectful classes, FAILED for `pure`. Certified live.
- D3. `carrier`: a thin adapter over `agent_carrier_run.run`, which has registered a `carrier_run` job since 03-02.
  No second registration. Live only where `claude` is on PATH; otherwise UNVERIFIED.
- D4. `messages_async`: a manual loop over an injected transport (`anthropic` 2.10.0 installed). Contract-certified
  against a recorded transport (a fake `messages.create` that replays fixtures and records request bodies).
  Live is BLOCKED: no ANTHROPIC_API_KEY, `ant` not installed. It never asks for a key and never spends.
  The SDK tool runner is not used: it answers `wait` with "tool not found".
- D5. Async-tools rules, one V-DJ-ADAPT-MSG-* test each. Source: claude-api skill `shared/async-tools.md`, read
  2026-12-11; docs: platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools.md and the pages it links.
  1. A slow call is answered at once with `status:"running"` (short content plus the job id). The durable job id
     is the work id.
  2. `{"type":"wait_20261101","name":"wait","max_wait_seconds":N}` is in `tools` from request 1, on every request.
  3. A wait is held only when every call in the response is `wait` and a call is running. The limit is
     min(timeout_seconds, max_wait_seconds). Answers: "A result arrived." / "No news. The wait ended after {s}
     seconds." / "No call is running."
  4. One result per call per message, tool_result blocks before any text, nothing after a final result. A block
     never carries both `status` and `is_error`. A `failed` result's content is non-empty text.
  5. `end_turn` with a call running does not end the loop: a bounded idle wait, then the late results are sent.
  6. An empty response, or one stopped for a reason other than tool_use/end_turn, is left out of messages.
     The replace table applies (first running result + final -> replace; first running result + running -> hold;
     progress update + any -> merge).
  7. End early: a `failed` result that starts with the job id and ends "This tool call was stopped before it
     finished. Its outcome is unknown.". A held wait is answered in the same message. The work is stopped in code.
  8. Each status lands in the store: running = RUNNING, final = SUCCEEDED/FAILED, stopped = OUTCOME_UNKNOWN for
     effectful classes. Delivery and consumption acks are separate.
  9. `max_retries=10`. A repeated call returns the existing job (idempotency key), not a second run.
  10. Tool output is untrusted: name its source and escape angle brackets in third-party text.
- D6. `managed_agents`: detection plus the contract only (`async_tools: {"type":"enabled"}` as the session default).
  Live is BLOCKED. No session is created.
- D7. Row vocabulary: PASS / BLOCKED (credential or spend) / UNVERIFIED (tool absent). BLOCKED is never counted as PASS.
- D8. Mutation drills that must turn a gate red: the loop ends on end_turn with a call running; a block carries
  both status and is_error; the wait tool is dropped after request 1.
- D9. Open premise: does `anthropic` 2.10.0 have the types for the wait tool and `status`? If not, use plain
  dicts. No SDK upgrade without the Owner.

## Deferred
Remote GEX44 is W5 (phase 6). Router and backpressure are W4 (phase 5). Live Messages / Managed Agents
certification is BLOCKED on an Owner credential and spend authorization.
