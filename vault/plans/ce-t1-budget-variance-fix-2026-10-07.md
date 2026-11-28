---
id: PLAN-CE-T1-BUDGET-VARIANCE
date: 2026-10-07
status: OWNER-AUTHORIZED ("authorize but fix the variance between the budget and what it processed"), not started
parents: [vault/programs/cognitive-economy/gen2/COMPLETION-PLAN.md]
covers: [ce-t1-budget-variance, session-budget-guard-standalone, declare-vs-guard-call-unit]
---

# CE-T1: fix budget-vs-processed variance, then finish T1e + T1f on GEX44

Fresh coordinator. At most 8 calls. Every fix that needs model work goes to a worker packet, never to this pane.

## Measured variance (T1 true total 24,330,497 vs 8M plan; see gen2/evidence/tranche/CE-T1-ledger.md run4/run5)
V1 worker unguarded on GEX44: `hooks/session_budget_guard.js` exports `run()` with NO stdin entrypoint, so as a
   `claude -p --settings` command hook it is a silent no-op. T1e cf3c522a ran to 4,563,089 on a 1.4M cap.
V2 coordinators unmetered: 6.49M (bc576038) + 9.05M+ (8a8e2b25) = most of the overrun; ~205k per coordinator call.
V3 declare/guard unit mismatch (found 2026-10-07 by the guard denying 8a8e2b25): `mission_spend.py session-declare`
   projects `--calls-estimate` as REMAINING calls from now, but the guard's divergence breaker compares TOTAL calls in
   the transcript (since=null) against 1.5 x estimate. A mid-session declare is therefore denied on its first call.
V4 cap sized from guesses: T1e has never finished (1,248,963 killed, 4,563,089 stopped); its partial work is
   uncommitted in GEX44 `~/missions/ce-t1-root` (tools/rollover.py, gen2/ledger.json, tools/test_ce_t1_paneloss.py).

## Fixes (one worker packet, cap 1.2M, laptop or GEX44)
1. V1: append a `require.main === module` stdin entrypoint to session_budget_guard.js (read JSON, strip BOM,
   `await run(event)`, print the verdict JSON if any, exit 0). Dispatcher `require()` path unchanged.
2. V3: one unit. Either the declare records `calls_at_declare` and the guard compares `calls - calls_at_declare`,
   or the declare's `since` is set to now and the guard counts from it. Pick the one that keeps
   tools/test_session_budget_guard.py parity; add both poles (mid-session declare admits N, denies N+1+ratio).
3. Test `tools/test_session_budget_guard_cli.py`: spawn `node hooks/session_budget_guard.js` with a real payload over
   a temp state dir -> DENY JSON; no budget file -> empty stdout; mutant copy without the entrypoint -> red.
4. Pathspec commit; push the commit to GEX44 bare `mission/ce-t1-run4` and fast-forward `~/missions/ce-t1`.

## Then (zero-model first)
5. On GEX44 ce-t1-root: run `python3 tools/test_ce_t1_paneloss.py`, `tools/test_cep_gen2_obligations.py`,
   `tools/test_cognitive_economy_program.py --generation 2 --final`. If green and C2/C3/C4 absent from failures:
   coordinator commit + receipt (T1a precedent, de813045), C4 closed at zero model spend.
   Else: T1e-resume packet ("partial work present; finish, commit, receipt"), cap from measurement, not 1.4M.
6. T1f on GEX44 with the guard in `--settings` (direct command now works). Before launch, prove the guard on the
   real worker: its `session-budget-<sid>.state.json` must advance with every call (checked after ~60 s).
7. Driver cap = worker spend only: prior 10,204,126 + new step caps. Coordinator declared at session start
   (calls-estimate = total calls planned, V3 aside).
