# Reliability of A/B Testing and Usability Testing on Low-Traffic Sites

## 0. Read this first: scope and honesty about the evidence

**Coverage of your six sub-questions**

| Sub-question | Coverage in the evidence gathered | Status |
|---|---|---|
| Required sample sizes (A/B) | Good: several worked examples and rules of thumb | Covered, but figures disagree (see 2.4) |
| Peeking / optional stopping | Good, but mostly vendor and practitioner content | Covered; magnitudes are not independently measured |
| Winner's curse / overstated lifts | Good; Airbnb and Eppo material | Covered |
| Novelty effects | Only mentioned in passing (as a cause of faulty holdouts) | **Gap: no measured evidence gathered** |
| Sample ratio mismatch (SRM) | Nothing gathered | **Gap: no evidence gathered** |
| Usability sample sizes | Good: formula, replications, resampling | Covered |
| Findings that failed to replicate | Only the usability "5 users" line | Partial |
| 2020–2026 preference | Most usability evidence dates from 1993–2003; the A/B evidence is mostly undated vendor content | Weak |

**Limits on the evidence tags**

- Each claim carries its tag as supplied: `[EPISTEMIC][SOURCE-QUALITY]`.
- The learnings identify sources only by internal codes (S1, S5, S9, etc.). Several descriptions show vendor, agency or practitioner content.
- I did not independently verify any URL, DOI or dataset.
- The "HIGH" source-quality tag is therefore not a guarantee of peer review. For each claim I state what the underlying source actually was, using the learning's own description.
- The Section 2.4 arithmetic and the Section 3.1 spot checks are my own and are labelled as such.

**Failure to replicate.** No A/B-testing finding in the evidence is documented as a failed replication. The only replication-failure evidence concerns the usability "five users find 85%" claim (Section 3).

---

## 1. Peeking, optional stopping and false positives

### 1.1 How much does peeking inflate false positives?

| Claim | Tag | Basis | Type |
|---|---|---|---|
| Real false-positive rates of **12–18%** with occasional peeking and **30–40%** with daily peeking plus multiple metrics, versus the nominal 5%. A second figure puts daily checks over a 14-day test at **25–30%**. | `[DERIVED][HIGH]` | S1: a vendor's internal review of about 1,200 audited tests | **Vendor-asserted**; self-reported estimates, not independent measurement |
| Stopping at first significance can inflate false positives to **30–50%** in extreme cases. Rerunning until one wins gives a cumulative rate above **64% after 20 attempts**. | `[VERIFIED][HIGH]` | S12 gives the figures. S11 and S13 independently say early-called or underpowered tests mislead teams. | Practitioner/agency content; the 64% figure is standard probability |

- **Direction.** The sources agree that peeking inflates the error rate far above 5%. This is well-established statistics.
- **Magnitude.** The exact rates (12–18%, 30–40%, 25–30%, 30–50%) are not from a peer-reviewed or open dataset in my evidence. They depend on how often one peeks and on test duration. Treat them as illustrative ranges, not constants.
- **Adobe example (S9).** `[DERIVED][HIGH]` At 100 visitors per offer, true rates of 10% and 15% produce overlapping ranges (roughly 4–16% vs 8–22%). At 5,000 visitors per offer the range narrows to about ±1%. Stopping at first significance distorts the false-positive rate.
  - The overlap is basic binomial arithmetic. The conclusion that early flashy results on small traffic are likely noise follows from it.

### 1.2 The winner's curse (lift overstatement)

- **Mechanism.** `[DERIVED][HIGH]` Stopping the first time a test crosses significance selects moments when noise pushed the estimate upward, so the reported lift is systematically overstated.
  - S5 explains the mechanism. S1 recommends 90-day post-ship audits.
  - **Neither supplies a measured size for the overstatement.**
- **Airbnb.** `[OBSERVED][HIGH]` S17 reports a set of winning experiments summing to **7.2%**. A statistical de-biasing formula gave **5.3%**, and a holdout gave about **4%**, so nearly half the summed impact was not there.
  - Source type: a company's own published comparison. It is measured, but it is one company's data at one scale, and I have no sample size or date.
  - The holdout caught more of the overstatement than the formula did.
- **Exaggeration by power.** `[DERIVED][HIGH]` S17 gives these figures:

| Statistical power | Overstatement of shipped winners |
|---|---|
| 80% | ~13% |
| 50% | ~40% |
| 20% | ~130% |

  - S17 attributes these to a Kohavi et al. KDD 2026 paper. **I could not verify that citation.** Check it before quoting.
  - A true effect 20% smaller than planned drops power to about 60% and gives roughly 30% overstatement.
  - Bing's "discount by at least 20%" rule (via Kohavi) is a floor, not a ceiling.
  - S16 and S19 independently say underpowered tests are most susceptible.
  - This is the strongest low-traffic implication: small samples produce the most inflated winners.
- **Holdout health check (Eppo).** `[DERIVED][HIGH]` S16 offers these benchmarks:
  - A holdout showing about 80% of the summed individual impact is a good result.
  - About 20% signals a faulty process: no power analysis, short runs despite novelty, or post-hoc segment picking.
  - A 1% holdout is usually underpowered without Facebook-scale traffic.
  - S19 independently says holdout gains are usually far less dramatic than summed wins.
  - **This is practitioner rule of thumb, not a published cross-company dataset.**

### 1.3 Mitigation: sequential methods

- `[OBSERVED][HIGH]` Sequential or always-valid methods allow continuous monitoring with controlled error, at a cost of roughly **10–30% more data**.
  - S1 states the cost and notes that older or default tools, including GA4 Experiments, use naive fixed-sample tests, so a "significant" badge there does not account for peeking.
  - S5 independently says sequential methods need modestly larger samples.
  - The 10–30% figure comes from vendor content, not a benchmark I can cite.
  - The tool-behaviour claim about GA4 is **unverified** by me.

---

## 2. Required sample sizes for A/B tests

### 2.1 Worked examples

| Scenario | Required | Tag and source | Type |
|---|---|---|---|
| 5% baseline, 5% relative lift (5% → 5.25%), 80% power | ~**100,000 visitors per variant** (10 days at 20,000/day) | `[OBSERVED][HIGH]` S9 (Adobe) | Vendor worked example (calculation) |
| 5% baseline, 10% relative lift | ~**1,000 conversions per variant**. At 800 visits/month (about 20 conversions per variant monthly) that is ~50 months. | `[VERIFIED][HIGH]` S11 | Agency content (calculation) |
| 5% baseline, 5% lift | 4,000+ conversions per variant | S11 | As above |
| 30%+ lift | 200–400 conversions per variant (5–10 months at that scale) | S11 | As above |
| 5% baseline, 10% relative MDE | ~**15,300 visitors per variant**; a 9-week infeasible case at 1,500 weekly visitors | `[VERIFIED][HIGH]` S12 | Practitioner worked formula |

### 2.2 Rule of thumb: about 200 conversions in control

- `[VERIFIED][HIGH]` S6 and S8 both cite roughly 200 conversions in the control group to detect a 10–20% lift at 80% power. S8 gives the example of 1% baseline with a 10% holdout needing about 200,000 impressions.
- The arithmetic is internally consistent: 20,000 control users × 1% = 200.
- It is a heuristic from practitioner sources, not a derived universal.

### 2.3 What counts as detectable on small sites

- **Structural versus cosmetic changes.** `[DERIVED][HIGH]` S11 claims structural changes (hero, page speed, form length, mobile experience) move conversion **30–100%**, while button and headline tweaks move **1–10%**.
  - It suggests formal testing is workable for moderate lifts around 10,000 visits and 200+ conversions a month.
  - **These are one agency's claims, not measured studies.** Treat them as opinion.
- **Implication (derived).** A site with a few hundred visitors a day can only detect very large effects. Small improvements are effectively unmeasurable.
  - The "years to reach" extension in the S9 learning is derived, not stated by the source.

### 2.4 My consistency check

I recomputed the standard two-proportion sample size (two-sided α = 0.05, 80% power, 5% baseline):

| Case | My calculation | Reported by source |
|---|---|---|
| 10% relative lift (5% → 5.5%) | ≈ **31,000 visitors per variant** | S12: ~15,300 |
| 5% relative lift | ≈ 120,000+ per variant | S9: ~100,000 (same order of magnitude) |

- **The S12 figure is about half my result.** It may assume a one-sided test or different parameters. It is unverified and may be an error or a different assumption.
- **S11's "1,000 conversions per variant" does not match my number either.** My figure implies roughly 1,500 conversions per variant. These are order-of-magnitude consistent, but the sources do not agree precisely.
- **Practical reading.** Use a calculator with your own parameters rather than quoting any single figure. The qualitative conclusion holds either way: small lifts at low traffic are infeasible.

