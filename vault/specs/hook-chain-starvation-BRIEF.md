# BRIEF: hook-chain starvation (opened 2026-10-01, Owner "y")

Status: **OPEN, not started.** This is a task brief, not a spec. Write the spec before the first edit, because the
change touches the shared dispatcher every pane runs (T2: multi-file, regression risk).

## Symptom

- `[Stop-chain] context-watchdog.py Error: ETIMEDOUT after 20000ms`, logged as CRITICAL-GUARD-INERT.
- So the context-rollover step (`/kclear` capsule) does not fire at the wall. This happened in session 61a64b8e,
  2026-10-01.

## Measured 2026-10-01

Instrument: `watchdog_measure.py`, read-only over `~/.claude/logs`. It is in the TUA-X session c76fb99c scratchpad
and can be re-derived from this brief.

- **The watchdog itself is fast.** `context-watchdog.log` holds 260 judged turns today; recent ones took 3.0-6.7 s.
- **The chain is starved.** `hook-dispatcher-errors.log` holds 28,508 lines for the day.
  - In 2,263 distinct seconds, 5 or more members hit ETIMEDOUT together: the dispatcher abandoned the whole chain at
    its deadline.
- **ETIMEDOUT by member, today:**

  | member | count |
  |---|---|
  | graph_first_gate.js | 3,061 |
  | anti-thrash.js | 2,219 |
  | skill-heat-map-advisor.js | 2,172 |
  | gatekeeper-semantic.js | 1,822 |
  | carrier_bash_guard.js | 1,822 |
  | process-sandbox.js | 1,467 |
  | context-watchdog.py | 82 (spread 06-13h UTC) |

## Conclusion so far

- This is host-wide load, not a watchdog defect.
- Raising `timeoutMs` only moves the cliff, which `hook-dispatcher.js:218` already records.
- The levers are fewer concurrent panes, or per-call chains with fewer and cheaper members (advisories off the
  critical path).

## Open questions for the spec

1. Is the starvation driven by pane count, by one expensive member, or by memory pressure? Correlate the abandonment
   seconds with free RAM and with live claude.exe processes.
2. Which PreToolUse members are advisory only and could run async or be sampled?
3. The positive control for any fix: a forced-load drill must still show the watchdog finishing inside its budget.
