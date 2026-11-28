# Trust Signals, Social Proof, Scarcity and Urgency in Online Purchase and Booking: Evidence, Dark-Pattern Boundaries and Regulation

## 0. Read this first: how strong is the evidence base?

Each claim carries its tags as `[EPISTEMIC][SOURCE-QUALITY]`, as delivered by the research.

- **The peer-reviewed share is thin.** Most learnings rest on vendor pages (S1), practitioner guides (S4, S13), secondary summaries by one author (S17), a research-center report (S19), and regulator or press descriptions (S6-S9). I found **no directly cited peer-reviewed field experiment** on scarcity or urgency in e-commerce or booking in this evidence set.
- **Your request is only partly covered.** Nothing gathered addresses the **EU DSA**, **FTC** or **CNMC**. There are also no WCAG or accessibility standards, and no booking-specific datasets (hotels, airlines). Section 6 lists these gaps and does not paper over them.
- **Several figures come from observational or secondary sources.** I flag each one in place.

---

## 1. Scarcity and urgency cues

### 1.1 Do they work, and what is the real payoff?

| Claim | Tag | Source and type | Measured / vendor / opinion |
|---|---|---|---|
| A scarcity badge can lift add-to-cart by 12% while net revenue stays flat, because it pulls forward purchases or shifts buyers to lower-order-value products. | `[OBSERVED][HIGH]` | S1 (vendor framework page) | Vendor-asserted example, not a published study. No sample size reported. |
| Revenue per visitor or margin per session should be the primary metric, with refund rate and support tickets as guardrails. | `[OBSERVED][HIGH]` | S1 | Vendor recommendation (opinion). |
| Urgency pushes shoppers from deliberate evaluation to mental-shortcut buying. After arousal fades, they feel dissonance and reverse the purchase (cancellations, returns, removed items), so gross conversion overstates the benefit. | `[DERIVED][HIGH]` | S5 (persuasion-knowledge and dual-process theory) | Mechanism from theory. No measured return-rate figure, and the net-revenue conclusion is an inference. |
| A claimed 2-3x conversion lift from scarcity cues exists in industry commentary. | `[DERIVED][LOW]` | S10 | Weak industry-analysis claim, no named study. **Do not rely on it.** |

**Reading:** the add-to-cart lift is real in practice, but it may be a timing shift and not incremental revenue. This is a testable hypothesis, not a settled finding. The only quantified example is vendor-asserted.

### 1.2 Backfire, fatigue and targeting

- `[DERIVED][HIGH]` (S4, S5): Heavy or simultaneous cues raise cognitive strain, push some shoppers to abandon the cart, and cause "urgency fatigue" that makes the tactic inert. Buyers who would pay full price gain nothing from a countdown, so showing it to them gives away margin. S4 advises targeting only hesitating visitors. Neither source measures targeted versus blanket use, so this is an **untested recommendation**.
- `[VERIFIED][HIGH]` (S3, S4, S5): Shoppers test timers by reloading or returning later. When a clock resets or a stock claim proves false, they feel suspicion and anger, and the distrust carries to future promotions.
  - **Measured:** a Which? UK survey of **2,053 people** found that more than half of those who had seen countdowns or low-stock warnings had little or no trust in them. Yet **seven in 10** of those who saw stock warnings said the warnings influenced purchases.
  - The same source documents resetting Shein and Amazon countdowns.
  - The survey measures self-reported attitudes, not behavior. The "trust is lost" mechanism comes from S4 (practitioner) and S5 (theory).
  - The gap between low trust and admitted influence is worth noting. Cues can work even on people who distrust them.

### 1.3 Fabricated versus real cues

- `[HYPOTHESIS][HIGH]` (S1): Fabricated scarcity and synthetic social proof win short-term but lose long-term (lower repeat purchase, higher refunds, EU Omnibus Directive disclosure exposure). Real, verifiable cues reinforce trust, for example "last 12 units of a limited run" or "order within 2 hours for Friday delivery". This is a vendor/practitioner claim with **no quantified effect size**, so the magnitude is unknown. It is plausible but not demonstrated.

---

## 2. Social proof, reviews and trust signals

All figures in this section come from the Medill Spiegel Research Center (S19). They are observational data from one research center, and I could not verify sample sizes or dates from the learnings. Treat them as observed associations, not causal estimates.

