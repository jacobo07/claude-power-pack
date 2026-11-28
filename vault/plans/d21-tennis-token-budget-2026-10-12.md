# D21 Tennis token budget -- W8b reforecast on W12 measurements (written 2026-10-13, file dated 10-12 per packet)

Supersedes nothing: the 10-10 hypothesis and 10-11 W8 files stay. Unit = M processed tokens. Tags: M measured (source), D derived by arithmetic, H hypothesis, U unproven saving. Arithmetic: `vault/programs/tennis-rf/evidence/w8b/calc.py` (same formula as W8; reproduces W8's 103/122 and 1,949/1,739 on W8 inputs).
`C3-FEED-W8.md` (CP50 D21F): does not exist; not waited for. D8/D9 have no receipt (W8B-READY): no tournament or synthesis rate; Scope-B compounding stays H/U.

## 1. What changed in the inputs (W8 -> W8b)
| Input | W8 (10-11) | W8b | Tag / source |
|---|---|---|---|
| Tennis oracle | none; rate UNKNOWN | A/A 3/3 (job 1), donor controls 3/3 (job 3) | M JOBS.md |
| Compile-verified rate, no context | UNKNOWN | 0/12 fns, 0/26 units (job 2) | M WU-W10c-receipt.md |
| Compile-verified rate, m2c + Tennis context header, 0 model calls | UNKNOWN | **12/22 sent = 0.545, Wilson95 0.347-0.731**; 12/24 drawn = 0.50; 9 PARTIAL, 1 FAIL (BLOCKED_CONTEXT), 2 lint-excluded | M MEASURE.md, job 3 ledger |
| Deterministic-zone size | 167 donor-eligible (9.3 %) | class 0+1 = 275 (15.3 %); 12 already MATCH, 263 class-1 | M D3 |
| Model-path pool | 1,630 (90.7 %) | 1,522 (84.7 %) classes 2-5, **unpriced** (distance 1,307/92/92/31); single prototype deltas unlock 0 | M D3, D5, D6 |
| Tokens per verified function | UNKNOWN | **UNKNOWN as a rate.** Ceiling: 3,453,372 processed / 12 MATCH = 288k (D), 157k per sent fn; includes building the scripts (CAPEX) and 52 calls; layer used 0 model calls on functions | M WU-W12-receipt.md, D |
| Programme spend | 35.1M of 55M | 84.29M of 100M used (20+ leases), 15.7M left | M goal-lineage 2026-10-13 |
| GEX44 jobs | 1 of 4 | 3 sent (jobs 1-3), job 4 unused (D6), 5-7 reserved D8/D9 | M JOBS.md |
| Knowledge shocks | assumed repeatable (implicit) | one shock (175 -> 276), then 0 (276 -> 276) | M D2, D6 |
| Family clustering as compounding driver | used for m | structural_family/idiom_family INCONCLUSIVE, D4 rank non-causal: **retired**; m widened | M D1d, D4 (W8B-READY) |

## 2. Parameters
Per-model-function cost c/s (M tokens per verified model fn) = W8 values, **unchanged and still H**: 0.181 / 0.933 / 2.237 / 3.90 for LOWER/P50/P80/P95 (40.8k/call M x calls H / s H). W12 did not price a model call, so it cannot update them.
Changed lines:
- Deterministic path (class 0-1): verification rate s_det = 0.731 / 0.545 / 0.45 / 0.347 (M Wilson95 ends and point; P80 interpolated H). A deterministic fn that does not MATCH (1 - s_det) is re-priced as a model fn (H). Cost 0.02M per deterministic fn (H, kept; W13 H estimate ~0.0085M).
- Fixed lines: W8's 16/36/57/82 minus the Tennis-oracle onboarding line (3/8/15/25), now done (M) = 13/28/42/57 (relink, WMOS, validation still unmeasured, H).
- CAPEX to go (not sunk): 4/7/10/15M (H: W13 ~2.5M P50, D8/D9/D11, W8b/W9). Sunk spend 84.3M is excluded from forecasts (M).
- Family marginal factor m (U) on the non-first family members of the model pool (542 x 1,522/1,797 = 459): 0.8/0.9/1.0/1.0 (W8: 0.4/0.6/0.8/1.0; widened because the clustering evidence is retired and no curve exists).
- Overhead +25 % on subtotal (H, W6 tax 27 %).

## 3. Scope A -- motion closure + relink + WMOS
N = 50 / 50 / 100 / 160 (M W7 closure 50, upper 160). Deterministic share of these functions is **not measured** (closure membership in class 0-1 unknown); corpus share 15.3 % applied (H): 8 / 8 / 15 / 24 deterministic.
| M tokens | LOWER | P50 | P80 | P95 |
|---|---:|---:|---:|---:|
| Semantic lower bound (50 fns x 1 call x 40.8k) | 2.0 (D) | | | |
| CURRENT-TOPOLOGY | 26 | 88 | 314 | 811 |
| COMPILED-LEARNING (+ CAPEX to go; Scope A is 96 % singleton families so m=1) | 31 | 97 | 326 | 830 |
| W8 (10-11) CURRENT / COMPILED | 31 / 44 | 103 / 122 | 351 / 376 | 883 / 918 |
Movement (D): current falls 5 / 15 / 37 / 72M, entirely from (a) oracle onboarding line removed (M) and (b) 8-24 functions diverted to the 0-model-call layer at 0.545 (M rate, H membership). No model-path price changed.
- Recommended hard authority: **~330M total in tranches of 25 functions**, re-forecast after each, stop if per-function cost > 2x P50 twice. Confidence LOW. **Affordability: the programme has 15.7M left (M); Scope A P50 (88M) is not fundable inside the current programme cap.** Dominant drivers: calls per fn (H), tokens per call (H), s (H), N, relink/WMOS lines (H).
- Old hypothesis (10-10): 47 / 215 / 755.

## 4. Scope B -- full Tennis matching (1,797 fns)
Pools: 263 class-1 deterministic-eligible (12 class-0 already MATCH), 1,522 model path (unpriced). Model-needed after deterministic misses (D): 1,592.7 / 1,641.7 / 1,666.7 / 1,693.7.
| M tokens | LOWER | P50 | P80 | P95 |
|---|---:|---:|---:|---:|
| Semantic lower bound (1,522 x 40.8k) | 62.1 (D) | | | |
| CURRENT-TOPOLOGY | 383 | 1,956 | 4,719 | 8,335 |
| COMPILED-LEARNING (CAPEX to go + family discount, U) | 367 | 1,911 | 4,732 | 8,354 |
| W8 (10-11) CURRENT / COMPILED | 394 / 339 | 1,949 / 1,739 | 4,633 / 4,383 | 8,053 / 8,088 |
Compiled saves 4 % at LOWER, 2 % at P50 and is negative at P80/P95 (CAPEX added, m=1): the saving is unproven (U) and smaller than W8's because the clustering evidence behind m was retired. Recommended hard authority: **none; do not authorise.** Confidence VERY LOW. Drivers: the 1,522-function model path has no measured price (D3: classes 2-5 unpriced), c/s spread 4.8x, no family curve.
- What W12 does and does not buy (D): the 0-model-call layer can plausibly finish ~100-198 of 1,797 functions (5.6-11 %, 12 + 88..186 from W13's prediction on 254) for coordination cost only (W13 H P50 2.5M). That is a slice, not the scope; it moves Scope B P50 by under 0.5 % because 85 % of the corpus has no script-reachable path (M D3).
- Old hypothesis (10-10): 434 / 1,927 / 4,640.

## 5. CAPEX vs OPEX
CAPEX sunk 84.3M programme total (M), of which W1-W5b 13.09M (M W6); reusable: transform, certificate, lint, claim ledger, context header, W12 draw/compose/records scripts, D3 distance census, D7 incremental recompile. Beneficiaries (H) unchanged: Resort CP50, other DOLs. Tennis charged 100 % (conservative).

## 6. Scope-B admission (HANDOFF section 2, four conditions)
**NOT YET.** Scope definition (D21) unchanged.
1. Tennis A/A passes: **MET.** Job 1 3/3 MATCH (objdiff 100, oracle2 MATCH); job 3 donor controls 3/3 (M JOBS.md, MEASURE.md).
2. >= 20 verified functions carrying measured tokens: **NOT MET.** 12 verified (12/22 sent) < 20, and tokens per function are UNKNOWN (one shared session, 3,453,372 processed; ceiling 288k per MATCH, D). W13's expected +88..186 would satisfy the count, not the token measurement.
3. A >= 3-member family curve falls: **NOT MET.** Not run; D1d INCONCLUSIVE on structural/idiom families, D8 (reuse tournament) has no receipt.
4. A >= 20-insn discriminator confirms the compiler: **MET on n=1.** fn_8025C600, 22 insns, MATCH at O4p (M evidence/w12/measure/records.jsonl); the other 11 MATCH are 3-17 insns. Thin: one function.
Result: 2 of 4. Consistent with `tennis-frontiers-2026-10-13.md` (7d and 72h NOT reachable). An ADMIT would contradict it. Reopen when W13 reports (class-1 rate vs 0.347-0.731; class-2 probe) and a token-per-MATCH is measured per-job rather than per-session.

## 7. Measured vs inferred vs unproven
- MEASURED: 12/22 context-layer rate with CI; 0/12 without context; A/A 3/3; class distances 12/263/1,307/92/92/31; one knowledge shock then 0; 84.3M spent.
- INFERRED: deterministic share of Scope A; s for deterministic misses; all model-path c/s inputs; fixed lines; CAPEX to go.
- UNPROVEN: any family discount; any price above class 1; batch ceiling; whether class-1 rate generalises from the sample60 draw to the 254 unsent.
- Falsifiers to carry: W13 class-1 outside 0.347-0.731 voids s_det; class-2 probe >= 0.35 reprices 1,307 functions; joint-delta experiment >= 100 newly lint-clean reopens 72h.
