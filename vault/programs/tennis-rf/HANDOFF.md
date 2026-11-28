# Tennis RF programme -- final Owner handoff (W9, 2026-10-12)

Sources: `vault/plans/tennis-rf-optimization-MASTER-PLAN-2026-10-11.md` s9; the programme brief's FINAL HANDOFF CONTRACT text was not available to W9 (the capsule only names it), so the fields below follow plan s9 and the W9 packet. UNKNOWN = not measured.

## 1. Answer to the programme question
Tennis Scope A and Scope B cost, reforecast by W8b on the W12 measurements: `vault/plans/d21-tennis-token-budget-2026-10-12.md` (supersedes the 10-11 figures; 10-10 and 10-11 files kept).
- Scope A (50-160 fns): CURRENT-TOPOLOGY LOWER/P50/P80/P95 = 26 / 88 / 314 / 811M; COMPILED-LEARNING 31 / 97 / 326 / 830M. Hard authority ~330M in 25-function tranches. Confidence LOW. **Not fundable inside the programme's remaining 15.7M.**
- Scope B (1,797 fns; 1,522 on the unpriced model path): CURRENT 383 / 1,956 / 4,719 / 8,335M; COMPILED 367 / 1,911 / 4,732 / 8,354M (saving U). No hard authority. Confidence VERY LOW.
- Measured lever: m2c + Tennis context header, 0 model calls: 12/22 sent MATCH = 0.545 (Wilson95 0.347-0.731), versus 0/12 without context. Tokens per verified function remain UNKNOWN as a rate (ceiling 288k per MATCH, D). Model-path functions (classes 2-5) are unpriced.

## 2. Scope-B admission: NOT YET (W8b, 2 of 4 conditions met)
1. Tennis A/A passes: MET (job 1 3/3; job 3 donors 3/3). 2. >=20 verified functions with measured tokens: NOT MET (12 verified; tokens UNKNOWN). 3. >=3-member family curve falls: NOT MET (not run). 4. >=20-insn discriminator: MET on n=1 (fn_8025C600, 22 insns). Consistent with `tennis-frontiers-2026-10-13.md` (7d/72h not reachable). Scope definition (D21) unchanged.

## 3. Spend (`mission_spend.py goal-lineage --goal tennis-rf`, 2026-10-13)
programme 100,000,000; used 84.29M at W8b start (settled 84,088,337 + open); remaining ~15.7M. Superseded W9 figures (cap 55M, 35.07M used) no longer apply. W1-W5b worker sessions 13,086,143 over 321 calls (W6): sunk/CAPEX. W12 worker session 3,453,372 processed / 52 calls (K7).
GEX44 jobs: 3 of 7 approved used (JOBS.md): job 1 W10c A/A 3/3 PASS; job 2 W10c 0/26; job 3 W12 12/22 fns MATCH. Job 4 (D6) unused; 5-7 reserved D8/D9; W13 needs jobs 8+ (not approved). Zero local compiles.
## 4. What was built (all wired + tested unless stated)
W1 send guard CAPSULE_NOT_CURRENT, source lint, custody miss classes (29/29); W2 readiness certificate (SEND_CERT_DRILL 10/10); W10a Tennis capsule profile (11/11); W10b Tennis judge + own F root cap 4 (18/18). NOT baseline: W6 ledger, W7 clustering, cascade record schema (unwired). Detail: `vault/knowledge_base/tennis_rf/UKDL_CANDIDATES_TENNIS_RF.md` section C.

## 5. Findings
- C2b root cause (ROOT-CAUSE-C2B.md): one missing CURRENT_CAPSULE read as 50 environment misses, plus 50/50 uncompilable sources.
- 0 % of programme spend was semantic work; 49.9 % exploration, 27.0 % tax, 22.5 % work; duplication factor 14.06 (W6).
- Tennis is ~70 % novel; 167 of 1,797 functions (9.3 %) deterministic-eligible (W7).
- REA: REJECT (REA-DISPOSITION.md).
- Knowledge: `vault/knowledge_base/tennis_rf/TRF_KNOWLEDGE_PROMOTION.md` (8 classes confirmed; FUNCTION_COST_INTRINSICNESS_FALLACY, FLAT_MARGINAL_COGNITION, REPEATED_RAW_BINARY_PAGE_FAULT NOT promoted, no evidence).

## 6. NOT proven / open
- Real compiled Tennis objects matching: now PROVEN for 12 of 22 sent functions (W12, job 3, ledger-certified) and A/A 3/3 (W10c receipt exists, Status DONE). Not proven: generalisation of 0.545 beyond the sample60 draw (W13 tests it).
- Compiled-learning family discount, sequence curve, Haiku routing holdouts: not run. D8/D9 have no receipt (no reuse-tournament or synthesis rate).
- Price of any function above class 1 (1,522 fns): UNKNOWN. Joint prototype+field delta (reopens 72h): never run.
- W8b done; rerun W8 again after W13 reports.

## 7. Decisions for the Owner
- Blocking for W13: "Owner approved jobs 8-N for W13" line in JOBS.md (2-3 jobs if ~130+-unit batches are accepted, else 9). W13 H estimate P50 2.5M tokens.
- Capital: ~15.7M of the 100M remains. Scope A P50 (88M) exceeds it by far; a decision is needed before any model-path work is chartered. No cap change requested here.
- Recommended next: W13 (class-1 rate vs 0.347-0.731, class-2 probe of 40), then rerun W8b and decide Scope B admission.