done_gate: python tools/test_session_budget_guard_cli.py && python tools/test_session_budget_guard.py

# CE-T1g -- session_budget_guard: standalone entrypoint (V1) + one call unit for declare and guard (V3)

Owner instruction (2026-10-07): "authorize but fix the variance between the budget and what it processed". Plan:
`vault/plans/ce-t1-budget-variance-fix-2026-10-07.md` (fixes 1-3). Fresh worker, no parent transcript. Do NOT spawn
agents. Do NOT re-read files you do not edit. Owner files: `hooks/session_budget_guard.js` (exports
`run, decide, advance, fresh, judge`), `tools/mission_spend.py` (`declare`, `feasibility`, `session-declare`).
Do not create a second guard or meter.

## Evidence (measured, do not re-derive)
- V1 the guard is a no-op as a direct command hook: the file exports `run()` and has no `require.main === module`
  block, so `claude -p --settings` running `node hooks/session_budget_guard.js` reads nothing and prints nothing.
  GEX44 T1e cf3c522a ran to 4,563,089 tokens on a 1.4M cap.
- V3 two call units: `feasibility()` projects `--calls-estimate` as REMAINING calls from now (refusal text 2026-10-07:
  "spent 759,059 + 22 calls x 128,750"), while the guard's divergence breaker (line ~115) compares TOTAL transcript
  calls (`since` null) against `call_ratio x calls_estimate`. A mid-session declare is denied on its first call.

## Do (signatures backward compatible; existing tests stay green)
1. V1: append a `require.main === module` entrypoint: read all stdin, strip a UTF-8 BOM, JSON.parse, `await
   run(event)`, print the verdict JSON if one is returned, always exit 0, fail open on any parse/IO error. The
   dispatcher `require()` path is unchanged.
2. V3: one unit. Either `declare()` records `calls_at_declare` (counted with the same fold the guard uses) and the
   guard compares `calls - calls_at_declare`, or `declare()` defaults `since` to now and the guard counts from it.
   Pick the one that keeps `tools/test_session_budget_guard.py` parity. Both poles: a mid-session declare of N
   admits call N, and denies past `ratio x N`.
3. New `tools/test_session_budget_guard_cli.py` (V-GUARD-CLI-*): spawn `node hooks/session_budget_guard.js` with a
   real PreToolUse payload over a temp state dir and an over-budget declare -> DENY JSON on stdout; no budget file
   -> empty stdout, exit 0; BOM-prefixed payload -> same verdict; mutant copy with the entrypoint removed -> red.

## Receipt
`vault/programs/cognitive-economy/gen2/evidence/tranche/CE-T1g-receipt.md`: change table (V1, V3 -> function), the
chosen V3 option and why, both suites' pass lines (old + new counts), each mutant killed. `COMMITS: <hash ...>`.
Pathspec commits only (the tree has other panes' dirty paths). Never push. Write the receipt FIRST (a stub with
the COMMITS line you will amend in place), then implement, so a cap hit cannot erase it.
