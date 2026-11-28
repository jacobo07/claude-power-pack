# WU-APR7 receipt
Status: DONE

Commits: wt_apr e106df88; live (feature/knowledge-acquisition) 88f52d35 (cherry-pick, one conflict in `_tick_locked`, resolved by keeping D1c `chain_pre` plus the APR-7 `infra` args).

| # | Item | Result | Gate |
|---|------|--------|------|
| 1 | dup-arm checks the unit's ORIGINAL packet | FIXED | V-APR7-DUP-ARM-BASE-PACKET |
| 2 | `_wr` goes through `gsd_mission._write` (tmp+fsync+replace) | FIXED | V-APR7-ATOMIC-WR |
| 3 | `try_seal` / `finalize` take the per-goal `Exclusive` (`_goal_lock`); tick calls `finalize(held=True)` | FIXED | V-APR7-ONE-LOCK-TWO-PROCS (2 real processes, gate ran once, one seal) |
| 4 | seal only for status in {None, UNREADABLE, STUB} (`SEALABLE`); PARTIAL/IN_PROGRESS return before the gates | FIXED | V-APR7-PARTIAL-NO-SEAL (tick and try_seal force) |
| 5 | fingerprint appended only when the receipt sha changed | FIXED | V-APR7-FP-PER-ATTEMPT |
| 6 | gate that cannot start: no cache/refusal/seal/residual, `gate_infra` row (SILENT), alert once, unit not done | FIXED | V-APR7-INFRA-NO-VERDICT / -ALERTS / -RECOVERS |
| 7 | receipt status containing HUMAN is class `HUMAN_GATE`, `human_gate`, never re-armed; resolved gate and residual_exhausted are re-judged each tick | FIXED | V-APR7-HUMAN-GATE-*, V-APR7-HUMAN-RESOLVED-ADVANCES-*, V-APR7-EXHAUSTED-REJUDGED |
| 8 | try_seal via `discover_chains` (DEFAULT_CHAIN added to discovery when no programs_dir); `wait_finalizer` in SILENT; stale refusal rewritten; decide uses `_done_ids` / `_by_packet` / `_unit_ms` | FIXED (F7, LOW-1, LOW-3, F4) | V-APR7-ONE-OWNER-RULE, -STALE-REFUSAL-REWRITTEN, -WAIT-FINALIZER-SILENT |
| - | F5 (event budget vs gate runtime), F6 (silence dedup), F8, F9 | SKIPPED (budget) | - |
| 9b | A8: `gsd_mission._receipt_path` locates the receipt through the chain unit (residual suffix stripped, stem fallback) and judges with receipt_judge | FIXED | V-APR7-A8-* |
| 9b | C2/C3 have no seal.json / refusal.json | EXPECTED, not a defect: their receipts say `Status: DONE` and the gates passed (gate.json passed=true). A seal is only issued for an unclosed receipt; a refusal only for a failed DONE claim. C1 (no Status) was sealed. | - |

Suites, wt_apr: receipt_judge, halt_continues, mission_steward, gsdx_chain, gsd_epoch, gsd_sweep_pass rc=0; apr_seal 18/18; apr_event 25/25; apr7 20/20; gsd_mission 227/227.
Suites, live after cherry-pick: same rc=0; apr_seal 21/21; apr_event 26/26; apr7 20/20; gsd_mission 230/230.
Existing tests changed: test_apr_event / test_apr_seal pass `programs_dir=TMP` to try_seal (one owner rule); the silence test's history row is `human_gate` because BLOCKED_HUMAN is now that class.

Live install hashes (sha256 prefix): tools/gsdx_chain.py 8DB5CBD27E53, tools/gsd_mission.py F38E2DF2E983.
Live dry-run of all 9 chains before/after: the only differences are cdc (wait_writer -> running) and tennis-rf (wait_steward -> arm). The pre-APR-7 code (1ad11190) gives the same two rows now, so the state moved and no action changed because of the fix.

RED evidence: the first run of test_apr7.py before any fix failed V-APR7-DUP-ARM-BASE-PACKET and V-APR7-ATOMIC-WR, and try_seal rejected `programs_dir`. The other gates were not run on the old code individually.

