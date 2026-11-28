# Which landing-page and checkout changes raise completed conversions, and which fail to hold up

## 1. Bottom line

- **Most tests find nothing.** Win rates run from roughly 12% to 33%, and the median effect in unbiased collections is close to zero.
- **Published case-study lifts are the selected tail.** Winners average high single to low double digits, and rollout results are usually smaller than test results.
- **The research did not retrieve a controlled-experiment evidence base for specific tactics.** It does not support a ranked list of "changes that work" with primary-source effect sizes. What it supports is a body of meta-level evidence on how often and how much tests win, plus several measurement pitfalls that produce false wins.
- **Some claims in the evidence are weaker than their tags suggest.** I flag these in section 6.

**Evidence labels.** Each claim carries its tag as `[EPISTEMIC][SOURCE-QUALITY]`, and the ledger IDs (C#, S#) refer to the research ledger. The "Evidence type" labels (measured, vendor-asserted, opinion) are my classification of the underlying source as described in the learnings. I did not re-open the primary sources.

## 2. How often tests win, and by how much

### 2.1 Win rates

| Source | Sample | Reported win rate | Evidence type |
|---|---|---|---|
| Analytics-Toolkit | 1,001 tests by experienced practitioners | ~33.5% | Measured (aggregate of practitioner tests) |
| Convert.com | 28,304 experiments | ~20% reached 95% significance | Measured, vendor platform data |
| Optimizely | Platform data (as cited secondhand) | ~12% | Vendor-reported, secondhand |

- **[VERIFIED][HIGH]** Only a minority of experiments produce a significant improvement, even when skilled teams run them. The majority show no detectable change or lose. (C1; S2, S4)
- **Implication:** Treat any single test as "probably nothing" and budget for a program of many tests.
- **Caveat:** The three win rates differ by nearly 3x. They come from different populations (expert practitioners, a vendor customer base, a platform), and the research did not reconcile them.

### 2.2 Effect-size distribution

| Statistic (1,001-test sample) | Value |
|---|---|
| Median lift, all tests | 0.08% |
| Mean lift, all tests | 2.08% |
| Share with no or negative impact | Nearly half |
| Significant winners: median / mean lift | 7.5% / 15.9% |
| Non-significant tests: mean lift | −4.9% |

- **[DERIVED][HIGH]** The typical change is indistinguishable from zero. Only significant winners show large lifts, and these are selected on significance. (C2; S2)
- **Practical reading** (my inference from the figures above, not a sourced claim): a realistic planning figure for a winning test is single to low double digits. The all-tests expectation is about zero.
- **[DERIVED][HIGH]** Vendor case libraries show only wins, ranging from +6% to +123.4% across 15 cases. Unbiased collections show a near-zero median. (C3; S4)
- **[DERIVED][HIGH]** Industry guidance (CXL) says to halve projected gross profit from a testing program for false winners, novelty and implementation errors, and to re-validate single results above 30% with a holdout. This is practitioner guidance, not a measured shrinkage rate. (C3)

### 2.3 Why test lift overstates rollout lift

- **[OBSERVED][HIGH]** Several mechanisms inflate test lift relative to rollout (C7; S11):
  - Winner's curse: picking the best-looking variant selects for luck.
  - Novelty effects.
  - Limited segment exposure.
  - Unrepresentative test conditions.
- The source cites a 30% test lift that barely moved company-wide metrics. This is an anecdote, not a measured rate of shrinkage.
- Report lift with a confidence interval, not as a point estimate. (S13)
- **[DERIVED][HIGH]** Relative lift is inflated when the control rate is low. A 50% lift on a 0.2% control rate means only 0.3% in the exposed group. Relative lift cannot be compared across studies with different baselines. Judge changes by incremental conversions or revenue against cost. (C11; S14, S15)

## 3. Funnel changes: what the evidence supports

This is the thinnest part of the research. The retrieved learnings contain **no controlled experiment with a named sample size and date** for any specific landing-page element such as headline, hero image, CTA colour, form length, trust badges or social proof. They contain only the following funnel-relevant claims.

| Claim | Tags | Evidence type | Strength |
|---|---|---|---|
| Technical failures (dead buttons, failed submissions, script conflicts, unclear validation) drive a large share of abandonment. In 2025, across 9B+ sessions, rage clicks rose 56%, post-error exits rose 40% and bounce rates rose 64%. Fix broken flows before design or messaging tests. (C17; S24, S26) | [DERIVED][MEDIUM] | Measured session telemetry, but from analytics vendors. Year-over-year figures are descriptive, not causal. | Medium. The conclusion that broken flows are a leak follows from the data. The "large share" magnitude is vendor-asserted. |
| Forced registration: ~35% of shoppers abandon when made to register. Post-purchase account creation is recommended. (C18; S23, S25, S26) | [DERIVED][MEDIUM] | The 35% figure appears in one source (S23). It is unclear whether it is a survey or a test. The post-purchase recommendation is agreed across three sources but is not a measured A/B result. | Medium-low |
| Overly effortless checkout can reduce perceived payment security, so keep protective steps and remove redundant fields. (C18; S25) | [DERIVED][MEDIUM] | Opinion and reasoning. No measured result. | Low. Treat as a hypothesis. |

**Gap:** No measured, dated A/B effect sizes were retrieved for guest checkout, field-count reduction, progress indicators, payment-method mix, page speed, or booking-specific flows (availability calendars, price display, fee disclosure). The research did not find or retrieve primary sources for them, so I cannot state their true effect sizes.

## 4. Commonly recommended tactics that fail or reverse

### 4.1 Fabricated urgency and scarcity

- **[OBSERVED][HIGH, but see caveat]** Fake countdown timers (~+6%) and "only X left" on unlimited items (~+4%) show short-term lifts that **reverse within 60 days** as return rates climb. A tactic that lifts same-day conversion 15% but raises returns 20% is a net loss. (C13; S22)
  - **Caveat:** The source is a vendor blog with unsourced figures. This is **vendor-asserted**, not a replicated controlled trial, despite the OBSERVED tag. Treat the direction as plausible and the magnitudes as unverified.
- **[OBSERVED][HIGH, but see caveat]** A Baymard 2024 benchmark is reported to show one well-placed scarcity cue outperforming three or more stacked cues by 23%. Separately, 37% of shoppers reportedly abandoned a cart over distrust of aggressive urgency. (C14; S22)
  - **Caveat:** Both figures reach us secondhand through S22. I did not verify them against Baymard's publication, so mark them **unverified**.
  - S19 independently advises one or two signals per page, with no figure.

### 4.2 Conversion lifts that do not translate to value

- **[DERIVED][HIGH]** Examples from two practitioner sources (C6; S6, S8):
  - An 8% conversion gain with flat profit, because visitors shifted to low-margin products.
  - A 28% jump in B2B demo requests with no pipeline gain.
  - A press-quote test that was inconclusive overall but earned ~$9K/month on desktop and lost on mobile.
  - These are anecdotes from practitioner write-ups, not systematic data, and the point they make is about metric choice. Revenue or profit per visitor, split by device, would have caught the first and rescued the second.
- **[HYPOTHESIS][HIGH]** A conversion winner can fail to raise revenue because of duplicate transactions, missing order values, heavier discounting, refunds and cross-system mismatches. Reconcile testing-platform revenue against backend revenue before scaling. The source is a consultant's promotional piece with no measured outcomes, so this is practitioner opinion. S11 adds that return rates can offset a 20% checkout lift, also as an assertion. (C9; S11, S12)

### 4.3 Replication, specifically

- **Gap:** The research did not retrieve a **named, published failed replication** of a specific CRO tactic, such as a peer-reviewed or preregistered replication study. The only direct evidence of non-replication is:
  1. The aggregate gap between selected case studies and unbiased distributions (C3).
  2. The vendor-asserted reversal of fake urgency (C13).
  3. Anecdotal test-to-rollout shrinkage (C7).
- This is an honest gap, not evidence that tactics replicate.

## 5. Why published A/B results are unreliable: measurement pitfalls

| Pitfall | Finding | Tags | Evidence type |
|---|---|---|---|
| Peeking | Daily checks with stopping at first p<0.05 raise false positives from 5% to over 25% (Optimizely research, cited secondhand). One test went from 97% confidence at 138 orders to 82% about 30 orders later. Early 20–50% gaps shrink with sample size. (C4; S7, S8, S9) | [VERIFIED][HIGH] | Measured by a vendor, secondhand. The 97%→82% case is an anecdote. |
| Peeking, narrative form | Peeking at day 3 is "the biggest killer of A/B tests". Tests must span weekly cycles. With 20 metrics, one will look significant by chance. Adobe's fixed-sample mode assumes a set sample size, while its Bayesian mode is described as safe to monitor continuously. (C8; S11, S13) | [DERIVED][HIGH] | Opinion and documentation. No measured data. |
| Sample ratio mismatch | Uneven splits such as 52/48 for an intended 50/50 signal broken randomization or logging and can produce phantom wins. (C5; S6, S9) | [VERIFIED][HIGH] | Reported experience (Microsoft, DoorDash) via a secondary source. |
| Duplicate events and tracking pollution | These create false winners. (C5; S6) | [VERIFIED][HIGH] | Practitioner report |
| Novelty and seasonality | Short tests capture novelty and seasonal effects. Keeping 5–10% of users on the old experience post-launch tests whether a lift persists. (C5; S7, S9) | [VERIFIED][HIGH] | Practitioner practice, not a measured effect |
| Snapshot lift | A channel with strong lift in Q1 may behave differently in Q4. A result during a seasonal peak or launch may not replicate in a flat period. (C10; S14, S16) | [DERIVED][HIGH] | Opinion. No decay rate quantified. |
| Holdout contamination | Control leakage compresses measured lift toward zero. Mid-test tracking breakage corrupts results. Check isolation before concluding a gain has faded. (C12; S14, S16) | [DERIVED][HIGH] | Methodological guidance |

## 6. Tag and source-quality caveats

I carried the tags as given, but several do not match their evidence.

- **C13 and C14** are tagged OBSERVED/HIGH but rest on one vendor blog with unsourced figures. Read them as vendor-asserted.
- **C4's 25% figure** is Optimizely's research cited via S9. I did not see the original.
- **C1's 12% figure** is vendor platform data cited secondhand. The 33.5% and ~20% figures have clearer provenance.
- **C7** is tagged OBSERVED, but the evidence is a list of causes plus an anecdote, not a measured shrinkage rate.
- **C17 and C18** come from analytics and UX vendors with commercial interest in the "broken funnel" and "friction" narratives.

## 7. What is missing

Per your request for primary sources (peer-reviewed studies, standards, datasets with sample size and date), the research found none of these for the tactic-level questions. Specifically absent:

- Peer-reviewed or preregistered experiments on landing-page or checkout elements.
- WCAG or other standards evidence tying accessibility conformance to completed conversions.
- Large dated datasets of checkout abandonment causes with sample sizes. The 35% forced-registration figure is unsourced.
- Booking-specific experiments (travel, appointments, hotels).
- Named replication failures.
- Quantified decay rates for launch-time gains.

## 8. Suggestions beyond the research (my judgment, not sourced)

These are **[HYPOTHESIS]**, not research findings. I did not verify any of them in this session.

1. **Shrink estimates statistically.** Fit an empirical-Bayes prior over your own past test lifts, or use published distributions like the 1,001-test sample as a prior. This formalizes the "halve it" heuristic and directly addresses winner's curse.
2. **Use sequential or always-valid inference** if stakeholders will peek. This is a more robust fix than banning peeking.
3. **Add an automatic SRM check** and a backend-revenue reconciliation to the experiment pipeline, so false winners are flagged by default.
4. **Set guardrail metrics** (returns, refunds, margin, lead quality) as pre-registered co-primary outcomes. This addresses the conversion-up, profit-flat pattern.
5. **Prioritize error and validation fixes first.** C17 suggests these are the highest-confidence leaks, and fixing them needs no experiment-grade effect-size estimate.
6. **Check accessibility standards directly.** From background knowledge, WCAG 2.2 includes Success Criteria 3.3.7 (Redundant Entry) and 3.3.8 (Accessible Authentication) that are relevant to checkout forms. I did not verify this against the standard, and I know of no evidence tying conformance to conversion lift. Verify against the W3C text before relying on it.
7. **Next research pass.** Pull primary sources directly, including the Analytics-Toolkit meta-analysis, Baymard's checkout research, and any academic work on online-experiment replication, then re-test the secondhand figures marked unverified above.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://www.articos.com/blog/ab-testing-examples>
- <https://blog.analytics-toolkit.com/2022/what-can-be-learned-from-1001-a-b-tests/>
- <https://www.omniconvert.com/blog/ab-testing-examples/>
- <https://www.shno.co/marketing-statistics/growth-experimentation-statistics>
- <https://www.library.hbs.edu/working-knowledge/is-ab-testing-effective-evidence-from-35000-startups>
- <https://www.linkedin.com/pulse/hidden-cro-tracking-problem-turns-winning-tests-lost-revenue-alam-hbgcc>
- <https://www.linkedin.com/pulse/why-winning-ab-tests-sometimes-lose-optibasehq-pccxf>
- <https://convertibles.dev/blogs/optimization/why-ab-tests-fail>
- <https://www.kdnuggets.com/a-b-testing-pitfalls-what-works-and-what-doesnt-with-real-data>
- <https://www.productcoalition.com/p/ep104-why-your-ab-test-winners-disappear>
- <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact>
- <https://www.linkedin.com/pulse/why-winning-ab-tests-still-lose-money-when-revenue-tracking-alam-iie9c>
- <https://experienceleague.adobe.com/en/docs/target/using/reports/statistical-methodology/statistical-calculations>
- <https://improvado.io/blog/marketing-lift>
- <https://support.google.com/google-ads/answer/14102450?hl=en-EN>
- <https://www.trackingplan.com/blog/lift-testing-for-marketers-a-2026-implementation-guide-en>
- <https://help.ads.microsoft.com/apex/index/3/en/60332>
- <https://wallid.co/blog/tpost/usk6isd5c1-conversion-psychology-in-e-commerce-5-tr>
- <https://ecomhint.com/blog/fomo-marketing-ecommerce>
- <https://trivas.ai/resources/blog-insights/advanced-conversion-rate-tactics>
- <https://hello.quikly.com/blog/conversion-rate-optimization-best-practices>
- <https://conversion.studio/blog/urgency-scarcity-marketing>
- <https://www.omniconvert.com/blog/ecommerce-checkout-optimization/>
- <https://clarity.microsoft.com/blog/why-checkouts-and-forms-fail/>
- <https://atticusli.com/blog/posts/checkout-flow-paradox-fewer-steps-more-conversions/>
- <https://www.fullstory.com/blog/checkout-friction/>

## Run metadata

- **Prompt:** What do controlled experiments and published A/B test results show about which landing-page and booking or checkout funnel changes increase completed conversions? Which commonly recommended CRO tactics fail to replicate, and how large are typical true effect sizes? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 285.0 s
- **Errors during run:** 11
- **Started at:** 2026-11-12T02:37:04Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 2 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×14, B_ACADEMIC×4, UNKNOWN×8 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 4, VERIFIED 3, DERIVED 8, HYPOTHESIS 1 · 4 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, B_ACADEMIC — _What do large collections of real A/B tests, run by independent researchers or by the comp_
- `COVERED` / HIGH [MECHANISM] — 5 source(s), families A_MEASURED, B_ACADEMIC, UNKNOWN — _Why do A/B tests that look like clear winners often fail to deliver the same gain after la_
- `COVERED` / HIGH [MECHANISM] — 3 source(s), families A_MEASURED, B_ACADEMIC — _When a conversion lift reported from a single winning A/B test is rolled out, why does the_
- `THIN` / HIGH [COUNTEREXAMPLE] — 4 source(s), families A_MEASURED, UNKNOWN — _What happens to the measured lift of a website change when a business keeps a small group _
- `THIN` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, UNKNOWN — _Which widely recommended conversion tactics, such as urgency timers, scarcity messages, so_
- `THIN` / MEDIUM [MECHANISM] — 4 source(s), families A_MEASURED, UNKNOWN — _Why do some checkout and form simplifications end up lowering completed purchases or lead _

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 1001, 120%, 25, 4.9%`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: spans carry no figure`
- `fetch_page 'https://fastercapital.com/content/Conversion-Lift-Testing-Th...': page-fetch: https://fastercapital.com/content/Conversion-Lift-Testing-The-Science-Behind-Conversion-Lift-Testing--Exploring-the-Methodology.html: HTTP Error 403: Forbidden`
- `fetch_page 'https://fastercapital.com/content/Conversion-Lift--How-to-Me...': page-fetch: https://fastercapital.com/content/Conversion-Lift--How-to-Measure-and-Improve-Conversion-Lift-with-A-B-Testing.html: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> OBSERVED: ledger: VERIFIED needs 2 independent lineages, verified spans cover 1`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://www.measured.com/faq/incremental-lift-analysis-pract...': page-fetch: https://www.measured.com/faq/incremental-lift-analysis-practical-guide-iroas-confidence-intervals/: Remote end closed connection without response`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://growth-engines.com/insights/ecommerce/ecommerce-chec...': page-fetch: https://growth-engines.com/insights/ecommerce/ecommerce-checkout-optimization: Remote end closed connection without response`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 40%, 56%, 64%`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 18 (rate 1.0)
- **Quotes:** 43 offered, 1 rejected (not verbatim / unknown source / length)
- **Sources:** 26 snapshots in 26 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 4
- **Sources with instruction-like text (treated as data):** 0

**C1** [VERIFIED] Across large test collections, only a minority of experiments produce a significant improvement: about 33.5% among expert practitioners, roughly 20% in a 28,304-experiment Convert.com sample, and as low as 12% in Optimizely's platform data. So the majority of tests either show no detectable change or lose, even when run by skilled teams.
  - S2 <https://blog.analytics-toolkit.com/2022/what-can-be-learned-from-1001-a-b-tests/> chars 11333-11451: "About **33.5% of all A/B tests have a statistically significant outcome in which a variant outperformed the control**."
  - S4 <https://www.shno.co/marketing-statistics/growth-experimentation-statistics> chars 7384-7630: "One in five CRO experiments reaches the 95% statistical significance mark, based on analysis of 28,304 experiments picked randomly from Convert.com customers and published by CXL in its analysis of learning from experiments across multiple years."
  - S4 <https://www.shno.co/marketing-statistics/growth-experimentation-statistics> chars 4493-4888: "Only 12% of experiments produce a winning result according to Optimizely’s Evolution of Experimentation Report based on analysis of platform data, meaning the overwhelming majority of experiments produce either no positive result or a negative result requiring the retention of..."

**C2** [DERIVED] In 1,001 tests by experienced practitioners, the median lift was 0.08% and the mean 2.08%, with nearly half of tested changes having no or negative impact. Only the significant winners average a large lift (median 7.5%, mean 15.9%), and non-significant tests skew slightly negative (mean -4.9%). The headline lifts of 25-120% in vendor case studies are the selected tail, not the typical result.
  - S2 <https://blog.analytics-toolkit.com/2022/what-can-be-learned-from-1001-a-b-tests/> chars 12585-12855: "The **median lift estimate is just 0.08%, whereas the mean is 2.08%** ([standard error](https://www.gigacalculator.com/calculators/standard-deviation-calculator.php) is 0.552%). This means that nearly half of the tested interventions have no impact or a negative impact."
  - S2 <https://blog.analytics-toolkit.com/2022/what-can-be-learned-from-1001-a-b-tests/> chars 13906-14050: "Of the statistically significant positive outcomes, the median lift estimate is a respectable **7.5%** whereas the mean is a whopping **15.9%**!"
  - _ledger: OBSERVED number(s) absent from verified spans: 1001, 120%, 25, 4.9%_

**C3** [DERIVED] Vendor case libraries report lifts of 6% to 123% from hand-picked winners, while unbiased collections show a near-zero median. Even industry guidance says gross profit estimates from a testing program should typically be halved to account for false winners, novelty effects and implementation errors, and that single results above 30% should be re-validated with a holdout.
  - S4 <https://www.shno.co/marketing-statistics/growth-experimentation-statistics> chars 18513-18985: "A realistic net profit estimate for an A/B testing program requires correcting for five types of exaggerated uplifts including false winners, tricked winners through sample ratio mismatch, novelty effects, primacy effects, and implementation inaccuracies, with corrections typi..."

**C4** [VERIFIED] Checking results every day and stopping at the first p<0.05 raises the false-positive rate from the nominal 5% to over 25% (Optimizely's research as cited), so one in four 'wins' under naive peeking is noise. A concrete example: one test read 97% confidence at 138 orders and fell to 82% about 30 orders later. Teams should fix the stopping rule and sample before launch, or use sequential methods built for continuous monitoring.
  - S9 <https://www.kdnuggets.com/a-b-testing-pitfalls-what-works-and-what-doesnt-with-real-data> chars 3058-3196: "Optimizely**'s research found that uncorrected peeking can raise false positives from 5% to over 25%, meaning one in four "wins" is noise."
  - S8 <https://convertibles.dev/blogs/optimization/why-ab-tests-fail> chars 8533-8653: "Probability swings hard on small samples: one of our tests read 97% at 138 orders and fell to 82% about 30 orders later."
  - S7 <https://www.linkedin.com/pulse/why-winning-ab-tests-sometimes-lose-optibasehq-pccxf> chars 2195-2251: "As more visitors enter the experiment, that gap shrinks."

**C5** [VERIFIED] Uneven traffic splits (e.g., 52/48 when 50/50 was intended) signal broken randomization or logging that can produce phantom wins, and tests with this problem often lead to wrong ship decisions. Separately, short tests capture novelty and seasonal effects, so keeping 5-10% of users on the old experience after launch shows whether the lift is real; if it vanishes, it was curiosity, not a win.
  - S9 <https://www.kdnuggets.com/a-b-testing-pitfalls-what-works-and-what-doesnt-with-real-data> chars 1177-1234: "You expect a 50/50 split, you get 52/48. Sounds harmless."
  - S9 <https://www.kdnuggets.com/a-b-testing-pitfalls-what-works-and-what-doesnt-with-real-data> chars 7502-7695: "Companies use holdout groups** to measure whether effects persist weeks or months after launch, typically keeping 5–10% of users in the pre-change experience while monitoring long-term metrics."
  - S6 <https://www.linkedin.com/pulse/hidden-cro-tracking-problem-turns-winning-tests-lost-revenue-alam-hbgcc> chars 5574-5675: "A test might show improvement because Variant B fired extra events, not because users behaved better."

**C6** [DERIVED] A conversion lift can coexist with flat profit or worse lead quality: one team celebrated an 8% conversion gain while profit stayed flat because visitors shifted to low-margin products. Blended results also hide opposite effects; a press-quote test was inconclusive overall but earned about $9K/month on desktop and lost on mobile. Judging on revenue per visitor and segment splits would have caught the first and rescued the second.
  - S8 <https://convertibles.dev/blogs/optimization/why-ab-tests-fail> chars 5243-5368: "We ran a test for a gin subscription brand adding editorial press quotes to their homepage. The blended result? Inconclusive."
  - S8 <https://convertibles.dev/blogs/optimization/why-ab-tests-fail> chars 1177-1320: "You run a test, conversion rate goes up 8%, you celebrate, you deploy. Three months later, your CFO asks why profit is flat despite the "wins.""
  - S6 <https://www.linkedin.com/pulse/hidden-cro-tracking-problem-turns-winning-tests-lost-revenue-alam-hbgcc> chars 1593-1655: "A test can increase form submissions and still reduce revenue."
  - _ledger: OBSERVED number(s) absent from verified spans: spans carry no figure_

**C7** [OBSERVED] A big lift in the test is often not the lift you get at rollout: picking the best-looking variant tends to select one that got lucky (winner's curse), and novelty, limited segment exposure and unrepresentative test conditions inflate it further. A 30% test lift that barely moves company-wide metrics is a typical pattern, so surprisingly large lifts deserve extra skepticism and confidence ranges rather than a single point estimate.
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 1809-1945: "The winner's curse is real.** - when you pick the winning variant, you're often selecting the one that got lucky during the test period."
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 874-984: "They see a 30% lift in their test, roll it out company-wide, and then watch their actual metrics barely budge."
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 2480-2529: "Being extra skeptical of surprisingly large lifts"
  - _ledger: VERIFIED needs 2 independent lineages, verified spans cover 1_

**C8** [DERIVED] Peeking at day 3 and ending the test when a winner appears is described as the biggest killer of A/B tests, because tests need time to cover weekly cycles, user learning curves and random fluctuation. Testing many metrics also guarantees false winners: with 20 metrics, one will look significant by chance, so the primary metric must be fixed before launch. Platforms differ here, since Adobe's fixed-sample frequentist mode assumes a set sample size while its Bayesian mode is described as safe to monitor continuously.
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 4393-4548: "You peek at day 3, see a winner, and end the test. Bad move. Tests need time to account for weekly patterns, user learning curves, and random fluctuations."
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 4672-4739: "Pick your primary metrics before the test starts and stick to them."
  - S13 <https://experienceleague.adobe.com/en/docs/target/using/reports/statistical-methodology/statistical-calculations> chars 8342-8504: "This makes it safe to monitor a **Bayesian** report continuously, since there is no statistical penalty for checking results before a fixed sample size is reached"

**C9** [HYPOTHESIS] A variant can win on conversions yet fail to raise revenue because of duplicate transactions, missing order values, heavier discounting, refunds and mismatched numbers across analytics, ad and backend systems. Comparing testing-platform revenue with backend revenue before scaling spend catches false wins; if the tool shows +30% revenue and backend is flat, that is a tracking investigation, not a scaling signal. This source is a consultant's promotional piece, so treat the framework as practitioner opinion.
  - S12 <https://www.linkedin.com/pulse/why-winning-ab-tests-still-lose-money-when-revenue-tracking-alam-iie9c> chars 6827-6933: "If VWO says Variant B produced 30% more revenue but backend revenue is flat, that is not a scaling signal."
  - S11 <https://www.statsig.com/perspectives/calculating-lift-ab-tests-impact> chars 5577-5696: "A checkout flow improvement might show 20% lift, but if it increases return rates by 25%, you're actually losing money."

**C10** [DERIVED] Sources on holdout/incrementality testing warn that a single lift test is a snapshot: a channel with strong lift in Q1 may perform differently in Q4, and a result taken during a seasonal peak or product launch may not replicate in a flat period. This implies a long-running holdout is the way to find out whether a launch-time gain decays, but none of the contents quantify how often it shrinks or vanishes.
  - S16 <https://www.trackingplan.com/blog/lift-testing-for-marketers-a-2026-implementation-guide-en> chars 9755-9845: "A lift result that looks strong during a seasonal peak may not replicate in a flat period."
  - S14 <https://improvado.io/blog/marketing-lift> chars 22569-22606: "One-off lift tests provide snapshots."

**C11** [OBSERVED] Relative lift is inflated when the control converts rarely: a 50% lift on a 0.2% control rate means only 0.3% in the exposed group. Judge a change by incremental conversions or revenue against cost, because percentage lift cannot be compared across studies with different baselines.
  - S14 <https://improvado.io/blog/marketing-lift> chars 6396-6530: "A 50% lift sounds impressive — but if the control group converted at 0.2%, a 50% lift means 0.3% conversion rate in the exposed group."
  - S15 <https://support.google.com/google-ads/answer/14102450?hl=en-EN> chars 5048-5241: "For example, it will be much easier to get high relative lift for a study with a very low control as each incremental conversion will have a larger impact than a study with a very high control."

**C12** [DERIVED] Over a long holdout, control users leaking into the treatment through other channels or tracking breaking mid-test can compress or corrupt the measured lift. Before concluding a gain has faded, check that the old-version group is still isolated and that measurement is unchanged.
  - S14 <https://improvado.io/blog/marketing-lift> chars 18706-18796: "Measured lift compresses toward zero because the control group received partial treatment."
  - S14 <https://improvado.io/blog/marketing-lift> chars 21015-21237: "If conversion tracking breaks mid-test (tags fire inconsistently, user IDs fragment across devices, platform APIs change schemas), your exposed and control groups see different data quality — not different campaign impact."

**C13** [OBSERVED] Fabricated urgency (resetting timers, 'only X left' on unlimited items) shows short-term lifts of about +4% to +6% that reverse within 60 days as return rates climb. A tactic that lifts same-day conversion 15% but raises returns 20% is a net loss, so a first-test win does not prove the tactic works.
  - S22 <https://conversion.studio/blog/urgency-scarcity-marketing> chars 3982-4156: "Manufactured urgency — fake timers that reset, invented "limited" labels on unlimited products — showed short-term lifts that reversed within 60 days as return rates climbed."
  - S22 <https://conversion.studio/blog/urgency-scarcity-marketing> chars 15581-15672: "A tactic that lifts same-day conversions by 15% but increases returns by 20% is a net loss."

**C14** [OBSERVED] Baymard's 2024 benchmark is reported to show pages with one well-placed scarcity cue outperforming pages with three or more stacked urgency signals by 23%. Separately, 37% of shoppers reportedly abandoned a cart because aggressive urgency made them distrust the seller. Piling on every recommended tactic can reduce completed purchases.
  - S22 <https://conversion.studio/blog/urgency-scarcity-marketing> chars 11664-11829: "Pages with one well-placed scarcity cue outperform pages with three or more stacked urgency signals by 23%, according to Baymard's 2024 checkout usability benchmark."
  - S22 <https://conversion.studio/blog/urgency-scarcity-marketing> chars 8766-8941: "Research from the Baymard Institute (2024) found that 37% of shoppers reported abandoning a cart specifically because aggressive urgency tactics made them distrust the seller."

**C15** [DERIVED] The most candid source says urgency evidence is directional rather than precise, since most conversion data comes from case studies rather than controlled trials. The quoted lifts (22%, 19%, 11%, 17%) are single-brand anecdotes with no replication. Treat them as unproven and run your own A/B test, tracking refunds and unsubscribes, before rolling out.
  - S19 <https://ecomhint.com/blog/fomo-marketing-ecommerce> chars 2493-2767: "The evidence is directional rather than precise, as most conversion data comes from case studies rather than controlled trials, but the pattern is consistent across case studies and surveys, though **effect sizes vary widely by offer quality, audience, and implementation**."
  - S18 <https://wallid.co/blog/tpost/usk6isd5c1-conversion-psychology-in-e-commerce-5-tr> chars 2439-2532: "A skincare DTC brand added a “Top Rated” badge to 3 products and saw conversions jump by 17%."

**C16** [DERIVED] Collapsing checkout into one page often removes the address confirmation, order review and separate payment steps that reassure first-time buyers of an unfamiliar merchant, so a 'simpler' flow can lower completion. The relationship between steps and conversion is curved with an optimum that varies by product, price point, customer segment and device, not a straight line toward fewer steps.
  - S25 <https://atticusli.com/blog/posts/checkout-flow-paradox-fewer-steps-more-conversions/> chars 270-581: "The relationship between checkout complexity and conversion rate is not linear. It is curvilinear, with an optimal point that depends on factors most optimization teams never measure: the buyer's need for cognitive scaffolding, their trust calibration process, and the psycholo..."
  - S25 <https://atticusli.com/blog/posts/checkout-flow-paradox-fewer-steps-more-conversions/> chars 12430-12572: "A more sophisticated optimization framework evaluates each checkout element not by whether it adds friction but by whether it adds confidence."

**C17** [DERIVED] Funnels show where people leave but not why, and a large share of abandonment comes from technical failures (buttons that do nothing, failed submissions, script conflicts) and unclear validation rather than from the offer. Across more than 9 billion sessions in 2025, rage clicks rose 56% year over year, exit rates after any error rose 40% and bounce rates climbed 64%, so broken flows are a measurable revenue leak that should be fixed before any design or messaging test.
  - S26 <https://www.fullstory.com/blog/checkout-friction/> chars 397-498: "Across more than 9 billion user sessions analyzed in 2025, the signals are clear for retail products:"
  - S24 <https://clarity.microsoft.com/blog/why-checkouts-and-forms-fail/> chars 5308-5368: "The highest priority is always restoring core functionality."
  - S24 <https://clarity.microsoft.com/blog/why-checkouts-and-forms-fail/> chars 3171-3237: "Funnels can show where users drop off, but they don’t explain why."
  - _ledger: OBSERVED number(s) absent from verified spans: 40%, 56%, 64%_

**C18** [DERIVED] Forcing registration before purchase triggers resistance, and about 35% of shoppers abandon when made to register, while offering account creation after the order is placed turns it into a convenience. A checkout that feels too effortless can also reduce confidence in payment security, so verification and confirmation steps are worth keeping while redundant fields and page loads are removed.
  - S23 <https://www.omniconvert.com/blog/ecommerce-checkout-optimization/> chars 20721-20918: "Yes, offering guest checkout typically increases conversions because forced account creation is one of the most common reasons shoppers abandon, with about 35 percent leaving when made to register."
  - S25 <https://atticusli.com/blog/posts/checkout-flow-paradox-fewer-steps-more-conversions/> chars 10229-10309: "Protective friction increases trust. Obstructive friction increases frustration."