| Finding | Tag | Notes |
|---|---|---|
| A product with five reviews is **270% more likely to be purchased** than one with none. Marginal benefit drops rapidly after the first five. | `[OBSERVED][MEDIUM]` | Implication: spend review-collection effort on products with few reviews. |
| Purchase likelihood **peaks at ratings of 4.0-4.7** and declines toward 5.0, because perfection reads as too good to be true. | `[DERIVED][MEDIUM]` | The "negative reviews add credibility" interpretation is inference. Suppressing or gating negatives may lower conversion. |
| Displaying reviews lifted conversion **190%** for lower-priced products and **380%** for higher-priced ones. | `[OBSERVED][MEDIUM]` | Observational. It does not quantify how much of the effect survives after removing fake reviews. |
| Verified buyers rate more positively than anonymous reviewers, and a **verified-buyer badge** was associated with a **15%** better chance of purchase. | `[OBSERVED][MEDIUM]` | A pooled average is skewed by who chooses to review. |

**Caution on the 270% and 380% figures:** these are large associations from observational data. Review presence is confounded with product popularity, so I would not read them as the causal effect of adding reviews. This caveat is my own methodological observation, not a finding from the source.

### 2.1 Social proof: a failed replication

- `[DERIVED][MEDIUM]` (S17, S18): One practitioner review rates manufactured scarcity and reciprocity outside the lab as "wobblier" than Cialdini's reputation implies. It notes that the **Goldstein hotel-towel social-proof result was not reproduced by Bohner & Schlüter (2014)**.
  - Social proof in specific contexts is still rated as having strong evidence.
  - The "limited edition" source (S18) only asserts that scarcity drives urgency, citing older theory with no replication data. It offers no counter-evidence.
  - This rests on **a single practitioner's judgment** and gives no effect sizes. The towel failure is relevant to hospitality and booking, but I have only the secondary report of it.

---

## 3. Findings that failed to replicate or shrank

| Effect | Result | Tag | Source and caveat |
|---|---|---|---|
| **Decoy effect** | Largely disappears or reverses outside abstract two-attribute lab tasks: Frederick 2014 (38 replications with realistic stimuli) and Yang & Lynn 2014 (91 experiments). | `[OBSERVED][MEDIUM]` | S17, secondary summary by one author. |
| **"Because" compliance (Langer)** | 93% compliance applied only to small requests and fell to about 24% for large ones. | `[OBSERVED][MEDIUM]` | S17. Unlikely to lift high-value purchases. |
| **Money priming** | Nine preregistered replications (n>1,800) were all null. The preregistered meta-analytic subset gave g=0.01. | `[VERIFIED][MEDIUM]` | S16 and S17 independently, citing Rohrer and colleagues. |
| **Watching-eyes** | Meta-analyses of 50+ studies found no overall generosity boost. | `[VERIFIED][MEDIUM]` | S17. |
| **Goldstein hotel-towel social proof** | Not reproduced by Bohner & Schlüter (2014). | `[DERIVED][MEDIUM]` | S17. See section 2.1. |
| **Default effect (survived)** | Held at d=0.68 in a meta-analysis. | `[VERIFIED][MEDIUM]` | S17. |

**Interpretation** (`[DERIVED][MEDIUM]`): persuasion levers that change choice structure (defaults) are a safer bet than psychological triggers (priming, watching eyes, decoys). None of these replication failures tests scarcity timers or review badges directly. They support caution about generalizing lab effects, but they are **not evidence that scarcity or urgency cues fail in the field**.

### 3.1 Why behavioral wins fail to replicate in practice

`[DERIVED][HIGH]` (S1): Detecting a 10% relative lift on a 2.5% baseline conversion rate at 95% confidence needs roughly **30,000 visitors per variant**, or 2-4 weeks for stores in the €1-15M band. Below about 10,000 sessions a month on the tested page, the source advises testing larger levers (pricing, checkout friction). Stopping early on a hot result is named as the most common reason behavioral wins fail to replicate. The figure is vendor-stated. I have not recomputed it, and the stated assumptions (power level, one- versus two-sided test) were not given.

---

## 4. Where persuasion ends and deception begins

The research supports an operational line, mostly from regulator reasoning:

1. **Accuracy, not mere presence, is the test.**
   - `[VERIFIED][MEDIUM]` (S6 CMA, S8 Dutch ACM, S9 Canada Competition Bureau): all three single out the same failure patterns. These are timers that reset or expire while the offer stays live, and stock or viewer claims that do not track real availability.
   - The ACM reviewed **thousands of webshops** and found **dozens** where items stayed available after the clock ran out or a new identical timer started. These are regulator-reported counts, not peer-reviewed.
   - Timers and scarcity cues are **not banned in themselves**, only inaccurate ones.
