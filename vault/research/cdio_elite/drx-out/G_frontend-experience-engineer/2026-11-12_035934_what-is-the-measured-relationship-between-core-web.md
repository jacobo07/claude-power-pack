# Core Web Vitals, Engagement and Conversion; Accessibility Failures and the Tests That Catch Them

**Date:** 2026-11-12

## 0. How to read this report

Every claim carries the tag it arrived with: `[EPISTEMIC][SOURCE-QUALITY]`.

- **[VERIFIED]**: stated directly in a source.
- **[DERIVED]**: my inference or synthesis from sources.
- **[HIGH] / [LOW]**: the source-quality rating assigned in research. It is not a statement of how large the effect is.
- **[UNVERIFIED]**: background knowledge I am adding, which this research did not confirm. Treat it as a lead, not a finding.

**The evidence has three important gaps.**

1. **The speed evidence is almost entirely about load time in general.** Only LCP has a direct data point (Vodafone). I found no measured engagement or conversion effect specific to INP or CLS.
2. **I did not retrieve primary datasets for the accessibility side beyond WebAIM Million 2026.** There is no HTTP Archive Web Almanac accessibility chapter and no tool-by-tool detection matrix.
3. **No finding is documented as having failed a formal replication.** The closest analogue is Google retracting widely used figures, covered in §1.2.

The lack of reported replication failures is an absence in this research, not evidence that the findings replicate.

---

## 1. Core Web Vitals and engagement or conversion

### 1.1 What the thresholds are and how they are judged

| Item | Finding | Tag |
|---|---|---|
| Good thresholds | LCP ≤ 2.5s, INP ≤ 200ms, CLS ≤ 0.1 | [VERIFIED][HIGH] |
| Evaluation basis | Real-user (field) data at the 75th percentile; all three metrics must pass | [VERIFIED][HIGH] |
| Pass rates, 2025 (HTTP Archive) | 48% of mobile sites and 56% of desktop sites pass | [VERIFIED][HIGH] |
| Lab versus field | Field data decides the verdict, not lab tests | [VERIFIED][HIGH] |

**Implication** [DERIVED][HIGH]: you are judged on your slowest quarter of real visits, so slow templates and older phones drag down the verdict. A fast homepage does not protect sitewide results.

### 1.2 The famous numbers are weaker than their reputation

| Claim | What the research found | Design / provenance | Type | Tag |
|---|---|---|---|---|
| "7% conversions per second", "11%", "16%" | Traced to individual company case studies. Removed from one reference page as not universal | Case studies | Vendor-asserted | [DERIVED][HIGH] |
| Deloitte/fifty-five: 0.1s faster mobile gives +8.4% retail and +10.1% travel | 37 brands, ~30M sessions. Google-commissioned. Required gains across every page in the journey | Observational, natural variation across mostly slower mobile sites | Measured, but vendor-funded and conditional | [DERIVED][HIGH] |
| Amazon: 1% per 100ms | Dates from 2006 and is "at their scale". Smaller sites are described only as directionally similar | Company-reported | Vendor-asserted | [DERIVED][HIGH] |
| Propellernet: 34% higher conversion for faster-than-average visits | Correlation across visits. Can mix in device, network and traffic-source differences | Observational | Measured correlation, confounded | [DERIVED][HIGH] |
| Yelp: +15% conversion | Came from restoring load times from ~6s toward ~3s, so it is recovery from a regression, not a gain on an already fast site | Company-reported | Vendor-asserted | [DERIVED][HIGH] |
| Shopify: ~3.5% lower conversion per extra 100ms | Explicitly correlational. Fast stores also tend to have better hosting, themes and teams | Observational, platform-reported | Vendor-asserted, correlational | [DERIVED][HIGH] |

**Failed-to-replicate status** [DERIVED][HIGH]: none of these figures was shown to have failed a formal replication. Google's removal of the 7%/11%/16% claims is a retraction of generalization, not a documented failed replication. Treat them as unreplicated and non-generalizable.

### 1.3 Case-study roundup: self-reported, not comparable

| Company | Result | Notes |
|---|---|---|
| Vodafone | +8% sales from a 31% better LCP | The only one described as a controlled A/B test |
| Yelp | +15% conversion | See §1.2 |
| eBay | +0.5% add-to-cart from 12% faster pages | Small return on an already fast site |
| Agrofy | Abandonment fell from 3.8% to 0.9% | Self-reported |
| TUI, Pfizer | Reported lifts | Self-reported |

- The outcome metrics differ (sales, conversion, add-to-cart, bounce, abandonment) and the sizes are very different. The spread of 0.5% to 15% shows a site-specific effect. [DERIVED][HIGH]
- My reading is that selection bias is likely, since only success stories get published. This is my inference, not stated by the sources. [DERIVED][HIGH]

### 1.4 The strongest causal evidence

**Vodafone A/B test** [DERIVED][HIGH]
- Identical pages, ~34,000 visits per day per version.
- A 31% LCP improvement gave 8% more sales.
- The gain came from specific structural fixes on a slow-start landing page, not from being faster in the abstract.
- It is a single company's report of its own test. I did not see the raw data or a replication.
- It is the only direct measured link between an actual Core Web Vital (LCP) and a business outcome in this research.

