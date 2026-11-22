# RESUMPTION_FILE — host-interop (worker epoch 1, 2026-11-23)

## State
- Branch feature/host-interop, HEAD b44ecd52. Phase 1 complete. Phase 2: 6/6 plans done, verification `gaps_found` (3/4): SC4 needs one real codex run listing/reading a CPP skill.
- R28 and ROADMAP Phase 4 criterion 0 (Owner D1 Q2) are ALREADY in the plan; nothing to add.
- Codex run cap: 2 of 30 used.

## Blocked / pending (recorded, not acted on)
- OWNER DECISION NEEDED (SC4): raise PHASE_BUDGETS['02'] 2->3, one real run with `-c model="gpt-6-astra"`. The auto-mode classifier denied the dispatch earlier; do not retry verbatim. Phase 3 stays blocked until this closes or the Owner waives SC4.

## Done this epoch (observed)
- Baseline CCR gates against Claude Code 2.1.330 (SHADOW, COMPAT ends 2.1.318): `tools/test_ccr_compat_observe.py` rc 0 (5 OK, observed SHADOW from 104 receipts); `tools/test_ccr_release.py` rc 0 (24/24).
- `node --experimental-strip-types --test policy.test.ts` FAILS: the file imports `claude-code/testing`, which only exists inside the host. That is NOT a red gate on the code; it is the wrong runner (UKDL PR-TEST-THAT-NEVER-LOADED-IS-NOT-GREEN-001).

## NEXT exact action (Phase 4 criterion 0, authorized)
1. Run the policy gate with the host runner: `claude plugin test mods/cpp-cognitive-runtime` (never run yet; the budget breaker stopped the call). Require pass count >= 28 and 0 fail, not only rc 0. If the subcommand does not exist on 2.1.330, record the gate as UNMEASURED: a bump needs all gates green, so COMPAT stays unchanged and the result is surfaced.
2. If all three gates are green: add '2.1.330' to COMPAT in mods/cpp-cognitive-runtime/hooks/policy.ts (line 8), rerun the gates, then `python tools/ccr_release.py release`, then prove `rollback` (swap back, verify), write a receipt.
3. Build the autonomous re-certification loop (R28) in Phase 4, with a negative control: a red gate leaves COMPAT unchanged.

## Debt
V-HI-EVIDENCE gate not implemented; V-MOCK-TRACER cap; V-INSTALL-DIGEST-TRUTH CRLF drift.