2. **True data is necessary but not sufficient.**
   - `[DERIVED][MEDIUM]` (S6): the UK CMA's **29 March 2023** letter treats urgency claims as likely unlawful under CPUT if they create a false impression that the shopper must act fast, even when the underlying fact is true. Examples are a comparable offer returning after the promotion, or accurate "others viewing" claims that imply scarcity.
   - A qualification elsewhere on the page is unlikely to cure a misleading headline impression.
   - This is a secondary description of the letter, and I did not see the letter itself.
3. **Persuasion-knowledge theory supplies the behavioral rationale.** `[DERIVED][HIGH]` (S5): once shoppers detect manipulation, they respond with suspicion, reactance and lost brand trust. This is theory, not a measured effect size.

**Practical test** (my synthesis, `[DERIVED]`): a cue is persuasion if it reflects a live, verifiable fact and does not mislead about the need to hurry. It becomes a dark pattern if it is fabricated, resets, or is accurate but framed to imply a pressure that does not exist.

---

## 5. Regulatory exposure

| Jurisdiction | What the evidence shows | Tag | Source |
|---|---|---|---|
| **UK (CMA)** | March 2023 letter: urgency claims likely unlawful under CPUT when they mislead, even if true. | `[DERIVED][MEDIUM]` | S6 |
| **UK (courts)** | A **May 2026 High Court ruling** reportedly confirmed that Emma Sleep's countdown timers and "high demand" messages broke consumer law. **Unverified; I have only a press report and no judgment text.** | `[DERIVED][MEDIUM]` | S7 |
| **Netherlands (ACM)** | Reviewed thousands of webshops, found dozens with expired or re-started timers, and warns of fines for non-compliance. | `[VERIFIED][MEDIUM]` | S8 |
| **Canada (Competition Bureau)** | Penalties for deceptive marketing can include significant monetary penalties, restitution, prohibition orders and even imprisonment, depending on civil or criminal provisions. | `[DERIVED][MEDIUM]` | S9 |
| **EU (Omnibus Directive)** | Mentioned only as a disclosure exposure for fabricated scarcity and social proof. | `[HYPOTHESIS][HIGH]` | S1 (vendor) |

**Trade-off** (`[DERIVED][MEDIUM]`): the enforcement downside (fines, restitution, bans, possible jail in Canada, court rulings in the UK) weighs against the unsourced "2-3x lift" claim. The weighing is inferred, since no source quantifies the expected cost against the expected lift.

**Refund-rate caution** (`[DERIVED][LOW]`, S13): one operator guide reports that cutting refund rate by making returns harder drops customer lifetime value **15-25% within 6 months** and raises chargebacks and negative reviews. A falling refund rate with flat or falling repeat purchase is the signature of this damage. By extension, removing deceptive urgency only counts as a win if repeat purchase holds up. It is a single benchmark guide, not a study of urgency-message removal, and the extension is my inference.

---

## 6. Gaps: what I could not source

| Requested | Status |
|---|---|
| **EU DSA** classification of dark patterns | **Not covered** by the gathered research. |
| **FTC** (dark-pattern reports, fake-review rules, enforcement) | **Not covered.** |
| **CNMC** (Spain) | **Not covered.** Of the requested regulators, only the UK CMA, Dutch ACM and Canadian Bureau appear, and none of those were requested. |
| **WCAG or accessibility standards** and their interaction with timers | **Not covered.** I can say from background knowledge that WCAG 2.2.1 (Timing Adjustable) concerns time limits, but that is `[UNVERIFIED]` here and was not researched. |
| **Booking/travel** field data (hotel "only 1 room left", etc.) | **None.** The towel replication is the only hospitality-adjacent item. |
| **Peer-reviewed field experiments** on e-commerce scarcity, urgency, review manipulation | **None directly cited.** |
| **Sample sizes and dates** for Spiegel (S19) figures | **Not given.** |
| Effect sizes for fabricated versus real cues, repeat purchase and refund impacts | **None measured.** |

**Suggested next steps** (proactive, not yet done):
1. Retrieve the primary texts for DSA Art. 25 and Recital 67, the FTC's dark-patterns staff report and fake-reviews rule, the CNMC's consumer-protection guidance, and the Omnibus Directive's blacklisted practices.
2. Search for peer-reviewed work on the Mathur et al. dark-pattern crawl (2019, pre-2020 window) and later replications, plus the EU Commission's 2022 dark-pattern study. I know of these only from background knowledge, so treat them as `[UNVERIFIED]` leads.
3. Run a **holdout test with revenue per visitor and a refund/repeat guardrail** on your own traffic, since the available public evidence cannot settle the incremental value of scarcity cues.