**Gallino, Karacaoglu and Moreno, retail slowdowns** [DERIVED][LOW]
- A 10% increase in load time cut sales by 4.2% and conversion by 2%.
- The loss came mainly from lower conversion and fewer visitors. Average order value was only marginally affected.
- Delayed purchases did not return later: sales were lost, not shifted in time.
- This appears to be an academic paper, the closest thing to peer-reviewed work in this set. It was rated LOW in research, and I did not retrieve the sample size or date. Verify before citing.

### 1.5 Where in the journey speed matters (stage sensitivity)

"The Need for Speed" study: abandonment increase per 10% rise in load time [DERIVED][LOW]

| Page stage | Abandonment increase |
|---|---|
| Homepage | 0.15% |
| Catalog | 0.6% |
| Product | 0.8% |
| Checkout | 1.7% |

- Mobile is hit harder than desktop. [DERIVED][LOW]
- Each 10% increase in the number of third-party content providers adds ~2% (2.04%) to load time. [DERIVED][LOW]
- **Implication:** trimming third-party scripts at checkout and on mobile protects more revenue than polishing early pages. [DERIVED][LOW]

### 1.6 Diminishing returns: do already-fast sites benefit?

| Finding | Tag |
|---|---|
| Google's bounce data show the steepest loss between 1s and 3s (+32% bounce probability) with diminishing marginal impact per added second. Fixing a 5s site matters more than shaving a 3s one. | [DERIVED][HIGH] |
| Portent: 94M page views across 10 ecommerce sites. Conversion dropoff becomes much steeper after 5s, putting the ideal at 0–4s. | [DERIVED][HIGH] |
| eBay's 12% faster pages gave only +0.5% add-to-cart. | [DERIVED][HIGH] |
| One source argues that moving from 2.1s to 1.8s is a much smaller commercial event than the effort suggests, so fast stores should look at other funnel constraints. This is the author's reasoning, not a measured null result. | [DERIVED][HIGH] |

**Gap:** no source tests whether gains continue below the threshold, and none reports a randomized experiment showing zero gain from making a fast site faster. Where returns fully flatten is unproven.

**Caveat on the Deloitte study** [DERIVED][HIGH]: its gains were observed as natural variation across mostly slower mobile sites. It cannot show that returns persist on already-fast sites.

### 1.7 Why owners underestimate speed problems

- Admins browse on fast office wifi with cached pages, while first-time mobile visitors get a much slower experience. [DERIVED][LOW]
- A slow store loses revenue gradually and can hide behind a campaign that drew traffic but fell short on sales. The worked example is a 0.3-point conversion drop on doubled traffic costing about $15,000 in one promotion. [DERIVED][LOW]
- The $15,000 figure is illustrative. The source does not measure how often this gap explains missed campaigns. [DERIVED][LOW]

### 1.8 What is not established for the three vitals

| Question | Status |
|---|---|
| LCP and conversion | One A/B test (Vodafone), plus load-time proxies. [DERIVED][HIGH] |
| INP and engagement or conversion | **No measured evidence found in this research.** |
| CLS and engagement or conversion | **No measured evidence found in this research.** |
| Whether passing the CWV thresholds, as opposed to raw speed, predicts conversion | Not tested in any source I retrieved. |
| Peer-reviewed replication of any headline figure | None found. |

Most "Core Web Vitals" business cases are really load-time cases relabeled. [DERIVED][HIGH] The INP and CLS rows are an honest gap. I would not state any engagement effect for them without further research.

---

## 2. Most common accessibility failures on production websites

### 2.1 WebAIM Million 2026 (1,000,000 home pages)

| Metric | Finding | Tag |
|---|---|---|
| Pages with detectable WCAG failures | 94.8% rose to 95.9% | [DERIVED][HIGH] |
| Errors per page | 51 rose to 56.1 (+10.1%), reversing six years of gradual improvement | [DERIVED][HIGH] |
| Average page elements | +14.3% to 1,437 | [DERIVED][HIGH] |
| ARIA attributes | +27% | [DERIVED][HIGH] |
| Pages using ARIA | 59.1 errors per page versus 42 without | [DERIVED][HIGH] |
| Likely drivers (per WebAIM) | Third-party libraries and AI-assisted coding | [DERIVED][HIGH] |

- **Source type:** WebAIM is a non-profit that runs an automated annual scan, so this is measured. Sample size and year are as stated above. S17, S18 and S20 repeat the figures. [DERIVED][HIGH]
- **Caution on causality:** the ARIA correlation (59.1 vs 42) does not show that ARIA causes errors. Pages with ARIA are probably more complex, and the sources do not control for that. This is my inference. [DERIVED][HIGH] The "AI-assisted coding" driver is WebAIM's own attribution, not a measured result.
- **Implication:** a flat or slightly better score may mean you are keeping up with growing page complexity, since complexity growth currently outruns remediation across the web. [DERIVED][HIGH]

