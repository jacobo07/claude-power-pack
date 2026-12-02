# UDIE results (aggregates only)

Every number below names its source file, by a path relative to the source repo's `docs/udie/` (for example
`si/BASELINE_COMPARISON.json`). A value that was not measured is written UNKNOWN (or "null in source"), never 0.
Money in the simulation sections is synthetic benchmark currency, not the economics of any real business.
Tenants are anonymised as in `README.md`.

## 1. Gate tallies

| Gate set | PASS | FAIL | BLOCKED | UNKNOWN | NOT_RUN | Source |
|---|---|---|---|---|---|---|
| Original 21 (sealed close of the core phases) | 13 | 6 | 2 | 0 | 0 | `FINAL_GATE_RUN.json` |
| Original 21 after the SI build, before the fix pass | 9 | UNKNOWN in the files read | UNKNOWN in the files read | UNKNOWN in the files read | UNKNOWN in the files read | `si/HANDOFF.md` (cites `si/GATE_RUN_P23.json`, not read) |
| Original 21 after the fix pass | 13 | 6 | 2 | 0 | 0 | `si/GATE_RUN_P24.json` |
| BVSE-01..22 (after the fix pass) | 20 | 1 | 0 | 1 | 0 | `si/GATE_RUN_P24.json` |
| SI-01..30 (after the fix pass) | 30 | 0 | 0 | 0 | 0 | `si/GATE_RUN_P24.json` |

Only the original 21 gates set the exit code. The breakdown below is from `si/GATE_RUN_P24.json`.

**Original 21.**
- PASS (13): 1, 4, 5, 7, 8, 10, 11, 13, 14, 15, 18, 20, 21.
- FAIL (6): gate 2, business understanding. The profiles leave margin, capacity and budget UNKNOWN; for Tenant A,
  name, vertical and offer are also UNKNOWN.
- FAIL: gate 3, source reality. 0 of 57 registry sources are ACTIVE.
- FAIL: gate 6, economic reasoning. The economic layer is PARTIAL and serviceability is UNKNOWN.
- FAIL: gate 9, knowledge reuse. No investigation retrieves an earlier investigation's learning.
- FAIL: gate 16, observability. There are no STALE or CONFLICTING states and no capacity veto.
- FAIL: gate 17, production reality.
- BLOCKED (2): gate 12, commercial feedback (awaiting a longitudinal read). Gate 19, baseline ratchet: the patch was
  applied on the owner's machine, which cannot be observed from the execution host.

**BVSE.**
- UNKNOWN: BVSE-17, historical evaluation. No legitimate dataset exists.
- FAIL: BVSE-22, completion integrity. It fails *because* BVSE-17 is not PASS, so completion is not claimed.

The regression from 13 to 9 PASS came from tenant names in engine code: gates 1, 13, 15 and then 21 failed. The
fix moved the names into state, and the result was back to 13 (`si/HANDOFF.md`).

Overall status as stated by the source: **PARTIALLY PROVEN** (`si/HANDOFF.md`).

## 2. Core benchmark (`BENCHMARK.md`)

- Benchmark file: 36 passed, 4 xfailed. Whole suite at that point: 102 passed, 4 xfailed.
- Of the 14 adversarial cases, 11 HELD and case 8 was split (its UNKNOWN part held, GAP-3 open). Case 14 HELD only
  after a fix. Two were open gaps: GAP-1 (contradictory sources, where 2 of 820 real keys conflict) and GAP-2
  (staleness). GAP-3 is the capacity veto.
- Defects fixed: (a) items with unknown demand scored 0.33/1.0; after the fix only the unmeasured items changed.
  (b) An economic gain was claimable while CONFOUNDED.
- Every listed guard was reverted as a mutant and killed by at least one test. Paid calls in the benchmark: 0.
- Limit: the held-out partition was written by the same author.

## 3. X vs X-prime (`si/BASELINE_COMPARISON.json`, `si/INC003_*.json`)

| Dim | What | Result | Verdict |
|---|---|---|---|
| D1 | duplicate collapse, 239 items, truth 200 independent, 39 injected copies | X-prime error 0, X error 0, exact-text baseline 29, no dedupe 39 | TIED |
| D2 | need detection, 84 blind-labelled held-out items | recall 0.763 for X-prime and for the keyword baseline; precision 0.659 vs 0.644; always-positive precision 0.452 | TIED |
| D2b | precision on the same data | +0.015 over the keyword baseline | IMPROVED |
| D3 | undated items given a fabricated date (235 undated inputs) | X-prime 0, baseline 235 | IMPROVED |

