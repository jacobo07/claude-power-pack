# 04-REVIEW: pp-code-reviewer pass on messages_async.py / managed_agents.py (epoch 10, 2026-12-11)

Verdict: APPROVE with notes. 0 CRITICAL, 0 HIGH, 2 MEDIUM, 3 LOW. managed_agents.py: no findings.
Reviewer claims; epoch 11 verifies each before fixing.

## Status (epoch 11, 2026-12-11): items 1-5 FIXED, all verified as real against the code first
- M1: `_first_result` answers every call with a failed "not started" result once `stop_event` is set (no submit).
  Gate V-DJ-ADAPT-MSG-11-NO-START-AFTER-STOP.
- M2: the slow branch catches builder/submit errors -> failed result; `local.py` finishes the claimed job FAILED
  ("not started: ...") when Popen raises OSError; `run()`'s finally only answers calls stored in the transcript.
  Gates V-DJ-ADAPT-MSG-12-BUILDER-RAISES, V-DJ-ADAPT-LOCAL-MISSING-BINARY.
- L3: the repeat path goes through `_deliver` (delivered/consumed acks). L4: `_stop_running` re-polls and uses
  `_final_for` when the job is terminal. L5: a second `run()` on one loop raises RuntimeError (pinned in MSG-12).
- Two-pole check: the 3 new gates FAIL against HEAD 8ecd1a9ca's adapters (27/30) and PASS on the fix (30/30).
  test_durable_job 23/23, test_durable_job_int 24/24, reachability exit 0.
- Not changed: `self.deferred` / PROGRESS stay as the unused hold row (no producer yet; W4 may add one).

## MEDIUM
1. messages_async.py ~289-291: after `stop_event` is set, `_first_result()` still runs for non-wait calls in the
   same response, so `adapter.submit()` launches new effectful jobs after a stop (later cancelled ->
   OUTCOME_UNKNOWN). Violates D5.7. MSG-7 misses it (only a wait call in that response).
   Fix: when stopped, answer non-wait calls with a failed "not started" result, no submit. Add a gate with
   `[wait, run_tests]` arriving after stop.
2. messages_async.py ~166/291 + finally ~253-255 + local.py ~37-43: an exception in a slow tool's argv builder,
   or in Popen, is uncaught. The response is never stored, but the `finally` adds results for calls that are not
   in the transcript. On a Popen failure, local.py has already run enqueue+claim, so the job sticks in RUNNING
   forever, and a repeat with the same idempotency key waits on it until idle_limit.
   Fix: try/except in the slow branch -> failed block; in local.py `st.finish(jid, fence, "FAILED")` when Popen
   raises. Add gates: a builder that raises; argv naming a missing binary.

## LOW
3. messages_async.py ~172: the D5.9 repeat path drops `rid`, so it records no delivered/consumed ack.
   Fix: route it through `_deliver`.
4. messages_async.py ~215-221: `_stop_running` always writes STOPPED_TAIL. A job that finished SUCCEEDED/FAILED
   just before the cancel is mis-reported. Fix: re-poll after the cancel wait and use `_final_for` when terminal.
5. messages_async.py ~248: `run()` resets only `messages`. `requests`, `stop_event`, `last_results` and
   `delivered` leak into a second run on the same instance. Fix: reset them or refuse a second run.
Dead code: `self.deferred` is written and never read. PROGRESS is never produced (the hold row exists only in
`merge_result` + its unit test).