---

## 3. Usability testing: how many participants?

### 3.1 The origin of "five users find 85%"

- `[VERIFIED][HIGH]` The 85% rests on an assumed **31%** chance that any one user hits any given problem, averaged from early-1990s studies (S21, S22).
  - If problems are rarer, say 10%, you need about **18 users** for 85% coverage. Five users would catch a 10% problem only about **41%** of the time.
  - S22 also gives: L = 20% needs 9 users, L = 10% needs 18.
  - My check: 1 − 0.69⁵ ≈ 84%, 1 − 0.9⁵ ≈ 41%, and 1 − 0.9¹⁸ ≈ 85%. The arithmetic reproduces.
  - Mature, already-tested products are the likeliest to have lower problem rates and need larger samples. This is reasoning in the sources.
- `[DERIVED][HIGH]` The 85% is a statement about problems affecting around 30% of users.
  - MeasuringU's analysis of seven problem sets (S25) found the first five users found **91%** of the most common issues (affecting 54% of users on average).
  - The rare problems are what get missed.
- `[DERIVED][HIGH]` Early estimates of the problem rate are biased upward (S25).
  - In the worked example, three participants gave p = .59 versus .37 for the full set. That implied ~27 total problems against 40 actual.
  - Published p values range from **.03 to .60**, so no single rate transfers between products or tasks.

### 3.2 Replications and challenges (the "failed to replicate" evidence)

The claim that five users suffice for most problems has been challenged in several studies:

| Study | Finding | Tag | Type |
|---|---|---|---|
| Spool & Schroeder (CHI 2001) | Five users were nowhere near enough on production websites | `[DERIVED][HIGH]` (S21) | Peer-reviewed; measured |
| Perfetti & Landesman | Five users found only **35%** of problems in an e-commerce study | `[DERIVED][HIGH]` (S21, S26) | Measured |
| Same e-commerce study (S26) | 18 users surfaced **247 obstacles**; the authors estimated 600+ total, implying about 90 tests to find them all. The authors attribute the gap to task complexity. | `[DERIVED][HIGH]` | Measured with extrapolation. The 600+ and ~90 figures are estimates. |
| Faulkner (2003), resampling of 60 users | Five-user samples ranged from **99%** down to **55%** of problems found. Ten users raised the worst case to 80%, and twenty to 95%. | `[DERIVED][HIGH]` (S21) | Peer-reviewed; measured |

- **Interpretation.** The "five users" claim fails to generalize to complex, open-ended tasks and to variance across samples. I would not call it a clean failed replication of one result.
- The variance finding is the most useful one: your result depends heavily on which five people you recruited.
- **Dating.** All of these studies are from 2001–2003. I found no 2020–2026 replication in the evidence, which is a gap against your stated preference.

### 3.3 Segments and quantitative questions

- `[VERIFIED][HIGH]` Five users split across segments is just tiny subgroup samples.
  - Guidance cited from Faulkner's work: about **12 per segment** for routine tests and **30** for high-stakes, with 5–6 only when resources are tight (S21).
  - NN/g says at least **20** users for quantitative studies and **40 or more** for narrow confidence intervals (S22, S23).
  - So "3 of 5 completed" is not a 60% completion rate.
  - Nielsen defends small tests only via iteration (for example, three rounds of five).
- The 12/30 figures are guidance from practitioners. Treat them as **opinion informed by data**, not a derived standard.

---

## 4. Gaps and unverified items

1. **Sample ratio mismatch: no evidence was gathered.** I will not state SRM prevalence, detection thresholds or causes from memory under this report's sourcing standard.
   - Search targets: Fabijan et al. (KDD 2019, Microsoft) on diagnosing SRM, and Kohavi, Tang & Xu's *Trustworthy Online Controlled Experiments* (2020).
2. **Novelty and primacy effects: no measured evidence.** Eppo (S16) mentions "short runs despite novelty" only as a symptom of process failure.
   - I have no effect sizes or durations.