- On D2 and D3, X lacked the capability. This is recorded as null, not as 0.
- Model tokens used: 0. Wall-clock: 0.04 s per 100 items for extraction and 0.056 s per 100 items for
  corroboration. These timings are informational only.
- Incremental value of the one adopted acquisition tool: NOT_PROVEN, from 35 stored items.

**INC-003 (duplicate collapse).**
- Pre-registered split: 91 TUNE and 109 HELD base texts, by a hash rule. Both id lists were hashed and committed
  before evaluation.
- TUNE errors by threshold: 0.5 → 1, 0.6 → 5, 0.7 → 14, 0.8 → 37. The selected threshold was **0.5**, down from 0.8.
- HELD (545 items, truth 109): X-prime error **1**, X error **2** → IMPROVED. Over-merges: 0. The old 0.8 threshold
  would have had error 40.
- Limit: synthetic copy styles and one corpus. 0.5 is the lowest point on the grid.

## 4. BVSE simulation decision (`bvse/SIMULATION_DECISION.md`)

- Design: 100 synthetic worlds per regime per seed, 20 seeds, 2 regimes (WELL, MISSPEC), a 12-month horizon. About
  38% of worlds were profitable.
- Mean utility per world: base rate 0. Rule 28,069. Deterministic point 30,497. Best simple baseline (band with
  market cap) 31,791. Monte Carlo 34,525, Monte Carlo with cap 34,472, agent-based model 34,434.
- A/A noise floor: -5 [-92, +74].
- Verdicts:
  - Monte Carlo (plain) ADOPT: +2,733 [+2,301, +3,258] vs the best simple baseline.
  - Monte Carlo with cap ADOPT: +2,681 [+2,279, +3,152].
  - Agent-based model **NOT_YET**: -38 [-312, +169] vs its Monte Carlo twin, and its inputs are ungrounded.
- Qualification: 103% (plain) and 91% (cap) of the Monte Carlo gain comes from the RESEARCH option. Uncertainty
  propagation alone beat point estimates for the cap variant only.
- Float model vs exact decimal engine: worst difference 2.33e-10 over 40 plans. Paid or network calls: 0.

## 5. LLM-agent simulation (`bvse/LLM_AGENT_DECISION.md`, `bvse/LLM_AGENT_RESULTS.json`, summary keys only)

- 600 calls (12 seeds × 2 regimes × 25 worlds), one small model through an authorised CLI, 0 parse failures.
- Tokens: 1,972,599 against a 40,000,000 cap (836,617 in, 1,135,982 out; `si/COST_REPORT.json`).
- Paired gain: vs the best simple baseline +2,709 [1,453, 4,324]. Vs the deterministic twin +3,121
  [1,797, 4,722]. **Vs Monte Carlo with cap -177 [-358, -37].**
- Brier gain vs the best simple baseline: +0.028. MISSPEC gain: +2,601. Abstention: 31.5%.
- Verdict: **NOT_ADOPTED**, with layer SIMULATED / BENCHMARK.
- Limits: one agent per world and one model. The CLI has no seed, so results are replayable only from the cache. The
  ground truth is synthetic.

## 6. Cross-vertical results

- `bvse/CROSS_VERTICAL.json`:
  - Tenant A and Tenant B ran on the same engine code path, are materially different, and have no keyword or
    raw-answer overlap. Evidence leakage: false. Outputs identical: false. 13 shared assumption ids.
  - Both tenants are **VALIDATE_FIRST**, and decision sensitivity is INSENSITIVE_ON_THIS_PAIR. The agreement comes
    from a shared evidence gap (economics UNKNOWN), not from similarity.
  - Unknown profile fields: Tenant B 3, Tenant A 6.
- `si/CROSS_CONTEXT.json`: three contexts, `universal_claim: false`, transfer failures 0.

| Context | Items | Independent origins | Findings | Undated |
|---|---|---|---|---|
| Tenant B | 16 | 11 | 2 | 0 |
| Tenant A | 19 | 15 | 6 | 0 |
| PP B2B | 1,035 | 977 | 261 | 235 |

- Top-term Jaccard between contexts: 0.034 to 0.071.
- B2B guard: of 800 public procurement notices, 342 were awards and 342 were marked purchases. Of 235 hiring posts,
  0 were marked purchases.

## 7. Costs (`si/COST_REPORT.json`, `si/HANDOFF.md`)