### 2.2 The six error types (96% of automatically detected errors, same for seven years)

| Failure | % of home pages | Trend | Tag |
|---|---|---|---|
| Low-contrast text | 83.9% (up from 79.1%) | Worsening | [DERIVED][HIGH] |
| Missing alt text | 53.1% | Improving | [DERIVED][HIGH] |
| Missing form labels | 51% | Worsening | [DERIVED][HIGH] |
| Empty links | 46.3% | Worsening | [DERIVED][HIGH] |
| Empty buttons | 30.6% | Worsening | [DERIVED][HIGH] |
| Missing document language | 13.5% | Improving | [DERIVED][HIGH] |

- Alt text and language are improving while the other four are worsening. [DERIVED][HIGH]
- **Corroboration:** a separate scan of 10.5M sites also finds contrast, link names and missing language among the top failures. [DERIVED][HIGH] I do not have its methodology, date or tool.
- **Implication:** contrast is typically set in shared design values, so it is the largest and cheapest place to start. This is my reading, not a measured cost. [DERIVED][HIGH]
- **Gap:** I did not retrieve the HTTP Archive Web Almanac accessibility chapter. Its Lighthouse-based pass rates would be an independent check on WebAIM's numbers. This is a priority follow-up.

### 2.3 These are floors, not true failure rates

- Deque's study of 2,000+ audits across ~13,000 pages found automated testing fully covered about 57% of issues by volume. [DERIVED][HIGH]
- By success criteria, coverage is only about 30–40%. That range is the S20 author's own figure, not Deque's. [DERIVED][HIGH]
- So 43% or more of real issues by volume are invisible to scanners. [DERIVED][HIGH]
- The 4.1% of home pages with no detected errors are not shown to conform. The 95.9% failure rate is a floor. [DERIVED][HIGH]

**Reconciling 57% and 30–40%:** they use different denominators (issue volume versus success criteria). They are not contradictory, but they should never be quoted as one number. [DERIVED][HIGH]

---

## 3. Which automated tests catch which failures

**This is the weakest part of the research.** I found no tool-by-tool detection matrix, such as axe-core, Lighthouse, WAVE or Pa11y against WCAG success criteria. Nothing below is a measured comparison.

| Statement | Tag |
|---|---|
| The six WebAIM categories are by definition *automatically detected* errors. The top failures are therefore the ones scanners can already find. | [DERIVED][HIGH] |
| The scanner behind WebAIM Million is WebAIM's WAVE engine. | [UNVERIFIED] background knowledge, not confirmed in this research |
| Contrast detection is unreliable on text over images or gradients, and many scanners flag "needs review" rather than a pass or fail. | [UNVERIFIED] |
| Automated tools can detect that an alt attribute exists, but not whether it is *meaningful*. Missing-alt counts therefore understate poor alt text. | [UNVERIFIED] (plausible, not sourced here) |
| Automated scanners catch only about 30–40% of barriers. Three sources (S21, S22, S24) state this independently. | [DERIVED][LOW] |

**Lineage caveat:** the 30–40% figure is repeated across sources but I could not trace it to one primary study. Repetition across blogs is not independent confirmation. Deque's audit data is the only primary-looking origin I found, and it gives 57% by volume. [DERIVED][LOW]

**Failures scanners typically miss** [DERIVED][LOW]:
- Status messages that are never announced.
- Buttons that do nothing when activated.
- Dynamic checkout elements and live cart updates.
- Keyboard traps in promo modals.
- Overlays are reported to leave payment iframes and live cart updates exposed.

---

## 4. Accessibility and conversion: the checkout evidence

The sources are first-hand accounts, not measurements. No source gives a step-by-step drop-off rate.

