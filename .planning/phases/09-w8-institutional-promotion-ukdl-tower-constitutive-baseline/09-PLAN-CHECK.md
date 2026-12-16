# Phase 9 plan check (independent, read-only gsd-plan-checker, epoch 17)

**Verdict: BLOCKED** -- 2 blockers (cheap), 8 warnings, 4 info. Checked against code; no suite was run by the checker.
Revisions APPLIED in epoch 18 (status: APPLIED; info items 1,2,4 left as-is, B2 authority reworded, 09-03 T3 split by commit sub-steps).

Holds up: every summary-line shape and count the 09-01 parsers expect; referenced tower/recall/replay/procident code
exists; all 16 gate ids in the 09-02 finding map exist; git facts (20ff285e4 ancestor of HEAD; 7d1603178, 014283a9e,
a68836237 commits but not ancestors); wave structure and file ownership; no task opens the live store, edits
settings.json, pushes or merges; honesty rules have drills that can go red.

## Blockers
1. **09-03-PLAN.md:28,30,199-200,233-234 -- B1 has 15 entries, not 14.** B1.json holds 15 (all reviewed);
   test_tower_select.py:109 demands `len(real) >= 15`. Fix: state 15, compute the count from B1 at run time; B2 must
   equal B1's entries unchanged plus the four new ids; correct the "fill the ceiling" statement (09-03:30).
2. **09-01-PLAN.md:211-215 vs 288-293 -- live-provider rows contradict the AST gate.** Task 2 imports
   `adapters.messages_async` (which imports the job store) while Task 3's V-DG-NO-LIVE-STORE-OPEN forbids importing
   `modules.durable_job.store`. `has_cred` is inline in `capabilities()`; only the free-text `detail` is exposed.
   Fix (one route): probe `capabilities()` detail in a SUBPROCESS; or allow exactly the two adapter modules in the AST
   gate and prove with a mutant that nothing else is allowed.

## Warnings
1. **B2 Owner-authority string (09-03:103-108) is defensible but thin.** Authorization list (campaign plan 167-170)
   does not name baseline promotion; precedent (web_surface B11) is a per-promotion Owner go. Decide BEFORE launch:
   reword to "plan approval; entries not individually reviewed; effect on main only via the Owner's merge", and add an
   OWNER_QUEUE item to ratify or `family_baseline revert` before the merge.
2. **09-03 T1 fresh agent not clean.** Forbidden list covers only `.planning/` and `vault/plans/`; also forbid
   RESUMPTION_FILE.md, vault/programs/uaef/, vault/progress.md, the ADV suite. Add a gate scanning the recorded
   commands for default-store use (T-09-20 has none). If the Agent tool is unavailable: UNVERIFIED, not CORRECT.
3. **09-02 T2/T-09-17 size gates do not measure the project CLAUDE.md** (they read SKILL.md, core.md, global
   CLAUDE.md). Drop the "no worse before and after" claim or measure the project CLAUDE.md directly.
4. **09-03 T2 regression list misses tower suites that read the real newest generation:** test_tower_select.py,
   test_tower_checks.py, test_baseline_generations.py, test_family_baselines.py, test_tower_donegate.py. No existing
   tower suite may go red after B2.
5. **Reconciliation row cannot be green mid-task** (the executor's uncommitted edits to campaign-owned paths): say
   "commit task work before running the donegate" in 09-01 T3 and 09-02 T2, or exempt files_modified.
6. **09-03 T3 Part A assert conversion is backwards.** Detection asserts (e.g. adv:363,365,370) must stay
   AssertionError (`drill()` passes only on it); only SETUP asserts (adv:270, 293, 327-331 and similar) convert to
   RuntimeError. State the rule as "setup only" with the line sets.
7. **Scope too big:** split 09-03 T3 into (a) ADV hardening + soak, (b) handoff, (c) final run; consider splitting
   09-02 T2 into entries and CLAUDE.md pointer.
8. **ukdl-universal.md has ~18 consumers** (s9_kv_check, ceps, router_freshness_gate, test_osa, test_ceps_admission,
   ...): add the suites that read it to 09-02's regression list.

## Info
1. ROADMAP Requirements line holds a path, not an id (cosmetic; plans use UAEF-W8).
2. The `exit` parser for `tower_chain` is a narrow documented exception to "no count = FAIL"; no drill covers it.
3. If `ANTHROPIC_API_KEY` or the `ant` CLI exists, live rows become mandatory UNVERIFIED and the final gate exits 1
   (INCOMPLETE): honest and by design; the executor should expect it.
4. The recall gate must make each entry the top hit among ~300 other `###` chunks (one hit per file); may need word
   tuning. Clarify whether extra `STATUS: OPEN` entries beyond the fixed three are allowed.

