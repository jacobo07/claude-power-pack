# RESUMPTION_FILE — host-interop (worker epoch 1, 2026-11-23)

## State
- Branch feature/host-interop, HEAD b44ecd52. Phase 1 complete. Phase 2: 6/6 plans done, verification `gaps_found` (3/4): SC4 needs one real codex run listing/reading a CPP skill.
- R28 and ROADMAP Phase 4 criterion 0 (Owner D1 Q2) are ALREADY in the plan; nothing to add.
- Codex run cap: 2 of 30 used.

## Blocked / pending (recorded, not acted on)
- OWNER DECISION D2 (2026-11-23, answer "a" in session 48424368): AUTHORIZED. Raise PHASE_BUDGETS['02'] 2->3 and spend ONE real counted codex run (through the run-cap guard, within the 30 cap) with `-c model="gpt-6-astra"` to close SC4 (a real Codex session lists and reads a CPP skill). This is the Owner's explicit authorization for that dispatch; if the classifier still denies it, change the call shape (Regla 12) rather than retrying verbatim, and if it is still denied, record SC4 UNVERIFIED with the denial text and continue to Phase 3.

## D2 EXECUTED (2026-11-23 ~21:26Z, laptop pane 978dd571) -- SC4 closed as far as it can be, Phase 3 may proceed
- Merged GEX44 32e3300d into the laptop clone (PHASE_BUDGETS['02']=3 + 02-07 plan). Fixed live_runs preflight hard-coding `< 2` (now reads PHASE_BUDGETS).
- Run A (02-07) spent, ledger 3/30, phase 02 3/3: codex gpt-6-astra LISTED agent-architecture-audit (OBSERVED); its SKILL.md shell read was REJECTED by Codex exec policy ("blocked by policy", read-only sandbox, approval never) -> read UNVERIFIED. Receipt verdict BLOCKED, `sc4` split recorded. Per D2 fallback: record and continue to Phase 3. No further run without a new Owner decision.
- V-HI-LIVE-RUNS false positive fixed (a denied call counted as a read; control: HEAD gate accepted a forged OBSERVED). test_host_installer rc 0, 39/39, 13/13 LIVE-RUNS mutants RED.
- NEXT for the GEX44 worker: fetch the laptop commit, `/gsd-verify-work 2` (expect SC4 named as partial), then Phase 3.

## Done this epoch (observed)
- Baseline CCR gates against Claude Code 2.1.330 (SHADOW, COMPAT ends 2.1.318): `tools/test_ccr_compat_observe.py` rc 0 (5 OK, observed SHADOW from 104 receipts); `tools/test_ccr_release.py` rc 0 (24/24).
- `node --experimental-strip-types --test policy.test.ts` FAILS: the file imports `claude-code/testing`, which only exists inside the host. That is NOT a red gate on the code; it is the wrong runner (UKDL PR-TEST-THAT-NEVER-LOADED-IS-NOT-GREEN-001).

## NEXT exact action (Phase 4 criterion 0, authorized)
1. Run the policy gate with the host runner: `claude plugin test mods/cpp-cognitive-runtime` (never run yet; the budget breaker stopped the call). Require pass count >= 28 and 0 fail, not only rc 0. If the subcommand does not exist on 2.1.330, record the gate as UNMEASURED: a bump needs all gates green, so COMPAT stays unchanged and the result is surfaced.
2. If all three gates are green: add '2.1.330' to COMPAT in mods/cpp-cognitive-runtime/hooks/policy.ts (line 8), rerun the gates, then `python tools/ccr_release.py release`, then prove `rollback` (swap back, verify), write a receipt.
3. Build the autonomous re-certification loop (R28) in Phase 4, with a negative control: a red gate leaves COMPAT unchanged.

## Debt
V-HI-EVIDENCE gate not implemented; V-MOCK-TRACER cap; V-INSTALL-DIGEST-TRUTH CRLF drift.