| Item | Value | Unit |
|---|---|---|
| Paid search-volume provider (dataforseo.com), Tenant B, 1 task | 90,000 reserved = 90,000 settled | micro-USD (0.09 USD) |
| LLM-agent benchmark | 600 calls, 0 failed, 1,972,599 tokens | tokens |
| SI code model calls | 0 | calls |
| Research trace, Tenant A | 8 of 8 budgeted calls, 214 independent origins, stop BUDGET_EXHAUSTED | calls |
| Signal runs | Tenant B: 6 (3 OK, 3 EMPTY). Tenant A: 5 (3 OK, 2 EMPTY). Non-zero exits: 0 | runs |
| Monitor | 3 watches × 2 cycles; 1 DELIVERED, 2 NO_CHANGE after a baseline | cycles |
| Visible failures | 5 | count |
| SI mission token authority | 334,252,717; about 14.1M used at epoch 4 start | tokens (processed measure) |
| BVSE mission token authority | 440M (the LLM benchmark counted against it) | tokens |
| Human intervention time, building-agent tokens, unattended cost, production stage latency | UNKNOWN (null in source) | — |

## 8. Incidents (`si/INCIDENTS.json`)

| Id | Result | Status |
|---|---|---|
| INC-001 payload shape read as zero items | re-ingested offline; one tenant went from 0 to 16 items | FIXED |
| INC-002 negated clause tripped the deceptive-design screen | negation window, 40-character limit stated | FIXED |
| INC-003 dedup worse than the old engine | threshold 0.8 → 0.5 on a pre-registered TUNE split; HELD error 1 vs 2 | FIXED |
| INC-004 done-gate recursed into itself | guard is a test-time stub | UNAVAILABLE (not drilled) |
| INC-005 "old engine" ran the new code | import-origin assertion | FIXED |
| INC-006 personal emails committed | 262 emails in 13 files redacted; history cleaned on a separate branch for the owner | FIXED (emails only) |

## 9. Learning, discoverability, baselines and adversarial cases

- **Lexicon learning (SI).** REJECT. Held-out recall went from 0.763 to 0.789 (+0.026, against a +0.10 rule).
  Precision went from 0.659 to 0.652. Source: `si/DISCOVERABILITY_RESULT.json` (Q2), `si/META_ANALYSIS.md`.
- **Research-method learning (core).** One PROMOTE_CHALLENGER transition on a held-out partition, with its rollback
  recorded. Weak evidence. Source: `si/GATE_RUN_P24.json`, gate 10.
- **Fresh-agent discoverability.** 5 of 5 answerable questions located. The unanswerable one returned NOT_INDEXED.
  One small-model agent, 11 tool calls. Source: `si/DISCOVERABILITY_RESULT.json`.
- **BVSE constitutive baseline.** 4 YES, 4 PARTIAL, 1 NO. The NO is calibration. Source: `bvse/BASELINE.md`.
- **SI ratchet.** 12 questions: 2 YES, 10 PARTIAL. Source: `si/RATCHET.json`. Its Q1 text still calls INC-003 OPEN,
  which is older than the fix in `si/INCIDENTS.json`.
- **Adversarial cases.** 20 cases. The file shows 14 COVERED and 6 PARTIAL: manipulated content, frequency inflated
  by duplicates, fake reviews, mistranslation, bot-inflated demand, and a flywheel learning from its own labels.
  `si/HANDOFF.md` says 8 PARTIAL; the two sources disagree. Source: `si/ADVERSARIAL_CASES.json`.
- **Discovery.** 3 opportunities, all VALIDATE_FIRST, with economics NOT_MODELLED and no experiment executed.
  Expectations: 74 registered, 0 with an observed outcome. Source: `si/HANDOFF.md`, `bvse/HISTORICAL_EVALUATION.md`.
- **Production-reality scan (BVSE).** 0 findings in the declared scope, 3 declared exceptions.
  Source: `bvse/PRODUCTION_REALITY.md`.

## 10. What stayed UNKNOWN, and why

- **Prospective accuracy: UNPROVEN.** No prediction has an observed outcome (`bvse/BASELINE.md`).
- **Historical evaluation: UNKNOWN.** No dataset has temporal integrity, masking and outcome definitions
  (`bvse/HISTORICAL_EVALUATION.md`).
- **Calibration: NO.** No calibration test exists, and the engine emits no probabilities (`bvse/BASELINE.md`).
- **Economics: NOT_MODELLED for both real tenants.** The owners supplied no margin, capacity or cost
  (`bvse/PRODUCTION_REALITY.md`).
- **Growth and trend: UNKNOWN.** Only 30-day coverage was acquired. Recall on Spanish-language text: UNKNOWN. Whether
  copy briefs improve any copy: UNKNOWN (`si/HANDOFF.md`).
- **Cost items:** human time, building-agent tokens, unattended operation and stage latency are UNKNOWN (null in
  `si/COST_REPORT.json`).
- **Unattended operation:** not demonstrated, because no scheduler was installed, by owner decision (`si/HANDOFF.md`).