---

## 7. Bottom line

- **Well supported by regulator practice:** inaccurate timers and stock or viewer claims are treated as misleading across at least three jurisdictions (`[VERIFIED][MEDIUM]`).
- **Plausible but weakly sourced:** scarcity gains are partly pulled-forward revenue, and fake cues cost repeat purchase (`[DERIVED]`/`[HYPOTHESIS]`, vendor and theory sources).
- **Observationally supported:** a handful of reviews, ratings of 4.0-4.7, and verified-buyer badges correlate with purchase (`[OBSERVED][MEDIUM]`, one research center).
- **Not established:** the size of causal field effects of scarcity and urgency, and how DSA, FTC and CNMC classify them. These are the central gaps.

## Contradicciones detectadas (2)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [1] afirma: Fabricated scarcity wins short-term but loses long-term, and real verifiable scarcity cues reinforce trust, implying genuine scarcity messaging works as a trust-building lever. · Fuente [11] afirma: Manufactured scarcity outside the lab is a wobbly, unproven conversion lever that should not be budgeted as reliable and should be treated as unproven until tested.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Learning 1 claims fabricated scarcity does win in the short term while 11 says manufactured scarcity is unreliable; this partly depends on whether the scarcity is fake or real and on lab versus field evidence, but the sources do not settle whether fabricated scarcity actually lifts conversion at all.

**CONTRADICCIÓN** — Fuente [8] afirma: Scarcity cues are attributed a claimed 2-3x conversion lift (from a weak industry source) that enforcement risk is weighed against. · Fuente [11] afirma: Manufactured scarcity is an unproven, wobbly lever with weak replication support.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The 2-3x lift is an unnamed industry-analysis claim while 11 rests on a practitioner's review of replication evidence; the sources cannot establish which magnitude, if any, applies, so test on your own traffic.

## Sources

- <https://www.metricuno.com/behavioral-experimentation>
- <https://arxiv.org/pdf/2212.11366>
- <https://www.which.co.uk/news/article/pressure-selling-tactics-exposed-aUtda4y5wyhq>
- <https://www.growthsuite.net/questions/how-do-timers-influence-buying-decisions>
- <https://research.mental-momentum.ai/r/psychology-urgency-cues-e-commerce-rates-a4269d>
- <https://www.twobirds.com/en/insights/2023/uk/taking-the-pressure-off>
- <https://megbrunson.com/countdown-timers/>
- <https://folloagency.com/insights/news/ethical-and-effective-strategies-after-countdown-timer-ban>
- <https://competition-bureau.canada.ca/en/deceptive-marketing-practices/types-deceptive-marketing-practices/fake-urgency-cues>
- <https://answergenius.net/smart-shopping/avoiding-pitfalls/urgency-that-isnt-real-decoding-countdown-timers-and-limited-stock-claims/>
- <https://www.clickpost.ai/en-us/blog/self-service-returns-customer-lifetime-value-repeat-purchases>
- <https://www.makemyreceipt.com/reports/retail-returns-statistics>
- <https://www.finsi.ai/blog/refund-rate-ecommerce-guide-2026/>
- <https://worldmetrics.org/retail-returns-statistics/>
- <https://institute.bankofamerica.com/content/dam/economic-insights/retail-returns.pdf>
- <https://www.bps.org.uk/research-digest/ten-famous-psychology-findings-have-been-difficult-replicate>
- <https://atticusli.com/replication-crisis/>
- <https://simplyputpsych.co.uk/monday-musings-1/the-psychology-of-limited-edition-scarcity-exclusivity-and-consumer-behaviour>
- <https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales/>

## Run metadata