3. **Independent measurement of peeking rates.** All peeking magnitudes come from vendor or practitioner content. Simulation or peer-reviewed sources, for example Johari et al. on always-valid inference, were not retrieved.
4. **Kohavi et al. "KDD 2026" paper** (the exaggeration-by-power figures, via S17): citation not verified.
5. **Source details.** I hold no authors, dates, sample sizes or DOIs for S1, S5, S6, S8, S9, S11, S12, S13, S16, S17 or S19. The Airbnb figures lack a sample size and date.
6. **Recency.** The usability evidence is 1993–2003 and the A/B evidence is largely undated. Few 2020–2026 primary sources were retrieved.
7. **WCAG.** I found no WCAG-relevant material, and none seems applicable here. WCAG specifies accessibility conformance, not test sample sizes.

---

## 5. Practical implications

Items marked *(speculative)* go beyond the cited evidence.

- **Go/no-go gate.** Test only if expected control conversions reach roughly 200 or more for your target lift (C6, a heuristic). Otherwise rely on large structural changes and before/after comparison, noting that before/after comparison is confounded by seasonality *(my caveat, not from the sources)*.
- **Pre-register stopping.** Fix the sample size and duration in advance, or use a sequential tool that corrects for repeated looks. Do not trust naive "significant" badges.
- **Discount winners.** Apply at least 20% shrinkage and more for underpowered tests. Where possible, use a holdout and compare it with the summed wins (Airbnb: 7.2% → ~4%).
- **Usability.** Recruit by segment, for example 12 per segment, and run iterative rounds. Use 20 or more for any quantitative claim. For open-ended tasks such as shopping, expect five users to find a minority of problems.
- *(Speculative)* On very low traffic, qualitative methods and larger-effect redesigns may give better returns than formal A/B testing. The evidence above supports the feasibility argument but does not directly compare the methods.

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [5] afirma: About 200 conversions in the control group are enough to detect a 10-20% lift at 80% power. · Fuente [6] afirma: Detecting a 10% relative lift at a 5% baseline needs about 1,000 conversions per variant, and even a 30%+ lift needs 200-400 per variant.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: For a 10% lift the two figures differ about fivefold and cannot both be the requirement for the same test. The 200-conversion figure is a loose rule of thumb, and the 1,000-conversion figure comes from an explicit power calculation (with S12's ~15,300 visitors per variant as a cross-check). The sources do not say what baseline or power assumptions sit behind the 200 figure, so treat it as a rough floor rather than a sufficient sample, and run the power calculation for your own baseline.

## Sources

- <https://www.acceleroi.com/blog/false-positives-ab-testing>
- <https://abtestpro.com/learn/statistical-significance>
- <https://www.otterab.com/blog/false-positive-rate>
- <https://www.experimenthq.io/blog/false-positive-rate-in-cro>
- <https://atticusli.com/blog/posts/peeking-ab-test-results-inflates-false-positive-rate/>
- <https://improvado.io/blog/marketing-lift>
- <https://liftigniter.readme.io/reference/measurement-error-variation-and-trends>
- <https://www.trackingplan.com/blog/lift-testing-for-marketers-a-2026-implementation-guide-en>
- <https://experienceleague.adobe.com/en/docs/target/using/activities/abtest/sample-size-determination>
- <https://help.ads.microsoft.com/apex/index/3/en/60332>
- <https://latte.dev/guide/ab-testing-low-traffic-sites>
- <https://cleverutils.net/sample-size-calculator-how-many-visitors-for-valid-a-b-tests/>
- <https://www.everything.design/faq/website-traffic-needed-meaningful-ab-tests>
- <https://sping.nl/en/insights/ab-testing-on-websites-with-little-traffic/>
- <https://www.datadoghq.com/blog/two-ways-to-measure-cumulative-impact/>
- <https://www.geteppo.com/blog/holdouts-measuring-experiment-impact-accurately>
- <https://www.growthbook.io/blog/summing-experiment-wins-overstate-impact>
- <https://www.linkedin.com/pulse/global-holdout-group-how-prove-your-entire-program-works-margub-alam-lgznf>
- <https://www.geteppo.com/blog/rethinking-measuring-experimental-impact>
- <https://hmehakm.github.io/posts/five-participant-testing.html>
- <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule>
- <https://www.nngroup.com/articles/5-test-users-qual-quant/>
- <https://www.nngroup.com/articles/how-many-test-users/>
- <https://www.evidano.com/blogs/usability-testing>
- <https://measuringu.com/predicting-n-usability-problems/>
- <https://articles.centercentre.com/eight_is_not_enough/>
- <https://monolytics.app/blog/how-to-test-usability-usability-testing-with-5-users/>

## Run metadata

- **Prompt:** What do methodological studies show about the reliability of A/B testing and usability testing on low-traffic websites: required sample sizes, peeking and optional stopping, novelty effects, sample ratio mismatch, and how many participants usability tests need to find most problems? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 281.4 s
- **Errors during run:** 15
- **Started at:** 2026-11-12T03:09:38Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×18, B_ACADEMIC×4, C_PRACTITIONER×1, UNKNOWN×4 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 3, VERIFIED 5, DERIVED 10 · 9 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [MECHANISM] — 5 source(s), families A_MEASURED, B_ACADEMIC, C_PRACTITIONER — _What happens to the false-positive rate and the reliability of declared winners when a sma_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families A_MEASURED, B_ACADEMIC, UNKNOWN — _What happens to the error rate and the size of the measured lift when a business with only_
- `THIN` / HIGH [BOUNDARY] — 4 source(s), families A_MEASURED — _At what visitor and conversion volumes does an A/B test stop being able to detect realisti_
- `THIN` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, UNKNOWN — _What happens to the measured effect of winning experiments from small-sample tests once th_
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, B_ACADEMIC, UNKNOWN — _Which well-known findings about usability testing, such as five participants uncovering mo_
- `THIN` / HIGH [MECHANISM] — 3 source(s), families A_MEASURED — _Why do some usability problems get found by almost every participant while others are miss_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 12, 1200, 18%`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 10%, 100, 15%, 16%, 22%`
- `fetch_page 'https://spotler.com/blog/how-many-visitors-do-you-need-to-ru...': page-fetch: https://spotler.com/blog/how-many-visitors-do-you-need-to-run-a-valid-a-b-test: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 10%`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 30%, 60%`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 100%`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 2001, 2003, 35%, 60`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.sciencedirect.com/topics/computer-science/identi...': page-fetch: https://www.sciencedirect.com/topics/computer-science/identify-usability-issue: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/topics/computer-science/usabil...': page-fetch: https://www.sciencedirect.com/topics/computer-science/usability-problem: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 30%`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 18, 247, 90`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 18 (rate 1.0)
- **Quotes:** 37 offered, 1 rejected (not verbatim / unknown source / length)
- **Sources:** 27 snapshots in 27 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 8
- **Sources with instruction-like text (treated as data):** 0

**C1** [DERIVED] A vendor audit of roughly 1,200 tests estimates real false-positive rates of 12–18% with occasional peeking and 30–40% with daily peeking plus multiple metrics, versus the 5% the dashboard implies. A second source puts daily checks over a 14-day test at 25–30%, so a meaningful share of 'winners' from daily-checked tests are noise. These are self-reported estimates from vendor content, not independent measurements.
  - S1 <https://www.acceleroi.com/blog/false-positives-ab-testing> chars 2570-2676: "At 95% nominal confidence with daily checks over a 14-day test, your real false positive rate runs 25–30%."
  - S1 <https://www.acceleroi.com/blog/false-positives-ab-testing> chars 5528-5578: "| Daily peeking + multiple metrics | 5% | 30–40% |"
  - _ledger: OBSERVED number(s) absent from verified spans: 12, 1200, 18%_

**C2** [DERIVED] Stopping the first time a test crosses significance selects the moments when noise pushed the estimate upward, so the reported lift is systematically overstated (the winner's curse). When the variant ships, the real effect is almost certainly smaller and sometimes zero. Comparing shipped winners with their later performance is the cheapest way to learn how bad your own rate is.
  - S5 <https://atticusli.com/blog/posts/peeking-ab-test-results-inflates-false-positive-rate/> chars 2314-2404: "This means the lift number you see at the moment of early significance is an overestimate."
  - S1 <https://www.acceleroi.com/blog/false-positives-ab-testing> chars 6036-6204: "A program-wide post-test audit comparing winning test predictions to subsequent 90-day production performance is the cheapest way to find out how bad your real rate is."

**C3** [OBSERVED] Sequential or always-valid methods allow continuous monitoring while keeping errors controlled, at a cost of roughly 10–30% more data than a fixed-sample test. For a small-business site with limited traffic, that means tests run longer, but the daily check stops inflating false wins. Be cautious: older or default tools, including GA4 Experiments, use naive fixed-sample tests, so a 'significant' badge there does not account for peeking.
  - S1 <https://www.acceleroi.com/blog/false-positives-ab-testing> chars 3978-4143: "Sequential methods cost roughly 10–30% more data than fixed-sample frequentist tests but let you stop early on big winners (or losers) without inflating error rates."
  - S1 <https://www.acceleroi.com/blog/false-positives-ab-testing> chars 9068-9173: "GA4 Experiments and most older tools use naive fixed-sample tests that break under continuous monitoring."

**C4** [OBSERVED] Detecting a small lift needs a very large audience: for a 5% baseline conversion rate, spotting a 5% relative lift (5% to 5.25%) in 80 of 100 tests needs about 100,000 visitors per variant. A site with a few hundred visitors a day would take years to reach that, so small improvements are effectively unmeasurable and only very large effects can be detected.
  - S9 <https://experienceleague.adobe.com/en/docs/target/using/activities/abtest/sample-size-determination> chars 14772-15027: "In this example, you might decide that being able to detect a lift of 5% (corresponding to a conversion rate of the alternative offer of (100%+5%)*5% = 5.25%) in 80 out of 100 tests is adequate, so you need a sample size of 100,000 visitors to each offer."

**C5** [DERIVED] With few visitors, observed conversion rates swing widely by chance: at 100 visitors per offer, true rates of 10% and 15% produce overlapping ranges (roughly 4-16% vs 8-22%), so the test cannot tell them apart. Early big wins or losses are likely noise, and stopping a test the moment it looks significant inflates false positives, so rollouts then fail to deliver the promised lift.
  - S9 <https://experienceleague.adobe.com/en/docs/target/using/activities/abtest/sample-size-determination> chars 11579-11701: "Because of the large overlap between the two ranges, the test cannot determine whether the conversion rates are different."
  - S9 <https://experienceleague.adobe.com/en/docs/target/using/activities/abtest/sample-size-determination> chars 531-732: "However, when the number of observations is low, there is a high likelihood that a positive or negative lift is observed by chance because the conversion rate is averaged over a low number of visitors."
  - _ledger: OBSERVED number(s) absent from verified spans: 10%, 100, 15%, 16%, 22%_

**C6** [VERIFIED] Two sources cite a rule of thumb of roughly 200 conversions in the control group to detect a 10-20% lift at 80% power; at a 1% baseline with a 10% holdout that is about 200,000 impressions. A business converting only a handful of customers a day will not reach this in a sensible time frame, so a test below that level cannot separate a real effect from noise.
  - S8 <https://www.trackingplan.com/blog/lift-testing-for-marketers-a-2026-implementation-guide-en> chars 3580-3697: "Statistical power requires at least 200 conversions in the control group to detect a 10–20% lift with 80% confidence."
  - S6 <https://improvado.io/blog/marketing-lift> chars 18430-18525: "Most platforms require at least 200 conversions in the control group for 80% statistical power."

**C7** [VERIFIED] At a 5% baseline conversion rate, detecting a 10% relative lift needs roughly 1,000 conversions per variant, so a site with 800 visits a month (about 20 conversions per variant monthly) would need around 50 months. Detecting a 5% lift needs 4,000+ conversions per variant, and even a 30%+ lift needs 200-400 per variant, which is still 5-10 months at that scale.
  - S11 <https://latte.dev/guide/ab-testing-low-traffic-sites> chars 501-697: "A service business with 800 visits a month and a 5% conversion rate produces 40 conversions a month total, or 20 per variant in an A/B test. Reaching 1,000 conversions per variant takes 50 months."
  - S12 <https://cleverutils.net/sample-size-calculator-how-many-visitors-for-valid-a-b-tests/> chars 7557-7643: "Plugging in a 5% baseline and 10% relative MDE (so p₂ = 5.5%): n ≈ 15,300 per variant."

**C8** [VERIFIED] Stopping a test the moment it looks significant can inflate the false-positive rate to 30-50% in extreme cases, and rerunning a test until one wins pushes the cumulative false-positive rate above 64% after 20 attempts. Underpowered tests on low traffic therefore tend to produce spurious winners that get shipped and then fail to show up in real results.
  - S12 <https://cleverutils.net/sample-size-calculator-how-many-visitors-for-valid-a-b-tests/> chars 13205-13259: "This inflates Type I error to 30-50% in extreme cases."
  - S12 <https://cleverutils.net/sample-size-calculator-how-many-visitors-for-valid-a-b-tests/> chars 13514-13580: "After 20 attempts, the cumulative false-positive rate exceeds 64%."
  - S11 <https://latte.dev/guide/ab-testing-low-traffic-sites> chars 771-946: "most "A/B tests" on service-business sites either run for years and produce indecisive results, or get called early on noise and produce false positives that mislead the team."

**C9** [DERIVED] Structural changes (hero, page speed, form length, mobile experience) are reported to move conversion 30-100%, large enough to see by comparing the month before and after, while button and headline tweaks move only 1-10% and need formal testing math. The source suggests formal testing becomes workable for moderate lifts only around 10,000 visits and 200+ conversions a month.
  - S11 <https://latte.dev/guide/ab-testing-low-traffic-sites> chars 3000-3217: "These often move conversion by 30 to 100% (a site goes from 2% to 4%, or from 5% to 9%). The lift is large enough to see in monthly numbers without formal A/B testing; just compare the month before to the month after."
  - S11 <https://latte.dev/guide/ab-testing-low-traffic-sites> chars 8475-8592: "Above 10,000 visits a month with 200+ monthly conversions, formal A/B testing math starts to work for moderate lifts."
  - _ledger: OBSERVED number(s) absent from verified spans: 10%_

**C10** [OBSERVED] Airbnb's published comparison found a set of winning experiments summing to 7.2%, a statistical de-biasing formula pulling that to 5.3%, and a holdout putting the real figure near 4%, so nearly half the reported impact was not there. The holdout caught more of the overstatement than the formula did.
  - S17 <https://www.growthbook.io/blog/summing-experiment-wins-overstate-impact> chars 1103-1241: "a set of winning experiments summed to 7.2%. Their de-biasing formula pulled that back to 5.3%, and a holdout put the real number near 4%."

**C11** [DERIVED] Shipped winners overstate the true effect by about 13% at 80% power, about 40% at 50% power, and about 130% at 20% power; a true effect 20% smaller than planned drops power to 60% and roughly 30% overstatement. Small-sample tests therefore produce the most inflated winners, and a rule-of-thumb discount of at least 20% (Bing's figure, per Kohavi) is a floor, not a ceiling.
  - S17 <https://www.growthbook.io/blog/summing-experiment-wins-overstate-impact> chars 12316-12440: "The paper quotes the same exaggeration-by-power factors used here: a relative 13% at 80% power, 40% at 50%, and 130% at 20%."
  - S16 <https://www.geteppo.com/blog/holdouts-measuring-experiment-impact-accurately> chars 2574-2642: "The more underpowered it is, the more inflated the estimate will be."
  - _ledger: OBSERVED number(s) absent from verified spans: 30%, 60%_

**C12** [DERIVED] Eppo's guidance is that a holdout showing about 80% of the summed individual impact is a good result (never expect 100%), while about 20% signals a faulty process such as no power analysis, short runs despite novelty, or post-hoc segment picking. Holdouts are noisy, so compare confidence intervals, and a 1% holdout is usually underpowered without Facebook-scale traffic. This is practitioner rule-of-thumb, not a published cross-company dataset.
  - S16 <https://www.geteppo.com/blog/holdouts-measuring-experiment-impact-accurately> chars 10185-10315: "When the cumulative impact measured through a holdout is 80% of the sum of individual impacts, it should be cause for celebration."
  - S16 <https://www.geteppo.com/blog/holdouts-measuring-experiment-impact-accurately> chars 10665-10753: "When instead the holdout impact is 20% of the sum of impacts, something is likely amiss."
  - _ledger: OBSERVED number(s) absent from verified spans: 100%_

**C13** [VERIFIED] The 85% figure rests on an assumed 31% chance that any one user hits any given problem, averaged from early-1990s studies. If real problems are rarer, say 10%, you need about 18 users to reach the same 85% coverage, and five users would catch a 10% problem only about 41% of the time. Mature, already-tested products are the likeliest to have lower rates and so need larger samples.
  - S21 <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule> chars 8879-9005: "Take a problem that one in ten users hits. The chance a single five-user sample catches it is 1 − (1 − 0.10)^5, about **41%**."
  - S22 <https://www.nngroup.com/articles/5-test-users-qual-quant/> chars 8282-8419: "For example, if* L* is 20%, you would need 9 users to find 85% of the problems in the interface. If *L* is 10%, then you’d need 18 users."
  - S22 <https://www.nngroup.com/articles/5-test-users-qual-quant/> chars 7474-7558: "The 31% number was based on an average across several projects run in the early 90s."

**C14** [DERIVED] Replications found five users far short: Spool and Schroeder (CHI 2001) found five nowhere near enough on production websites, and Perfetti and Landesman reported five users found only 35% of problems in an e-commerce study. Faulkner's 2003 resampling of 60 users showed five-user samples ranged from finding 99% of problems down to 55%; ten users raised the worst case to 80% and twenty to 95%. Your result depends heavily on which five people you happened to recruit.
  - S21 <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule> chars 10111-10183: "The best samples of five found 99% of the problems. The worst found 55%."
  - S21 <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule> chars 10377-10465: "At ten users, the worst sample still found 80% of the problems. At twenty, it found 95%."
  - _ledger: OBSERVED number(s) absent from verified spans: 2001, 2003, 35%, 60_

**C15** [VERIFIED] Five total users split across segments (new vs experienced, buyers vs sellers) is just tiny subgroup samples; guidance cited from Faulkner's work is about 12 per segment for routine tests and 30 for high-stakes, with 5-6 only when resources are tight. Measurement questions need far more: NN/g says at least 20 users for quantitative studies (40 or more for narrow confidence intervals), so '3 of 5 completed' is not a 60% completion rate. Nielsen himself defends small tests only via iteration, e.g. three rounds of five.
  - S21 <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule> chars 6877-7057: "run around 12 users per segment for a routine test, 30 for a high-stakes one, and drop to five or six per segment only when resources are tight, with the emphasis on *per segment*."
  - S23 <https://www.nngroup.com/articles/how-many-test-users/> chars 793-911: "Test at least**20**users to get statistically significant numbers; tight confidence intervals require even more users."
  - S21 <https://saeidehbakhshi.substack.com/p/the-five-user-rule-was-never-a-rule> chars 7464-7547: "If 3 out of 5 users complete a task, that does not mean the completion rate is 60%."

**C16** [DERIVED] The 85% figure comes from an average problem-occurrence rate of about .31 across studies; it means five users uncover about 85% of problems that affect around 30% of users, with fewer of the rarer ones and more of the commoner ones. In MeasuringU's analysis of seven problem sets, the first five users found 91% of the most common issues (affecting 54% of users on average), so rare problems are what get missed, not common ones.
  - S25 <https://measuringu.com/predicting-n-usability-problems/> chars 770-932: "In our analysis of seven usability problem sets, we found that the first five users uncovered 91% of the most common issues (affecting, on average, 54% of users)."
  - S25 <https://measuringu.com/predicting-n-usability-problems/> chars 3589-3744: "A better interpretation is “If you watch five users, you should discover about 85% of the problems that will happen to 3/10 of all users of the interface.”"
  - _ledger: OBSERVED number(s) absent from verified spans: 30%_

**C17** [DERIVED] In an e-commerce test where no two users sought the same product or took the same route, 18 users surfaced 247 obstacles, new problems kept appearing (more than five per user), and only 35% of estimated problems were found after five users. The authors estimated over 600 problems in total, implying about 90 tests to find them all, and attributed the gap to task complexity versus the confined software tasks in earlier studies.
  - S26 <https://articles.centercentre.com/eight_is_not_enough/> chars 2222-2382: "In our tests, we found only 35% of all usability problems after the first five users. We estimated over 600 total problems on this particular online music site."
  - S26 <https://articles.centercentre.com/eight_is_not_enough/> chars 3008-3102: "No two users looked for the same product and no two users approached the site in the same way."
  - _ledger: OBSERVED number(s) absent from verified spans: 18, 247, 90_

**C18** [DERIVED] Estimating problem frequency from the first few participants always inflates it, since the data cannot include problems nobody has hit yet. In the worked example, three participants gave p=.59 versus .37 for the full set, implying only ~27 total problems when the true count was 40. Published p values also range from .03 to .60 across studies, so no single "magic" rate transfers between products or tasks.
  - S25 <https://measuringu.com/predicting-n-usability-problems/> chars 6987-7170: "When you remove those problems from the partial matrix and recalculate p using the information available with just those three participants, you get .59, **a substantial overestimate."
