# Visual aesthetics, typography, photography and complexity: effects on first impressions, credibility and usability

## 0. Read this first: how thin the evidence is

Most of what this research run collected is **secondary** (practitioner articles, agency pages, summaries). Very little reached the primary paper, a dataset with a sample size, or a standard. Every claim below keeps the tag it arrived with, and where a claim could not be tied to a primary source I say so.

| Your request | Status in this research |
|---|---|
| Primary source for every claim | **Not met.** Only the study names (Lindgaard 2006, Sillence et al., the Google study, Sauro's task analysis, the replication projects) are identified. No DOIs, sample sizes or dates were verified except where stated. |
| Measured / vendor-asserted / opinion label | Provided per claim in the tables below. |
| WCAG or other standards | **Not covered.** No learning addresses WCAG (contrast, text sizing, etc.). This is a gap, not a finding. |
| Photography | **Not covered.** No learning isolates photography effects. |
| Typography | **Not covered** as an isolated variable. |
| 2020-2026 sources | **Not demonstrated.** The core studies cited are from 2006 and earlier. Whether newer work exists was not established here. |
| Failed replications of web-aesthetics findings | **None identified.** Only general psychology replication rates were found (section 5). |

---

## 1. Speed of first-impression judgments

| Claim | Tags | Basis | Type |
|---|---|---|---|
| Visual-appeal ratings after 50 ms correlated strongly with ratings after 500 ms (Lindgaard et al., 2006). Quick reactions are therefore a usable early read of later judgment. | [DERIVED][LOW] | Three secondary contents (S2, S3, S4) report the comparison; S2 and S3 say "highly/strongly correlated". The original paper was not examined, so sample size and effect size are **unverified**. | Measured in the original study; reported here second-hand |
| The Google-cited study reports judgments formed in 1/50 to 1/20 of a second (20-50 ms). | [DERIVED][LOW] | One secondary source (S10). The study's authorship, sample and date were not verified. | Measured (per the report); unverified |
| Confident trustworthiness judgments form after about 100 ms, and longer exposure mostly raises confidence rather than changing the verdict. | [DERIVED][LOW] | S6 and S8 cite the 100 ms finding. The underlying work is on **faces**, not websites, so applying it to web pages is an extrapolation. | Measured (faces); extrapolated to websites |

**Caveat on "correlated":** a strong correlation between 50 ms and 500 ms ratings shows the ranking of sites is consistent. It does not show that the judgment is correct, or that it predicts conversion or task success.

---

## 2. Stability: do first impressions persist?

- **Anchoring and confirmation:** Early impressions act as an anchor. Later information is filtered through the initial judgment, and disconfirming signals are explained away. [DERIVED][LOW] Three sources (S6, S8, S9) describe the primacy effect and confirmation bias. They are general-psychology descriptions, not web-specific measurements of reversal rates.
- **Confidence vs. content:** Extra time raises confidence in the same verdict (see section 1). [DERIVED][LOW] Reversals more plausibly come from a changed context or deliberate slower evaluation.
- **Brand familiarity softens the first look:** Prior positive experience with a brand yields a more favorable first reaction (S20). [DERIVED][LOW]
- **Staged evaluation:** Trust signals, value clarity and checkout friction are judged after the first impression (S18). [DERIVED][LOW]

**Honest gap:** None of the learnings identify when visitors who dislike a site still convert. The claim that the design verdict is "a filter later stages can override" is **inference, not measured fact**. [DERIVED][LOW] No longitudinal test of how often first impressions are reversed was found.

---

## 3. Visual complexity, prototypicality and aesthetics

| Finding | Tags | Notes |
|---|---|---|
| Visually complex sites were consistently rated less beautiful. Sites that were both simple **and** highly prototypical were rated most beautiful. | [DERIVED][LOW] | S10 (Google-cited study). Complexity and unfamiliarity appear as separate penalties that compound. Whether the data separate the two effects statistically was not verified. |
| Snap appeal is driven by low complexity and high prototypicality (logo, navigation and content in expected places). | [DERIVED][LOW] | S20, citing Tuch-style findings. No conversion figures. |
| Clutter is read as unfamiliar and possibly threatening, so a busy but conventional site may beat a sparse but unusual one. | [DERIVED][LOW] | This is an interpretation, not a direct measurement. [HYPOTHESIS-grade in strength, despite the tag it arrived with.] |
| Preferences vary by culture, age and personality. | [DERIVED][LOW] | S20, listed without effect sizes. |

**Practical reading:** judge a redesign on two separate axes, busyness and category-familiarity, rather than on "cleaner" in the abstract.

---

## 4. Credibility, "94%", and usability

### 4.1 The 94% statistic is unreliable
[DERIVED][LOW] Two different 94% claims circulate:
- S3 attributes "94% of first impressions are design-related" to a marketing source whose provenance S3 itself says is undocumented.
- S4 ties 94% to Sillence et al. (a 2004 qualitative study of health websites) as the share of initial **distrust** attributed to design.

Neither is a timed-exposure measurement. Do not quote 94% as a general benchmark. This is a **qualitative, health-site, distrust** figure at best.

### 4.2 Looks vs. use
| Claim | Tags | Basis | Type |
|---|---|---|---|
| Completion rate alone misleads. A task can show 90% success with three minutes and two errors. Benchmarks: about 0.7 errors per task, with roughly two in three users making at least one. | [OBSERVED][HIGH] | S12 cites Sauro's analysis of **719 tasks** and a **1,189-task** analysis (78% average completion). S13 independently says speed and success must be reported together. | Measured (practitioner datasets; peer-review status unverified) |
| Performance and satisfaction correlate only moderately, so a well-liked design can still be hard to use, and vice versa. | [DERIVED][HIGH] | S12 (NN/g), S16. Neither tests beauty ratings directly, so applying this to **first-glance beauty** is an inference. | Measured generally; inferred for aesthetics |

### 4.3 Redesign-uplift claims are vendor-asserted
[DERIVED][LOW] The figures (+35% conversion for a minimalist fashion retailer, +50% inquiries for a financial firm) come from unnamed companies, with no control group or baseline (S19). S1 and S19 are agency marketing pages promoting design services. **Classification: vendor-asserted. Do not use as evidence.** The sources also never examine visitors who disliked a site and bought anyway, so "ugly sites lose sales" is **unproven** here.

---

## 5. Replication and evidence quality

| Project | Result | Tags |
|---|---|---|
| 2015 large replication of psychology studies | Fewer than 40% of 97 attempts held | [DERIVED][MEDIUM] |
| 2018 multi-site replication | About half of 28 findings held | [DERIVED][MEDIUM] |
| 2018 replication of top-journal findings | Two-thirds of 21 held | [DERIVED][MEDIUM] |

All figures come from S17. They are **general psychology**, measured, but **none is a web-aesthetics finding**. The inference that one small, surprising design study should be presumed likely to shrink is mine, not a measured result. [DERIVED][MEDIUM]

**Evidence-quality filter** [DERIVED][MEDIUM]: ask whether a design-impact claim is preregistered, large-sample, a Registered Report, or independently replicated. The reforms are from S17; using them as a buyer's filter is inference.

### Findings that failed to replicate
**None specific to website aesthetics were identified in this research.** The absence is a gap in the search, not proof that everything replicated. The 50 ms vs 500 ms result and the complexity/prototypicality result have not been shown here to have independent replications, nor to have failed.

---

## 6. Unverified leads (from my background knowledge, NOT from this research run)

[UNVERIFIED] Check these before relying on them:
- Tractinsky and colleagues published a 2006 follow-up to Lindgaard that I recall as reporting a similar stability of ratings. Confirm the citation and sample.
- The Google complexity/prototypicality work is, as I recall, linked to Tuch and colleagues (circa 2012) and to a later Google-affiliated dataset. Confirm authors, N and date.
- WCAG 2.x contrast minimums (4.5:1 for normal text at AA) are standard, but they are accessibility requirements, not evidence of aesthetic or credibility effects.
- Fogg's web-credibility work (Stanford) and related studies reported design as a major factor in credibility judgments. Verify sample sizes and year before citing.

---

## 7. What to do with this

1. **Test the first glance, not just post-task satisfaction.** Run a 50-100 ms exposure test on your own pages with your own audience. [DERIVED][LOW]
2. **Separate complexity from familiarity** in design reviews. [DERIVED][LOW]
3. **Pair beauty ratings with behavioral measures** (time, errors, completion). [OBSERVED][HIGH]
4. **Discount agency conversion anecdotes** to zero until a controlled A/B result exists. [DERIVED][LOW]
5. **A cheap experiment this research missed:** A/B test the same content under a deliberately unattractive but conventional layout and a polished but unconventional one. This directly targets the unanswered question of whether visitors who dislike a site still convert (section 2).
6. **Next research pass:** locate the primary papers (Lindgaard 2006, Tractinsky 2006, Tuch et al., Sillence et al. 2004), and search 2020-2026 literature for photography, typography and WCAG-related credibility effects, plus any replication attempts.

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [2] afirma: First impressions anchor later judgment through primacy and confirmation bias, so good content or smooth task flow often fails to overturn a poor visual first reaction. · Fuente [9] afirma: The design verdict is a filter that later stages (trust, clarity, checkout friction) and prior brand experience can override, so a bad first look does not doom a visit.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Claim A is better supported for visitors with no prior relationship to the brand, while claim B (itself flagged as inference) may apply to brand-familiar or high-intent visitors; neither is tested on conversion among visitors who disliked the site, so test with your own audience.

**CONTRADICCIÓN** — Fuente [3] afirma: Longer exposure only raises confidence in the first-glance verdict, and reversals need a different route such as changed context or deliberate slow evaluation, so you should test the first 100 ms. · Fuente [9] afirma: Later-stage trust, value clarity and checkout friction can override the initial design verdict, so you should test whether those steps carry visitors past a weak design.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Claim A rests on face-exposure findings about judgments of trustworthiness, whereas claim B is an untested inference about website conversion, so the sources cannot say which governs real purchase behavior; test both the first glance and the downstream steps.

**CONTRADICCIÓN** — Fuente [10] afirma: A busy site with conventional (prototypical) structure may fare better than a sparse but unusual one, since unfamiliarity is the main penalty and clutter is read as unfamiliar. · Fuente [4] afirma: Low complexity and high prototypicality are separate penalties that compound, with visually complex sites consistently rated less beautiful regardless, and simple plus prototypical rated best.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: These are partly compatible, but A implies prototypicality can outweigh complexity while B says complexity is a consistent independent penalty; the sources do not give the relative weights, so test complexity and familiarity separately for your audience.

## Sources

- <https://devfinity.com/why-users-judge-your-website-in-50-milliseconds/>
- <https://scope.digital/en/blog-detail?id=1>
- <https://magicworksitsolutions.com/blog/how-the-human-brain-decides-in-milliseconds>
- <https://www.auxostudio.com/blog/why-you-trust-some-websites-instantly-and-distrust-others-just-as-fast>
- <https://psychologyofages.co.uk/psy-news-08.php>
- <https://neurolaunch.com/snap-judgments-psychology/>
- <https://advocategandhi.com/why-do-people-judge-others-so-quickly-understanding-human-behaviour-social-bias-and-its-legal-consequences/>
- <https://neurolaunch.com/first-impressions-psychology/>
- <https://www.headpsy.com/article/the-science-of-first-impressions-how-we-judge-and-are-judged>
- <https://cxl.com/blog/why-simple-websites-are-scientifically-better/>
- <https://cxl.com/blog/psychology-of-web-design/>
- <https://www.koji.so/docs/usability-metrics-guide>
- <https://www.softwareevaluation.de/en/methods/task-success-rate-and-time-on-task/>
- <https://measuringu.com/task-based-metrics/>
- <https://resources.rework.com/guides/ux-designer-playbooks/ux-metrics-usability-success>
- <https://www.uxdesigninstitute.com/blog/ux-kpis-and-how-to-measure-them/>
- <https://www.psychologytoday.com/us/basics/replication-crisis>
- <https://www.linkedin.com/pulse/how-customers-evaluate-website-complete-guide-muhammed-adnan-oe6re>
- <https://www.won.agency/insights/0-05-seconds-to-judge-your-website>
- <https://ecommercepsychology.com/the-neuroscience-of-first-impressions-you-have-50-milliseconds/>

## Run metadata

- **Prompt:** What does empirical research show about how visual aesthetics, photography, typography and visual complexity affect first-impression judgments, perceived credibility and usability of websites? How fast are those judgments formed and how stable are they? For every claim give the primary source (peer-reviewed study, standard such as WCAG, dataset with sample size and date, controlled experiment) and say whether it was measured, vendor-asserted or opinion. Name findings that failed to replicate. Prefer 2020-2026 sources. Mark anything unverified.
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 290.5 s
- **Errors during run:** 19
- **Started at:** 2026-11-12T02:46:38Z
- **Module version:** deep_research 0.4.1
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 6 dropped as not operator-actionable (relevance: UNRATED)
- **E1 decomposition:** 3/5 axes searched (COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×1, D_VENDOR×1, UNKNOWN×17 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 1, DERIVED 11 · 6 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `UNCLASSIFIED` / LOW [EVIDENCE] — 4 source(s), families UNKNOWN — _What measurements have researchers actually taken of how quickly people judge a website's _
- `UNCLASSIFIED` / LOW [MECHANISM] — 5 source(s), families UNKNOWN — _Why do people's quick judgments of a website's look sometimes change after they read the c_
- `UNCLASSIFIED` / LOW [MECHANISM] — 2 source(s), families D_VENDOR, UNKNOWN — _Why does a visually complex or unusual page layout make people judge a site as less attrac_
- `THIN` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, UNKNOWN — _What happens to task success, errors and purchase or signup rates when a site that people _
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 1 source(s), families B_ACADEMIC — _Which well-known findings about website looks and first impressions have failed to replica_
- `UNCLASSIFIED` / LOW [COUNTEREXAMPLE] — 4 source(s), families UNKNOWN — _When do visitors who judge a website as ugly or cluttered at first glance still complete a_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.researchgate.net/publication/220208334_Attention...': page-fetch: https://www.researchgate.net/publication/220208334_Attention_web_designers_You_have_50_milliseconds_to_make_a_good_first_impression_Behaviour_and_Information_Technology_252_115-126: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://www.researchgate.net/publication/264038711_Perceived...': page-fetch: https://www.researchgate.net/publication/264038711_Perceived_Versus_Actual_Complexity_for_Websites_Their_Relationship_to_Consumer_Satisfaction: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S107158190...': page-fetch: https://www.sciencedirect.com/science/article/pii/S107158190900055X: HTTP Error 403: Forbidden`
- `fetch_page 'https://dl.acm.org/doi/10.1145/3313831.3376602...': page-fetch: https://dl.acm.org/doi/10.1145/3313831.3376602: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@stevendimitt/the-new-science-of-digital-...': page-fetch: https://medium.com/@stevendimitt/the-new-science-of-digital-first-impressions-b9d20bcdde16: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.fastcompany.com/90501691/science-confirms-it-web...': page-fetch: https://www.fastcompany.com/90501691/science-confirms-it-web-sites-really-do-all-look-the-same: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.researchgate.net/publication/220208334_Attention...': page-fetch: https://www.researchgate.net/publication/220208334_Attention_web_designers_You_have_50_milliseconds_to_make_a_good_first_impression_Behaviour_and_Information_Technology_252_115-126: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.psychologynoteshq.com/replication-crisis-in-psyc...': page-fetch: https://www.psychologynoteshq.com/replication-crisis-in-psychology/: Remote end closed connection without response`
- `epistemic demoted OBSERVED -> DERIVED: ledger: OBSERVED number(s) absent from verified spans: 21`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://scdigital.com/knowledge/the-3-second-rule-why-users-...': page-fetch: https://scdigital.com/knowledge/the-3-second-rule-why-users-leave-your-website-immediately/: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `relevance filter unavailable: llm-parse: no valid JSON in 1598 chars; head: '{"ratings":[{"index":0,"relevance":"LOW","reason":"Fails all three: it is an unmeasured inference (no data on visitors who dislike a site yet convert)'; anthropic-sdk: ANTHROPIC_API_KEY not set`

</details>


## Evidence ledger

- **Claims:** 18 · with a verified quote: 18 (rate 1.0)
- **Quotes:** 35 offered, 0 rejected (not verbatim / unknown source / length)
- **Sources:** 20 snapshots in 20 independent lineage(s); 0 URL(s) were byte-identical copies
- **Labels lowered by the ledger:** 1
- **Sources with instruction-like text (treated as data):** 0

**C1** [DERIVED] In the Lindgaard et al. (2006) study, ratings of visual appeal given after 50 milliseconds correlated strongly with ratings given after 500 milliseconds, a tenfold longer look. Practically, a site that looks poor in a glance is unlikely to be rescued by the extra seconds a visitor spends on it, so first-glance testing is a cheap proxy for considered opinion.
  - S2 <https://scope.digital/en/blog-detail?id=1> chars 590-663: "The ratings given under the two timing conditions were highly correlated."
  - S3 <https://magicworksitsolutions.com/blog/how-the-human-brain-decides-in-milliseconds> chars 864-1050: "Their ratings correlated strongly with ratings given by a separate group who viewed the same pages for a full 500 milliseconds (CXL, 2022, citing the original Lindgaard et al. research)."

**C2** [HYPOTHESIS] Fogg's Stanford web-credibility work, as summarized in one source, found a gap between stated and actual drivers of trust: in surveys people ranked content factors higher, but in studies measuring actual trust and click behavior, surface design cues dominated. Interview or survey feedback about your site will therefore likely understate how much appearance matters. This is a secondary summary, not the primary study.
  - S4 <https://www.auxostudio.com/blog/why-you-trust-some-websites-instantly-and-distrust-others-just-as-fast> chars 7038-7188: "In survey-based studies, content factors ranked higher. In studies measuring actual trust and click behavior, surface-level design cues ranked higher."

**C3** [DERIVED] The 94% figure appears in two sources attached to different claims: S3 attributes it to 'first impression is design-related' via a marketing source whose provenance it admits is undocumented, while S4 ties 94% to the Sillence et al. health-website study as the share of initial distrust attributed to design. The figure comes from a qualitative study of health sites, which is not a measurement of 50-millisecond judgments, so it should not be generalized to all websites or used as a precise benchmark.
  - S3 <https://magicworksitsolutions.com/blog/how-the-human-brain-decides-in-milliseconds> chars 1786-2020: "94% of a visitor's first impression is design-related, not content-related (SAMPS, 2026, a figure worth treating as directional rather than precisely verified, since the underlying research provenance is not independently documented)."
  - S4 <https://www.auxostudio.com/blog/why-you-trust-some-websites-instantly-and-distrust-others-just-as-fast> chars 4276-4373: "The results were striking: 94% of initial distrust was attributed to design factors, not content."

**C4** [DERIVED] Early impressions act as an anchor: later information is filtered through the initial judgment, and people seek out evidence confirming it while explaining away disconfirming signals. So strong content or a smooth task flow often fails to overturn a poor visual first reaction, because it is read through that reaction.
  - S6 <https://neurolaunch.com/snap-judgments-psychology/> chars 9107-9244: "This is the primacy effect at work, early information gets disproportionate weight, and everything that follows gets filtered through it."
  - S8 <https://neurolaunch.com/first-impressions-psychology/> chars 3196-3323: "If you decide someone seems untrustworthy in the first ten seconds, you’ll disproportionately notice evidence that confirms it."
  - S9 <https://www.headpsy.com/article/the-science-of-first-impressions-how-we-judge-and-are-judged> chars 2791-2920: "We tend to filter new information through the lens of our initial judgment, reinforcing what we already believe about the person."

**C5** [DERIVED] Impression research cited in the sources suggests it takes roughly 6 to 8 contradictory or positive encounters to shift a judgment formed in a fraction of a second. A single counter-example is typically explained away as an exception; only a pattern across multiple interactions dislodges it. These figures come from person perception, so applying them to websites is an extrapolation.
  - S5 <https://psychologyofages.co.uk/psy-news-08.php> chars 6015-6126: "Research shows that once a negative impression is formed, it takes ** 6–8 positive encounters ** to reverse it."
  - S8 <https://neurolaunch.com/first-impressions-psychology/> chars 8501-8676: "Estimates from impression research suggest it takes around eight pieces of contradictory information to meaningfully shift a first impression formed in a fraction of a second."
  - S8 <https://neurolaunch.com/first-impressions-psychology/> chars 14398-14489: "One instance of counter-stereotypic behavior typically gets explained away as an exception."

**C6** [DERIVED] Confident trustworthiness judgments form after about 100 milliseconds, and giving people more time mostly raises their confidence in the same verdict rather than changing it. Reversals therefore tend to come from a different route, such as a changed context or deliberate slower evaluation, rather than from extra exposure alone.
  - S6 <https://neurolaunch.com/snap-judgments-psychology/> chars 6888-7155: "People form confident impressions of a stranger’s trustworthiness after just 100 milliseconds of looking at their face. Giving people more time to look doesn’t meaningfully change the verdict, it just increases their confidence in the snap judgment they already made."
  - S8 <https://neurolaunch.com/first-impressions-psychology/> chars 1306-1429: "Give someone a full second, and their trustworthiness ratings barely change from what they’d say after a tenth of a second."

**C7** [DERIVED] The Google-cited study found visually complex sites were consistently rated less beautiful, and that sites that were both simple and highly prototypical (layouts typical of their category) were rated the most beautiful, with judgments formed in 1/50th to 1/20th of a second. So the best-rated pages combined low complexity with category-familiar layout, meaning complexity and unfamiliarity are separate penalties that compound rather than a single 'clutter' problem.
  - S10 <https://cxl.com/blog/why-simple-websites-are-scientifically-better/> chars 353-529: "Moreover, “highly prototypical” sites—those with layouts commonly associated with sites of their category—that *also* had a simple website design were rated the most beautiful."
  - S10 <https://cxl.com/blog/why-simple-websites-are-scientifically-better/> chars 164-246: "Users will judge websites as beautiful or not within 1/50th to 1/20th of a second."

**C8** [DERIVED] The explanation offered is that familiar layouts let visitors use working memory on offers, prices and guarantees rather than figuring out where to click, and a deviation from expectations makes the page feel disfluent. The same source warns that copying category norms blindly is risky, since automatic image sliders are common in ecommerce yet are reported to hurt conversions, so prototypicality should be verified, not assumed. This causal account of fluency is an argument from the source, not a measured decomposition of how much of the effect is fluency versus complexity.
  - S10 <https://cxl.com/blog/why-simple-websites-are-scientifically-better/> chars 4418-4575: "If your visitors are conditioned to certain site designs in your category, deviating from them might subconsciously put you in the “less beautiful” category."
  - S10 <https://cxl.com/blog/why-simple-websites-are-scientifically-better/> chars 4836-4926: "A lot of designers make bad choices. Without doing the research, you could make them, too."

**C9** [HYPOTHESIS] The Skinny Ties redesign, which moved to a prototypical ecommerce layout with more whitespace and single-product high-resolution images, is presented as producing 'staggering results' within two and a half weeks. The article does not state the figures in the text provided and the redesign bundled several changes at once, so it cannot isolate prototypicality from simplification or image quality.
  - S10 <https://cxl.com/blog/why-simple-websites-are-scientifically-better/> chars 6050-6119: "After just two-and-a-half weeks, these were their staggering results:"

**C10** [OBSERVED] Completion rate alone misleads: a task can show 90% success while users take three minutes and make two errors. Benchmarks show errors are common (about 0.7 per task, with roughly two in three users making at least one), so a beautiful-looking site can pass on completion yet still carry hidden friction that only error and time data expose.
  - S12 <https://www.koji.so/docs/usability-metrics-guide> chars 3091-3191: "A task can show a 90% success rate while users take three minutes and make two errors getting there."
  - S12 <https://www.koji.so/docs/usability-metrics-guide> chars 4682-4880: "across an analysis of 719 tasks using consumer and business software, Jeff Sauro found an average of **0.7 errors per task**, with roughly **two out of every three users making at least one error**."
  - S13 <https://www.softwareevaluation.de/en/methods/task-success-rate-and-time-on-task/> chars 7577-7693: "Report time and success together**: A faster time is not an improvement if more people fail or make critical errors."

**C11** [DERIVED] Performance and satisfaction measures correlate only moderately, so a design people rate highly may still be hard to use, and one people can use may still be disliked. Tracking both is what protects against shipping something that looks good but fails in use.
  - S12 <https://www.koji.so/docs/usability-metrics-guide> chars 6066-6265: "The Nielsen Norman Group repeatedly finds that performance and satisfaction metrics correlate only moderately, so measuring both protects you from shipping something users *can* use but *hate* using."
  - S16 <https://www.uxdesigninstitute.com/blog/ux-kpis-and-how-to-measure-them/> chars 13011-13164: "A user might say that they’d recommend your product to a friend, but this doesn’t automatically mean that they found the product easy to use or navigate."

**C12** [HYPOTHESIS] A flow can post 91% task success and a strong usability score yet churn does not move, because the real problem sits at a different step, such as an empty first screen or an unexpected pricing wall. Watching a handful of replays of customers who churned, and looking for hesitation, locates the true problem faster than more happy-path testing.
  - S15 <https://resources.rework.com/guides/ux-designer-playbooks/ux-metrics-usability-success> chars 7606-7658: "The flow you measured succeeded; the journey failed."
  - S15 <https://resources.rework.com/guides/ux-designer-playbooks/ux-metrics-usability-success> chars 8271-8345: "Five churned-user replays will teach you more than fifty happy-path tests."

**C13** [DERIVED] Large replication projects found that a minority to roughly half of tested psychology findings held up: fewer than 40 percent of 97 attempts in 2015, about half of 28 findings in 2018, and two-thirds of 21 top-journal findings in 2018. Any website-aesthetics or first-impression claim resting on one small, surprising study should be presumed more likely than not to shrink or vanish, and you should run your own test on your own audience before committing.
  - S17 <https://www.psychologytoday.com/us/basics/replication-crisis> chars 3279-3593: "A landmark 2015 paper revealed that of 97 attempts to replicate previous research findings, fewer than 40 percent were deemed successful. Another large-scale project in 2018 tested 28 findings [dating](https://www.psychologytoday.com/us/basics/mating) from the 1970s through 20..."
  - _ledger: OBSERVED number(s) absent from verified spans: 21_

**C14** [DERIVED] Journals reward interesting and surprising results, and researchers have career incentives to publish often and flex their analysis to reach significance. This means striking claims, such as that a brief glance or simple tweak drives big behavior changes, are the very kind most likely to be inflated; priming and similar simple-intervention effects are named as ones that came into question on replication.
  - S17 <https://www.psychologytoday.com/us/basics/replication-crisis> chars 2774-2962: "Journals are incentivized to publish interesting and surprising findings. This leads to publication bias, the tendency to publish positive findings rather than studies that find no effect."
  - S17 <https://www.psychologytoday.com/us/basics/replication-crisis> chars 1304-1605: "A variety of findings have come into question following replication attempts, including well-known ones suggesting that certain types of [priming](https://www.psychologytoday.com/us/basics/priming), physical poses, and other simple interventions could affect behavior in surpri..."

**C15** [DERIVED] The field's own fixes are larger samples, preregistration, Registered Reports, and more replications. Evidence carrying these markers deserves more trust than a one-off small-sample result, so when a design-impact claim is offered, asking for these markers is a cheap filter.
  - S17 <https://www.psychologytoday.com/us/basics/replication-crisis> chars 9077-9316: "These include conducting more replications of emerging findings, relying on larger sample sizes, and leveraging thoroughly tested measures. Another is preregistration, delineating one’s hypothesis and study plans before conducting a study."

**C16** [DERIVED] The contents say first impressions form in milliseconds and shape bounce, but none identify when visitors who dislike a site still convert. The only hints are indirect: trust signals, value clarity and low checkout friction are judged in later stages, and prior positive experience with a brand softens the first look. So the design verdict is a filter that later stages can override, not a final decision, but this is inference rather than measured fact.
  - S20 <https://ecommercepsychology.com/the-neuroscience-of-first-impressions-you-have-50-milliseconds/> chars 11420-11639: "Past experiences also color the impression: if they had a good run with brand X, they might give brand X’s new site an immediate “thumbs up.” Without that prior positivity, they might be more critical in the first look."
  - S18 <https://www.linkedin.com/pulse/how-customers-evaluate-website-complete-guide-muhammed-adnan-oe6re> chars 2129-2247: "Without these, even a beautifully designed website can feel untrustworthy — particularly for unfamiliar or new brands."

**C17** [DERIVED] Snap appeal is driven by low visual complexity and high prototypicality, meaning familiar layouts with logo, navigation and content in expected places. Clutter is read as unfamiliar and possibly threatening, so a busy site with conventional structure may fare better than a sparse but unusual one. Preferences also vary by culture, age and personality, so one audience's clutter may be another's richness.
  - S20 <https://ecommercepsychology.com/the-neuroscience-of-first-impressions-you-have-50-milliseconds/> chars 4925-5124: "Research shows that sites with lower *visual complexity* and higher *prototypicality* (meaning they look familiar, following standard conventions) are judged as more appealing in that initial glance."
  - S20 <https://ecommercepsychology.com/the-neuroscience-of-first-impressions-you-have-50-milliseconds/> chars 10865-10956: "Western cultures might embrace white space, whereas some Asian markets like richer visuals."

**C18** [DERIVED] The quantified redesign results (a 35% conversion gain for a minimalist fashion retailer, a 50% rise in inquiries for a financial firm) are unnamed vendor anecdotes with no control or baseline, and the sources never examine visitors who disliked a site and bought anyway. Treat the 'ugly sites lose sales' claim as unproven for your own audience and measure it with your own test.
  - S19 <https://www.won.agency/insights/0-05-seconds-to-judge-your-website> chars 2636-2738: "A fashion retailer revamped their site with a minimalist design and saw a 35% increase in conversions."
  - S19 <https://www.won.agency/insights/0-05-seconds-to-judge-your-website> chars 2815-2952: "A financial services company invested in a professional design overhaul and gained a 50% boost in customer inquiries within three months."