- **Prompt:** What does peer-reviewed research show about how trust signals, social proof, reviews, scarcity and urgency cues affect online purchase and booking decisions? Where does the evidence place the line between persuasion and dark patterns, and what do regulators (EU DSA, FTC, CNMC) classify as deceptive? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 282.0 s
- **Errors during run:** 20
- **Started at:** 2026-11-12T02:41:47Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 2 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×3, B_ACADEMIC×3, C_PRACTITIONER×1, UNKNOWN×12 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 4, VERIFIED 3, DERIVED 8, HYPOTHESIS 1 · 6 label(s) demoted by the evidence gates
- **E4 contradictions:** 2 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 2 source(s), families A_MEASURED, B_ACADEMIC — _What do field experiments and large-scale A/B tests with real purchases or bookings actual_
- `THIN` / HIGH [MECHANISM] — 3 source(s), families A_MEASURED, UNKNOWN — _Why do shoppers who buy under a countdown timer or a low-stock warning end up regretting t_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _At what point do countdown timers, low-stock messages, 'others are viewing' notices and fi_
- `UNCLASSIFIED` / LOW [COUNTEREXAMPLE] — 5 source(s), families UNKNOWN — _What happened to repeat purchase rate, refund rate and customer lifetime value in stores t_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 3 source(s), families B_ACADEMIC, UNKNOWN — _Which well-known findings about the power of reviews, scarcity and social proof on buying _
- `THIN` / MEDIUM [EVIDENCE] — 1 source(s), families B_ACADEMIC — _What measured results exist from randomized field experiments or large-sample studies on h_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S016073832...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0160738325001860: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.convert.com/blog/a-b-testing/experimentation-in-...': page-fetch: https://www.convert.com/blog/a-b-testing/experimentation-in-tourism/: HTTP Error 403: Forbidden`
- `fetch_page 'https://hdsr.mitpress.mit.edu/pub/aj31wj81...': page-fetch: https://hdsr.mitpress.mit.edu/pub/aj31wj81: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 10%, 10000, 15, 2.5%, 30000, 95%`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.growthsuite.net/questions/do-returning-customers...': page-fetch: https://www.growthsuite.net/questions/do-returning-customers-trust-timers-less: HTTP Error 410: Gone`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S266678432...': page-fetch: https://www.sciencedirect.com/science/article/pii/S2666784323000463: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted DERIVED -> HYPOTHESIS: ledger: no quote verified in any snapshot`
- `fetch_page 'https://www.researchgate.net/publication/380530016_Decoding_...': page-fetch: https://www.researchgate.net/publication/380530016_Decoding_Social_Proof_In_Consumer_Psychology: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S002243592...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0022435922000434: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S016781162...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0167811624000806: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S096969891...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0969698919304011: HTTP Error 403: Forbidden`
- `fetch_page 'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4565563...': page-fetch: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4565563: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/338413700_eWOM_anat...': page-fetch: https://www.researchgate.net/publication/338413700_eWOM_anatomy_of_online_product_reviews_interaction_effects_of_review_number_valence_and_star_ratings_on_perceived_credibility: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 17 (rate 0.944)
- **Quotes:** 35 offered, 1 rejected (not verbatim / unknown source / length)
- **Sources:** 19 snapshots in 19 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 2
- **Sources with instruction-like text (treated as data):** 0

**C1** [OBSERVED] A scarcity badge can lift add-to-cart by 12% while net revenue stays flat, because it pulls forward purchases that would have happened anyway or shifts buyers to lower-order-value products. Declaring revenue per visitor or margin per session as the primary metric, with refund rate and support tickets as guardrails, prevents shipping a cue that looks like a win but adds nothing.
  - S1 <https://www.metricuno.com/behavioral-experimentation> chars 4543-4709: "A scarcity badge can lift ATC 12% while net revenue stays flat because it pulls forward purchases that would have happened anyway, or shifts buyers to lower-AOV SKUs."

**C2** [HYPOTHESIS] Fabricated scarcity and synthetic social proof are reported to win short-term but lose long-term: repeat-purchase rate drops, refund rates rise, and EU Omnibus Directive disclosure exposure appears. Real, verifiable cues (last 12 units of a limited run, order within 2 hours for Friday delivery) are described as reinforcing trust instead. This is a practitioner claim without quantified effect sizes, so treat the magnitude as unknown.
  - S1 <https://www.metricuno.com/behavioral-experimentation> chars 3982-4140: "Fabricated scarcity ("Only 2 left!" when stock is 400) and synthetic social proof (recent-purchase popups that aren't real) win short-term and lose long-term."

**C3** [DERIVED] Detecting a 10% relative lift on a 2.5% baseline conversion rate at 95% confidence needs roughly 30,000 visitors per variant, which is 2 to 4 weeks for stores in the €1-15M band. Below about 10,000 sessions a month on the tested page, the source advises testing larger interventions such as pricing or checkout friction. Stopping early on a hot result is named as the most common reason behavioral wins fail to replicate.
  - S1 <https://www.metricuno.com/behavioral-experimentation> chars 6556-6654: "Stopping early on a hot result is the single most common reason behavioral wins fail to replicate."
  - _ledger: OBSERVED number(s) absent from verified spans: 10%, 10000, 15, 2.5%, 30000, 95%_

**C4** [DERIVED] Urgency cues push shoppers from deliberate evaluation to mental-shortcut buying; once the arousal fades after checkout they re-evaluate, feel dissonance, and undo the purchase through cancellations, returns or removing items. Gross conversion gains can therefore overstate the benefit, because net revenue is eroded by return costs, especially among emotionally reactive shoppers.
  - S5 <https://research.mental-momentum.ai/r/psychology-urgency-cues-e-commerce-rates-a4269d> chars 11255-11448: "As the physiological arousal of the shopping environment subsides post-checkout, consumers re-engage their systematic processing pathways, allowing for a rational review of the transaction 137."
  - S5 <https://research.mental-momentum.ai/r/psychology-urgency-cues-e-commerce-rates-a4269d> chars 12145-12341: "Therefore, while scarcity appeals may inflate gross transaction metrics, net revenue is often severely impacted by the logistical and financial costs associated with these corrective returns 3538."

**C5** [VERIFIED] Shoppers test timers by reloading or returning later; when a clock resets or stock claim proves false, they feel suspicion and anger rather than urgency, and the distrust carries to future promotions. In a UK survey of 2,053 people, more than half of those who had seen countdowns or low-stock warnings had little or no trust in them, even though seven in 10 of those who saw stock warnings said they influenced purchases.
  - S4 <https://www.growthsuite.net/questions/how-do-timers-influence-buying-decisions> chars 2126-2272: "If the countdown restarts, they learn the deadline is theatre, and the lesson sticks: every future timer from your store becomes background noise."
  - S5 <https://research.mental-momentum.ai/r/psychology-urgency-cues-e-commerce-rates-a4269d> chars 19992-20126: "Rather than experiencing arousal and processing fluency, the consumer experiences suspicion, psychological reactance, and anger 61055."
  - S3 <https://www.which.co.uk/news/article/pressure-selling-tactics-exposed-aUtda4y5wyhq> chars 3809-4049: "Our survey found about four in 10 shoppers had seen a low-stock warning and a whopping seven in 10 of them said they influenced their purchasing decisions. But again, more than half of those who had seen them had little or no trust in them."

**C6** [DERIVED] Heavy or simultaneous cues degrade the shopper's processing, push some to abandon the cart, and cause fatigue that makes the tactic inert. Buyers who would pay full price gain nothing from a countdown, so showing it to them gives away margin.
  - S4 <https://www.growthsuite.net/questions/how-do-timers-influence-buying-decisions> chars 4834-4926: "No. Buyers who would pay full price gain nothing from a countdown, and you give away margin."
  - S5 <https://research.mental-momentum.ai/r/psychology-urgency-cues-e-commerce-rates-a4269d> chars 3936-4097: "However, if urgency cues contradict other on-page information, or if multiple scarcity signals compete for attention simultaneously, processing fluency degrades."

**C7** [DERIVED] The UK CMA's March 2023 letter treats urgency claims as likely unlawful under CPUT even when the underlying fact is true, if the shopper gets the false impression they must act fast (for example when a comparable offer returns after the promotion, or 'others viewing' claims are accurate but imply scarcity). A qualification elsewhere on the page does not cure a misleading headline claim. Truthfulness of the data is therefore necessary but not sufficient for compliance.
  - S6 <https://www.twobirds.com/en/insights/2023/uk/taking-the-pressure-off> chars 3115-3361: "Whilst the information may be true, the claims create a misleading impression that they refer to recent sales figure/current demand. A qualification somewhere else on the page is unlikely to remedy the misleading impression of the headline claim."
  - S6 <https://www.twobirds.com/en/insights/2023/uk/taking-the-pressure-off> chars 2509-2650: "These claims create the impression there is a lot of consumer interest in the product, meaning a consumer should act quickly to not miss out."

**C8** [VERIFIED] Canada's Competition Bureau, the Dutch ACM and the UK CMA all single out the same failure patterns: timers that reset or expire while the offer stays live, and stock or viewer claims that do not track real availability. The Dutch ACM reviewed thousands of webshops and found dozens where items stayed available after the clock ran out or a new identical timer started. Timers and scarcity cues are not banned in themselves, only inaccurate ones.
  - S9 <https://competition-bureau.canada.ca/en/deceptive-marketing-practices/types-deceptive-marketing-practices/fake-urgency-cues> chars 2970-3075: "Ensure that countdown timers do not run out or automatically reset while the sale price remains in place."
  - S8 <https://folloagency.com/insights/news/ethical-and-effective-strategies-after-countdown-timer-ban> chars 659-738: "The use of timers is not prohibited in itself - but the timer must be accurate."
  - S6 <https://www.twobirds.com/en/insights/2023/uk/taking-the-pressure-off> chars 2788-2901: "The claim does not match the live data gathered by the trader, making consumer interest appear higher than it is."

**C9** [DERIVED] Canada's Competition Act penalties for deceptive marketing can include significant monetary penalties, restitution, prohibition orders and even imprisonment, depending on whether civil or criminal provisions apply. A May 2026 UK High Court ruling reportedly confirmed that Emma Sleep's countdown timers and 'high demand' messages broke consumer law, and the Dutch ACM warns of fines for non-compliance. This weighs against the claimed 2-3x conversion lift from scarcity cues, which comes from a weak industry-analysis claim.
  - S9 <https://competition-bureau.canada.ca/en/deceptive-marketing-practices/types-deceptive-marketing-practices/fake-urgency-cues> chars 3495-3599: "They can include significant monetary penalties, restitution, prohibition orders, and even imprisonment."
  - S7 <https://megbrunson.com/countdown-timers/> chars 11969-12098: "In the UK, the High Court confirmed in May 2026 that Emma Sleep's countdown timers and “high demand” messages broke consumer law."
  - S8 <https://folloagency.com/insights/news/ethical-and-effective-strategies-after-countdown-timer-ban> chars 3949-4035: "Webshops that do not comply with this ban may face fines and other legal consequences."

**C10** [DERIVED] One operator guide reports that cutting refund rate by making returns harder (shorter windows, more friction) typically drops customer lifetime value 15-25% within 6 months and raises chargebacks and negative reviews. It also says a falling refund rate with flat or falling repeat purchase rate is the signature of this damage. By extension, removing deceptive urgency messaging only counts as a win if repeat purchase holds up alongside lower refunds.
  - S13 <https://www.finsi.ai/blog/refund-rate-ecommerce-guide-2026/> chars 4882-5006: "Operators who optimize refund rate by making returns hard typically see customer lifetime value drop 15-25% within 6 months."
  - S13 <https://www.finsi.ai/blog/refund-rate-ecommerce-guide-2026/> chars 10021-10224: "The inverse signal matters too: if refund rate is declining but repeat purchase rate is flat or declining, you may be optimizing refund rate by making returns harder, which is destroying long-term value."

**C11** [DERIVED] A benchmark guide claims a 5-point rise in refund rate over 2-3 months typically predicts a 10-15% decline in repeat purchase rate 4-6 weeks later, and that customers who refund repurchase 40-60% less. It also names marketing copy that overstates capability as a distinct cause of refunds, separable by comparing refund reasons for buyers who saw detailed product content against those who did not. Pressure-driven impulse buys fit this expectation-mismatch pattern, so removing them could lower refunds, but that link is inferred rather than shown.
  - S13 <https://www.finsi.ai/blog/refund-rate-ecommerce-guide-2026/> chars 9376-9502: "A 5-point increase in refund rate over 2-3 months typically predicts a 10-15% decline in repeat purchase rate 4-6 weeks later."
  - S13 <https://www.finsi.ai/blog/refund-rate-ecommerce-guide-2026/> chars 7647-7781: "Customers who refund have 40-60% lower repeat purchase rate than customers who keep orders, even if the refund was processed smoothly."

**C12** [HYPOTHESIS] None of the retrieved material measures what happened to repeat purchase, refunds or lifetime value after stores removed fake urgency or scarcity messages following a regulator warning or court ruling. The sources cover returns experience, refund benchmarks and return fraud only, so any claimed effect of removal on these metrics is unsupported here. A holdout test of honest versus pressure messaging, tracking refund and repeat rates by cohort, is the way to get a real answer.
  - _no verified quote_
  - _ledger: no quote verified in any snapshot_

**C13** [OBSERVED] The decoy effect largely disappears or reverses outside abstract two-attribute lab tasks: Frederick 2014 (38 replications with realistic stimuli) and Yang & Lynn 2014 (91 experiments) found this. Langer's 93% 'because' compliance applied only to small requests and fell to about 24% for large ones, so a decoy or reason-giving line is unlikely to lift high-value purchases.
  - S17 <https://atticusli.com/replication-crisis/> chars 12952-13139: "Frederick 2014 (38 replications with realistic stimuli) and Yang & Lynn 2014 (91 experiments) showed the effect mostly disappears or reverses outside abstract two-attribute lab paradigms."
  - S17 <https://atticusli.com/replication-crisis/> chars 12664-12813: "The 93% placebic-reason result was specific to SMALL requests; the same paper’s large-request condition showed placebic compliance collapses to ~24%."

**C14** [DERIVED] One practitioner review rates manufactured scarcity and reciprocity outside the lab as wobblier than Cialdini's reputation implies, and notes that the Goldstein hotel-towel social-proof result was not reproduced by Bohner & Schlüter 2014. Social proof in specific contexts is still rated as having strong evidence. The 'limited edition' source simply asserts that scarcity drives urgency, citing only older theory with no replication data, so it offers no counter-evidence.
  - S17 <https://atticusli.com/replication-crisis/> chars 15813-16040: "Three pillars (authority, social proof in specific contexts, door-in-the-face) have strong evidence; three (foot-in-the-door, reciprocity outside lab, manufactured scarcity) are wobblier than the framework’s reputation implies."
  - S17 <https://atticusli.com/replication-crisis/> chars 16041-16122: "Bohner & Schlüter 2014 did not reproduce the famous Goldstein hotel-towel result."
  - S18 <https://simplyputpsych.co.uk/monday-musings-1/the-psychology-of-limited-edition-scarcity-exclusivity-and-consumer-behaviour> chars 564-717: "According to psychologist Robert Cialdini (2009), scarcity fundamentally triggers human urgency and motivates action due to a fear of missing out (FOMO)."

**C15** [VERIFIED] Priming-style effects collapsed under larger tests: money priming nine preregistered replications (n>1,800) were all null and the preregistered meta-analytic subset gave g=0.01, while watching-eyes meta-analyses of 50+ studies found no overall generosity boost. By contrast, the default effect held at d=0.68 in a meta-analysis, so persuasion levers that change the choice structure are a safer bet than psychological triggers.
  - S17 <https://atticusli.com/replication-crisis/> chars 12095-12218: "Rohrer 2015 nine preregistered replications (n > 1,800) all null. Lodder 2019 meta-analysis preregistered subset: g = 0.01."
  - S16 <https://www.bps.org.uk/research-digest/ten-famous-psychology-findings-have-been-difficult-replicate> chars 16593-16806: "Furthermore, this year, two meta-analyses combined the data from over 50 studies involving collectively tens of thousands of participants and found no evidence overall that watching eyes boost people's generosity."
  - S17 <https://atticusli.com/replication-crisis/> chars 18473-18514: "Jachimowicz 2019 meta-analysis: d = 0.68."

**C16** [OBSERVED] Medill Spiegel Research Center found a product with five reviews is 270% more likely to be purchased than one with none, but the marginal benefit of additional reviews diminishes rapidly after the first five. Getting every product to a handful of reviews pays off far more than pushing already-reviewed products toward high counts.
  - S19 <https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales/> chars 1918-2213: "The purchase likelihood for a product with five reviews is 270% greater than the purchase likelihood of a product with no reviews. But having more reviews isn’t necessarily better, after a point. The marginal benefit of additional reviews begins diminishing rapidly after the f..."

**C17** [DERIVED] Across product categories, purchase likelihood typically peaks at ratings of 4.0 to 4.7 and declines as ratings approach 5.0, because shoppers read perfection as too good to be true. Negative reviews are reported to add credibility, so removing or gating them may lower conversion rather than raise it.
  - S19 <https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales/> chars 2652-2816: "Across product categories, we found that purchase likelihood typically peaks at ratings in the 4.0 – 4.7 range, and then begins to decrease as ratings approach 5.0."

**C18** [OBSERVED] Displaying reviews lifted conversion 190% for lower-priced products but 380% for higher-priced ones. Verified buyers rate substantially more positively than anonymous reviewers, so a pooled average is skewed by who chooses to review; a verified-buyer badge was associated with a 15% better chance of purchase. Note this is observational evidence from one research center, and it does not quantify how much of the effect remains after removing fake reviews.
  - S19 <https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales/> chars 2365-2554: "Our research found that when reviews were displayed for a lower-priced product, the conversion rate increased 190%. However, for a higher-priced product, the conversion rate increased 380%."
  - S19 <https://spiegel.medill.northwestern.edu/How-Online-Reviews-Influence-Sales/> chars 4335-4465: "Identifying purchasers with “verified buyer badges” enhances the credibility of a review and improves the odds of purchase by 15%."