- **The cart review step, not product discovery, is where screen reader users most often fail to finish** (based on one screen-reader user's account). [DERIVED][LOW]
- Failure modes reported:
  - Unlabeled delete, quantity and wishlist buttons.
  - Unannounced stock changes or pickup-to-shipping changes.
  - Promo code fields that cannot be filled or applied.
  - Payment options shown only as logos.
- Each stops the purchase before the payment form is reached, and these workflow failures often pass automated scans. [DERIVED][LOW]
- S24 and S21 independently list cart drawers, keyboard traps in promo modals and unannounced cart updates. [DERIVED][LOW]

The overlap between this account and the automated-test gap in §3 is notable. My reading is that the failures most likely to cost sales are the ones scanners miss. This is a plausible hypothesis, not a measured link. [DERIVED][LOW]

---

## 5. Findings that failed to replicate or were retracted

| Item | What happened | Status |
|---|---|---|
| 7% / 11% / 16% per-second conversion and bounce claims | Removed from one Google reference page as not universal | Retracted generalization. Not a formal replication failure. [DERIVED][HIGH] |
| Amazon 1% per 100ms (2006) | Explicitly "at their scale". No replication found | Unreplicated [DERIVED][HIGH] |
| Shopify 3.5% per 100ms | Authors flag it as correlational | Unreplicated, confounded [DERIVED][HIGH] |
| Any peer-reviewed null result for CWV and conversion | None found | **Gap** |

I am not claiming these findings replicate. I am saying the research found no replication attempts at all.

---

## 6. Recommendations

1. **Do not budget from headline figures.** Segment your own sessions by load-time bucket, using real-user field data. This is the approach the sources recommend, and my reading is that a same-site split test is the only credible basis for a speed budget. [DERIVED][HIGH]
2. **Prioritize slow-to-acceptable moves.** Focus on getting pages under about 4–5s and on checkout and mobile. Treat sub-second refinements as lower priority. [DERIVED][HIGH]
3. **Audit third-party scripts at checkout first.** [DERIVED][LOW]
4. **Fix the six recurring accessibility defects first**, starting with contrast in shared design tokens. [DERIVED][HIGH]
5. **Do not accept a clean automated scan or an overlay as proof of accessibility.** Add manual keyboard and screen-reader testing of the full purchase path. [DERIVED][LOW]
6. **Watch for regression from third-party libraries and AI-generated markup.** Add accessibility checks to CI. WebAIM names these as likely drivers of the 2026 increase. [DERIVED][HIGH]

### Ideas you may not have considered (speculative)

- **Speculation:** a combined experiment that throttles load time on a random subset of sessions would give a causal estimate on your own traffic, and would fill the INP and CLS gap if you injected interaction delay or layout shift.
- **Speculation:** test whether an accessibility fix at checkout moves conversion in your analytics. Screen-reader users are a small segment, but keyboard-only, zoom and low-vision users may be a larger share than assumed. I have no measurement of this.
- **Speculation:** combine the CrUX/HTTP Archive field data with WebAIM-style scans of your competitor set, to see whether sites with better vitals also have fewer accessibility errors. I have no evidence that they correlate.

---

## 7. Summary of gaps

1. No measured engagement or conversion effect for INP or CLS.
2. No primary data for the Gallino et al. and "Need for Speed" papers (sample sizes, dates, venues).
3. No HTTP Archive Web Almanac accessibility data retrieved.
4. No tool-by-tool detection matrix (axe-core, Lighthouse, WAVE and others) against WCAG success criteria.
5. The origin of the "30–40% of barriers" figure is not traced to one primary study.
6. No randomized test of speed gains on already-fast sites.
7. No formal replication attempts found for any headline speed figure.
8. No measured conversion cost of checkout accessibility failures.

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: The Deloitte/fifty-five 0.1s study is Google-commissioned and conditional on gains across every page of the journey, so it is a vendor-funded, non-universal number to be discounted. · Fuente [10] afirma: The Deloitte 0.1s study is described as natural observational variation across mostly slower mobile sites, and is used as supporting evidence for where returns are largest.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The sources describe the same study's design differently (commissioned/conditional vs. natural observational variation); this cannot be resolved from the sources, so treat its evidential weight as uncertain.

**CONTRADICCIÓN** — Fuente [3] afirma: A slowdown study shows a causal-sounding result: a 10% load-time increase cut sales 4.2% and conversion 2%, and lost purchases are not recovered later, so speed directly causes lost sales. · Fuente [9] afirma: Speed-to-revenue headline numbers are largely correlational and should be discounted; only same-store split tests (e.g., Vodafone) are trustworthy for budgeting.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Whether the Gallino et al. result counts as causal evidence depends on its design, which is not described here; treat it as unresolved relative to the 'trust only split tests' stance.

**CONTRADICCIÓN** — Fuente [7] afirma: The steepest conversion losses are beyond 5 seconds, so focus on getting pages under ~4-5 seconds and treat sub-second refinements as low priority. · Fuente [10] afirma: The steepest bounce increase is between 1 and 3 seconds, so the largest returns come from moving a site into the 1-3 second range.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: They use different metrics (conversion dropoff vs. bounce probability) and different data sources and locate the steepest loss in different ranges (after 5s vs. 1-3s); the sources do not reconcile this, so the correct target threshold is unresolved.

## Sources

- <https://webtribunal.net/blog/how-speed-affects-website/>
- <https://www.conductor.com/academy/page-speed-resources/>
- <https://web.dev/articles/user-centric-performance-metrics>
- <https://bsscommerce.com/services/blog/core-web-vitals-explained/>
- <https://www.business.com/articles/website-page-speed-affects-behavior/>
- <https://wpengine.com/blog/slow-ecommerce/>
- <https://causalsignal.substack.com/p/need-for-speed-how-website-load-times>
- <https://www.bytewavenetwork.com/blog/page-speed-conversion-rate-guide/>
- <https://www.deloitte.com/ie/en/services/consulting/research/milliseconds-make-millions.html>
- <https://www.thinkwithgoogle.com/_qs/documents/9757/Milliseconds_Make_Millions_report_hQYAbZJ.pdf>
- <https://www.linkedin.com/pulse/when-page-speed-improves-conversions-dont-what-we-missing-ziad-foty-rsxaf>
- <https://wdmarket.com/blog/site-speed-conversion-optimization/>
- <https://raveneyeglobal.com/research/speed-to-answer-standard/>
- <https://makeitloud.net/research/milliseconds-make-millions/>
- <https://migratelab.com/resources/page-speed-affects-conversion-rates-research>
- <https://webaim.org/projects/million/>
- <https://accessibility.build/research/state-of-accessibility>
- <https://accessibilityscanner.app/guides/web-accessibility-statistics>
- <https://www.wcagrepair.com/research/web-accessibility-statistics>
- <https://wcagc.com/blog/webaim-million-2026>
- <https://216digital.com/accessible-checkout-experience-optimization-reducing-friction-and-legal-risk/>
- <https://blog.usablenet.com/ecommerce-website-accessibility-guide>
- <https://blog.usablenet.com/shopping-cart-accessibility-screen-reader-barriers>
- <https://accsible.com/blog/accessible-checkout-flows-reducing-cart-abandonment-disabilities>

## Run metadata

- **Prompt:** What is the measured relationship between Core Web Vitals (LCP, INP, CLS) and user engagement or conversion? Which accessibility failures are most common on production websites according to large-scale audits such as WebAIM Million and HTTP Archive, and which automated tests catch them? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 294.7 s
- **Errors during run:** 18
- **Started at:** 2026-11-12T02:59:34Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 2 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×5, B_ACADEMIC×2, C_PRACTITIONER×3, D_VENDOR×2, UNKNOWN×13 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** VERIFIED 1, DERIVED 15 · 10 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 4 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR — _What do independent, controlled or large-sample studies actually show about whether faster_
- `UNCLASSIFIED` / LOW [MECHANISM] — 3 source(s), families UNKNOWN — _Why would a faster page fail to produce more purchases on a site where shoppers already in_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR, UNKNOWN — _At what point does improving page speed metrics stop improving conversion or engagement, a_
- `COVERED` / HIGH [BOUNDARY] — 4 source(s), families A_MEASURED, B_ACADEMIC, UNKNOWN — _What happens to conversion and revenue when a site that is already fast gets even faster, _
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _What are the most common accessibility failures found when thousands or millions of real h_
- `UNCLASSIFIED` / LOW [EVIDENCE] — 4 source(s), families UNKNOWN — _What happens to shoppers who use keyboards, screen readers or magnification when they reac_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.mdpi.com/2813-2203/1/2/12...': page-fetch: https://www.mdpi.com/2813-2203/1/2/12: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 30, 37`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://knowledge.wharton.upenn.edu/podcast/knowledge-at-wha...': page-fetch: https://knowledge.wharton.upenn.edu/podcast/knowledge-at-wharton-podcast/why-online-retailers-have-a-need-for-speed/: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.networksolutions.com/blog/ecommerce-site-too-slo...': page-fetch: https://www.networksolutions.com/blog/ecommerce-site-too-slow/: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 10, 94`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.seosummer.com/website-speed-seo-conversions/...': page-fetch: https://www.seosummer.com/website-speed-seo-conversions/: Remote end closed connection without response`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 34000`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 10.1%, 1000000, 14.3%, 1437, 2026, 27%, 51, 56.1`
- `epistemic demoted VERIFIED -> DERIVED: ledger: VERIFIED needs 2 independent lineages, verified spans cover 1`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 4.1%, 43%, 95.9%`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.audioeye.com/post/cart-checkout-accessibility/...': page-fetch: https://www.audioeye.com/post/cart-checkout-accessibility/: HTTP Error 429: Too Many Requests`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 18 (rate 1.0)
- **Quotes:** 41 offered, 1 rejected (not verbatim / unknown source / length)
- **Sources:** 24 snapshots in 24 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 6
- **Sources with instruction-like text (treated as data):** 0

**C1** [DERIVED] The widely repeated figures (7% conversions per second, Amazon's 1% per 100ms, bounce-probability numbers) trace back to individual company case studies or old Google research and were later pulled from one reference page as not universal. The one study kept, Deloitte/fifty-five (37 brands, ~30M sessions, 0.1s faster mobile = +8.4% retail, +10.1% travel), was commissioned by Google and required gains across every page in the journey, so even the best-known 'independent-looking' number is vendor-funded and conditional.
  - S1 <https://webtribunal.net/blog/how-speed-affects-website/> chars 7081-7287: "A 2020 study by Deloitte Digital and fifty-five, **commissioned by Google**, found that a 0.1-second improvement in mobile site speed lifted conversion rates by **8.4% for retail** and **10.1% for travel**."
  - S1 <https://webtribunal.net/blog/how-speed-affects-website/> chars 6485-6641: "They came from individual case studies at specific companies, or from arithmetic performed on those case studies, and were then repeated as universal rules."
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 13900-13985: "In 2006, Amazon found that every 100ms in added page load time cost them 1% in sales."
  - _ledger: OBSERVED number(s) absent from verified spans: 30, 37_

**C2** [DERIVED] The roundup's headline wins come from the companies' own reports with different outcome metrics (sales, conversion, add-to-cart, bounce, abandonment) and wildly different sizes: Vodafone +8% sales from a 31% better LCP, Yelp +15% conversion, eBay only +0.5% add-to-cart from 12% faster pages, Agrofy abandonment 3.8% to 0.9%. Only Vodafone is described as a controlled A/B test; the spread (0.5% to 15%) shows the effect is highly site-specific and likely subject to selection of success stories.
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 5761-5908: "Running an evenly weighed A/B test on a landing page, Vodafone found that optimizing Core Web Vitals had a positive impact on the customer journey."
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 8662-8793: "By making certain cuts and improving above-the-fold content, pages loaded 12% faster and resulted in a 0.5% “Add to Cart” increase."

**C3** [VERIFIED] Google's good thresholds (LCP 2.5s, INP 200ms, CLS 0.1) are judged on real-user visits at the 75th percentile, and all three must pass, so slow templates and older phones drag the verdict down. Only 48% of mobile and 56% of desktop sites pass in 2025, and measured field data, not lab tests, is what counts.
  - S1 <https://webtribunal.net/blog/how-speed-affects-website/> chars 1528-1630: "You are judged on your slower quarter of visits, not your average one, so a fast median hides nothing."
  - S4 <https://bsscommerce.com/services/blog/core-web-vitals-explained/> chars 12278-12370: "A site can feel fast to you personally while still failing at the 75th-percentile threshold."

**C4** [DERIVED] A study of retail slowdowns found that a 10% increase in load time cut sales by 4.2% and conversion by 2%. The loss came mainly from lower conversion and fewer visitors, with average order value only marginally affected. Delayed purchases do not come back later, because sales are lost rather than shifted in time, so a slow page costs real orders even from motivated buyers.
  - S7 <https://causalsignal.substack.com/p/need-for-speed-how-website-load-times> chars 1627-1787: "The main drivers of reduced sales from website slowdowns are decreased conversion rates and number of visitors. Average order value is only marginally affected."
  - S7 <https://causalsignal.substack.com/p/need-for-speed-how-website-load-times> chars 1789-1913: "Website slowdowns do not cause customers to delay purchases to a later date. The sales are lost rather than shifted in time."

**C5** [DERIVED] Shopper sensitivity to delay differs sharply by stage. A 10% increase in load time raises abandonment by 1.7% at checkout, versus 0.15% on the homepage, 0.6% on catalog pages and 0.8% on product pages. Mobile visitors are hit harder than desktop, and each 10% increase in the number of third-party content providers adds about 2% to load time. Trimming third-party scripts at checkout and on mobile therefore protects more revenue than polishing early pages.
  - S7 <https://causalsignal.substack.com/p/need-for-speed-how-website-load-times> chars 1073-1248: "Customer sensitivity to slowdowns varies across the shopping journey i.e., customers are most sensitive to slowdowns at the checkout stage and least sensitive on the homepage."

**C6** [DERIVED] Store owners and admins browse on fast office wifi with cached pages, so speed rarely makes the pre-launch checklist even though first-time mobile visitors get a much slower experience. Because a slow store loses revenue gradually rather than failing visibly like an outage, it can hide behind a campaign that drew traffic but fell short on sales. In the worked example, a 0.3-point conversion drop on doubled traffic costs about $15,000 in one promotion.
  - S6 <https://wpengine.com/blog/slow-ecommerce/> chars 1876-2105: "Store admins usually have fast office wi-fi with a browser that has already cached every page. That’s why speed rarely makes the pre-launch checklist for a campaign, even though it’s vital to the success of every other component."
  - S6 <https://wpengine.com/blog/slow-ecommerce/> chars 7575-7662: "A slow store, though, will nickel and dime you out of revenue for your entire campaign."

**C7** [HYPOTHESIS] Once a site is no longer slow, further speed gains often fail to move pipeline or revenue, because speed improves the container rather than what is inside it. Unclear messaging, content answering questions users aren't asking, and measuring success too far downstream can all leave conversion flat; faster loads may just help visitors dismiss an unclear page sooner. The source is an opinion piece, not a measured study.
  - S11 <https://www.linkedin.com/pulse/when-page-speed-improves-conversions-dont-what-we-missing-ziad-foty-rsxaf> chars 1197-1259: "Speed improves the container. It doesn’t fix what’s inside it."
  - S11 <https://www.linkedin.com/pulse/when-page-speed-improves-conversions-dont-what-we-missing-ziad-foty-rsxaf> chars 2048-2182: "If visitors don’t immediately understand who you’re for and why you matter, faster load times just help them dismiss you more quickly."

**C8** [DERIVED] The famous figures come from very different setups and are not comparable evidence of a universal effect. Amazon's 1% per 100ms dates from 2006 and is 'at their scale', with smaller sites said only to be directionally similar. Propellernet's 34% higher conversion for faster-than-average visits is a correlation across visits, which can mix in device, network and traffic-source differences. Yelp's 15% gain came after restoring load times from 6s back toward 3s, so it is recovery from a regression rather than gains on an already fast site. The sources note thresholds depend on audience device mix and motivation, and recommend segmenting your own sessions by load-time bucket.
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 9795-9916: "And the theory was correct, faster-than-average visits were 34% more likely to convert versus slower-than-average visits."
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 6789-6912: "But when they added these new features, they compromised speed with page load times increasing from 3 seconds to 6 seconds."
  - S8 <https://www.bytewavenetwork.com/blog/page-speed-conversion-rate-guide/> chars 2296-2454: "These are population-level benchmarks. Your actual thresholds depend on your audience's device mix, connection quality, and how compelling the destination is."

**C9** [DERIVED] Portent's analysis of 94 million page views across 10 ecommerce sites found conversion dropoff becomes much steeper after 5 seconds, putting the ideal load time at 0-4 seconds. Likewise, Ebay's 12% faster pages produced only a 0.5% add-to-cart lift, a small return on an already fast site. Neither source tests whether gains continue below the threshold, so where returns fully flatten is unproven here.
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 11397-11550: "The results showed that the dropoff for conversions is much steeper after 5 seconds of loading time— making the ideal page load time between 0-4 seconds."
  - S2 <https://www.conductor.com/academy/page-speed-resources/> chars 8662-8793: "By making certain cuts and improving above-the-fold content, pages loaded 12% faster and resulted in a 0.5% “Add to Cart” increase."
  - _ledger: OBSERVED number(s) absent from verified spans: 10, 94_

**C10** [DERIVED] The one source that addresses the already-fast case argues that moving load time from 2.1 to 1.8 seconds is a much smaller commercial event than the effort suggests, and that stores inside the thresholds should look at other funnel constraints. This is the author's reasoning, not a measured null result: none of the contents report a randomized experiment showing zero gain from making a fast site faster.
  - S12 <https://wdmarket.com/blog/site-speed-conversion-optimization/> chars 9015-9248: "Moving LCP from 4 seconds to 2.3 seconds changes which side of the line the store sits on. Moving it from 2.1 to 1.8 seconds may be worth doing for other reasons, but it is a smaller commercial event than the effort usually suggests."
  - S12 <https://wdmarket.com/blog/site-speed-conversion-optimization/> chars 20017-20244: "Where a store already sits inside the thresholds on its main templates, the next increment of conversion is more likely to come from the checkout, the product page or the delivery proposition than from another 200 milliseconds."

**C11** [DERIVED] Shopify's finding of roughly 3.5% lower conversion per extra 100 milliseconds is explicitly correlational, because fast stores also tend to have better hosting, themes and teams. The cleanest causal evidence in these sources is Vodafone's A/B test with identical pages and about 34,000 visits per day per version: a 31% LCP improvement gave 8% more sales. Even that gain came from specific structural fixes on a slow-start landing page, not from being faster in the abstract.
  - S12 <https://wdmarket.com/blog/site-speed-conversion-optimization/> chars 315-609: "Shopify’s analysis of actively-selling stores reports that conversion tends to be about 3.5% lower for every 100 milliseconds of additional load time, then states the limit of its own finding: the data shows “a clear correlation between performance and conversion, though not d..."
  - S12 <https://wdmarket.com/blog/site-speed-conversion-optimization/> chars 3523-3674: "Because nothing else changed, the improvement can reasonably be attributed to the loading work rather than to the kind of store Vodafone happens to be."
  - S14 <https://makeitloud.net/research/milliseconds-make-millions/> chars 9502-9785: "Vodafone Italy ran a controlled A/B test between two visually identical pages, with page performance as the only variable; the version with a 31% better LCP score generated 8% more sales, a 15% improvement in lead-to-visit rate, and an 11% improvement in cart-to-checkout compl..."
  - _ledger: OBSERVED number(s) absent from verified spans: 34000_

**C12** [DERIVED] Google's bounce data show the steepest loss between 1 and 3 seconds (+32% bounce probability), with diminishing marginal impact per added second, so fixing a 5-second site matters more than shaving a 3-second one. Deloitte's 0.1-second study found conversion gains on mobile sites (8.4% retail), but those were measured as natural variation across mostly slower mobile sites, so they do not prove returns persist on already-fast sites.
  - S15 <https://migratelab.com/resources/page-speed-affects-conversion-rates-research> chars 1779-1886: "This means optimizing a slow site from 5s to 3s has a bigger business impact than optimizing from 3s to 1s."
  - S14 <https://makeitloud.net/research/milliseconds-make-millions/> chars 8504-8708: "The findings, based on a natural 0.1-second (100-millisecond) improvement in mobile site speed, were consistent across every sector studied: retail conversions rose 8.4%, with average order value up 9.2%;"

**C13** [DERIVED] In WebAIM's 2026 scan of 1,000,000 home pages, the share with detectable WCAG failures rose from 94.8% to 95.9% and errors per page rose 10.1% (51 to 56.1), reversing six years of gradual improvement. Average page elements grew 14.3% to 1,437 and ARIA attributes grew 27%, and pages using ARIA averaged 59.1 errors versus 42 without. Standing still on accessibility now means actively fighting complexity growth from third-party libraries and AI-assisted coding, which WebAIM names as likely drivers.
  - S16 <https://webaim.org/projects/million/> chars 3737-3899: "95.9% of home pages had detected WCAG 2 failures.** This number increased from 94.8% in 2025—reversing a trend of small improvements each of the previous 6 years."
  - S16 <https://webaim.org/projects/million/> chars 9656-9775: "Home pages with ARIA present had significantly more errors (59.1 on average) than pages without ARIA (42 on average)**."
  - _ledger: OBSERVED number(s) absent from verified spans: 10.1%, 1000000, 14.3%, 1437, 2026, 27%, 51, 56.1_

**C14** [DERIVED] Six error types account for 96% of automatically detected errors and have been the same for seven years: low contrast text (83.9% of pages, up from 79.1%), missing alt text (53.1%), missing form labels (51%), empty links (46.3%), empty buttons (30.6%) and missing document language (13.5%). Alt text and language are improving while the other four are worsening, so contrast, which is typically set in shared design values, is the largest and cheapest place to start.
  - S16 <https://webaim.org/projects/million/> chars 4553-4677: "96% of all errors detected fall into these six categories. These most common errors have been the same for the last 7 years."
  - S16 <https://webaim.org/projects/million/> chars 5377-5574: "The number of pages with missing alternative text and missing document language decreased since 2025, whereas pages with low contrast text, missing labels, empty links, and empty buttons increased."
  - _ledger: VERIFIED needs 2 independent lineages, verified spans cover 1_

**C15** [DERIVED] Deque's analysis of over 2,000 audits across about 13,000 pages found automated testing fully covered about 57% of issues by volume, and only about 30 to 40% when counted by success criteria. So 43% or more of real issues by volume are invisible to scanners, and the 4.1% of home pages with no detected errors are not shown to conform. Real failure rates, including the 95.9%, are a floor.
  - S20 <https://wcagc.com/blog/webaim-million-2026> chars 4871-5140: "Deque's analysis of more than 2,000 audits across roughly 13,000 pages found that automated testing completely covered about 57% of issues by volume, and counting by success criteria instead of issue volume puts the machine-decidable share lower, in the 30 to 40% range"
  - S16 <https://webaim.org/projects/million/> chars 1455-1540: "Absence of detected errors does not indicate that a page is accessible or conformant."
  - _ledger: OBSERVED number(s) absent from verified spans: 4.1%, 43%, 95.9%_

**C16** [DERIVED] The shopping-cart review step, not product discovery, is where screen reader users most often fail to finish: unlabeled delete/quantity/wishlist buttons, unannounced stock or pickup-to-shipping changes, promo code fields that cannot be filled or applied, and payment options shown only as logos. Each stops the purchase before the payment form is even reached, and these workflow failures often pass automated scans.
  - S23 <https://blog.usablenet.com/shopping-cart-accessibility-screen-reader-barriers> chars 1383-1566: "Retail accessibility issues most often occur during cart review rather than product discovery because the cart contains dynamic updates, status messages, and multiple action controls."
  - S23 <https://blog.usablenet.com/shopping-cart-accessibility-screen-reader-barriers> chars 6614-6769: "The cart directly controls revenue. If shoppers reach the cart but cannot complete checkout, the accessibility barrier occurs at the highest-intent moment."
  - S21 <https://216digital.com/accessible-checkout-experience-optimization-reducing-friction-and-legal-risk/> chars 18005-18178: "The most prevalent barriers include keyboard traps in promo modals, form fields lacking descriptive labels, and error messages that rely solely on color to signal a mistake."

**C17** [DERIVED] Automated scanners catch only about 30-40% of accessibility barriers, and they miss exactly the checkout failures that block sales, such as status messages never announced or buttons that do nothing when activated. Overlays are reported to leave dynamic parts like payment iframes and live cart updates exposed, so a clean scan or an overlay can hide a checkout that is unusable.
  - S21 <https://216digital.com/accessible-checkout-experience-optimization-reducing-friction-and-legal-risk/> chars 11636-11707: "However, these tools typically only detect 30 to 40% of total barriers."
  - S22 <https://blog.usablenet.com/ecommerce-website-accessibility-guide> chars 7014-7102: "They're efficient and scalable. They only identify about 30-40% of accessibility issues."
  - S23 <https://blog.usablenet.com/shopping-cart-accessibility-screen-reader-barriers> chars 5835-6001: "Automated tools detect missing code requirements but not workflow failures such as status messages that are never announced or buttons that do nothing when activated."

**C18** [DERIVED] Reported figures say 69% of disabled online consumers click away from sites they find hard to use, and 83% limit shopping to sites they already know are accessible, so a broken checkout loses both the sale and the repeat customer. These are advocacy and vendor-sourced statistics with no cited primary study here, so treat the exact percentages as directional.
  - S24 <https://accsible.com/blog/accessible-checkout-flows-reducing-cart-abandonment-disabilities> chars 678-787: "69% of disabled online consumers click away from websites they find difficult to use due to their disability."
  - S24 <https://accsible.com/blog/accessible-checkout-flows-reducing-cart-abandonment-disabilities> chars 2283-2380: "83% of disabled users limit their shopping exclusively to sites they already know are accessible."
