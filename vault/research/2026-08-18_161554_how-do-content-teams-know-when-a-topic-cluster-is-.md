# When Is a Topic Cluster Saturated?
## A field report on the signals content teams actually use — and the ones they only think they use

---

## 0. Read this first: what the evidence does and does not contain

**The honest headline:** the research corpus behind this report contains **no direct measurement of cluster saturation** — no marginal-return curve, no "articles per cluster" ceiling, no measured point at which the Nth article stops producing incremental clicks. Not one source measured the thing the question asks about.

What the corpus *does* contain is a set of **downstream symptoms** that teams treat as saturation proxies: dead-on-arrival posts, clicks falling while rank holds, keyword cannibalization, and infrastructure drag from page count. Teams do not detect saturation. They detect its **consequences**, after publishing, and infer backwards.

That gap is the single most important finding in this report, and everything below should be read against it. Where I extend beyond the evidence into a proposed measurement design, I mark it **[HYPOTHESIS][ANALYST-INFERENCE]** — those sections are my construction, not observed practice.

---

## 1. The four-signal stack teams actually run

Ordered by **detection latency** — how long after publishing the signal becomes readable. This ordering is my synthesis; the individual signals are sourced.

### 1.1 The 72-hour impression test (fastest signal)

**[OBSERVED][HIGH]** A blog post that earns **zero Google Search Console impressions in its first 72 hours after indexing has an 84% chance of never exceeding 50 monthly sessions**. Posts that earn at least one impression in that window reach their traffic peak **3.2× faster**. The reporting agency claims a **40% reduction in dead posts** after moving from monthly content reviews to 72-hour alerts.

**[OBSERVED][HIGH]** Context figure cited alongside it: an Ahrefs number that **61% of 2025 blog posts got zero organic traffic after 12 months**.

**What it buys you:** publishing volume becomes a portfolio of early-signal bets rather than a monthly hope. The intervention window — retitle, re-link internally, realign the keyword — is only open in those first days.

**Caveat I have to flag:** these figures come from a single agency source reporting on its own client base. The 84% / 3.2× / 40% triad is internally consistent but unreplicated. Treat the *direction* as strong and the *magnitudes* as one operator's numbers.

**Saturation relevance — [HYPOTHESIS][ANALYST-INFERENCE]:** if the zero-impression rate for new posts in a *specific cluster* climbs materially above the site baseline, that is the earliest available saturation reading you can get. The source does not propose this use; I am proposing it. It converts a per-post triage tool into a per-cluster diagnostic by simply segmenting the same alert.

### 1.2 Stable position, falling clicks (the signal your tooling hides from you)

**[VERIFIED][HIGH]** The most common modern failure mode is **traffic and conversions falling while average position barely moves**. A page can hold **position ~3.1** for its head term while **clicks drop 30–40% over six months**, because AI Overviews, ads and rich results absorb the clicks, and because the long-tail query mix underneath the page erodes.

**[VERIFIED][HIGH]** **Rank-tracking alerts watch head terms and therefore stay silent through this exact decline.** The loss only becomes visible when you compare **clicks, impressions and CTR at the individual page and query level** across fixed windows — last three months versus prior three months.

**[VERIFIED][HIGH]** Corroborating macro figure: an **11%+ five-year decline in traffic to top websites**.

**Evidence strength:** three of five sources independently describe stable-position-plus-falling-clicks as a distinct diagnostic pattern. This is the best-corroborated claim in the corpus.

**Operational consequence:** any saturation review that starts with a rank tracker is measuring the wrong instrument. The unit of analysis must be the **page × query × fixed-window** cell in Search Console, not the keyword's position.

### 1.3 The four-cause triage matrix (routing, not diagnosis)

**[VERIFIED][HIGH]** Two sources publish near-identical diagnostic matrices separating four causes by signal shape and scope:

| Cause | Fingerprint | Owner | Action |
|---|---|---|---|
| **Content decay** | Gradual decline confined to a cluster of related URLs | Editorial | Refresh / consolidate |
| **Algorithm / SERP shift** | Sharp change dated to a known update | SEO | Re-assess SERP composition |
| **Technical / tracking** | Sitewide or multi-channel drop | Engineering | Indexation, tracking audit |
| **Seasonality** | Predictable same-month-every-year pattern across a whole category | Nobody | **No fix at all** |

**[VERIFIED][HIGH]** Both sources gate action on **thresholds rather than any single bad month**: roughly a **20–30% sustained click or conversion drop over 4–8 weeks with position moving less than one place**; one states the alternative form as **25%+ click drop with 15%+ conversion drop**.

**Why this matters for saturation specifically:** the *cluster-confined gradual decline* row is the only one of the four that indicates a content-side problem. Misrouting the other three wastes writer time rewriting pages that were never the problem. A team without this matrix will read seasonality as saturation and cut publishing in a category that was going to recover on its own.

### 1.4 Cannibalization — the named mechanism for post-expansion decline

**[DERIVED][LOW]** The dominant mechanism named for decline *after* adding pages is **keyword cannibalization**: several pages target the same query, search engines **rotate them in and out** rather than settling on one, and both the new and the old page end up weaker.

**[DERIVED][LOW]** The prescribed remedy is to **merge weak pages into one authoritative page with permanent redirects** to preserve link equity, concentrating ranking power instead of splitting it.

**[DERIVED][LOW]** One operator's account: applying a **refresh-instead-of-publish** policy to an existing tech blog moved clicks from **1,865 to 20,230 over six months without publishing new articles**.

**Evidence quality — read carefully.** Three of four sources independently name cannibalization/dilution as the mechanism and consolidation as the fix, which is decent convergence *on the mechanism*. But the 1,865 → 20,230 figure is **a single uncontrolled before/after with no holdout**, spanning six months during which algorithm updates, seasonality and link acquisition all moved. An 11× lift attributed solely to "stopped publishing, started refreshing" is exactly the shape of a result that a confounder produced. Use it as an existence proof that refresh can beat publish; do not use it as an effect size.

**[DERIVED][LOW]** Consequence claimed: a flat or falling traffic line should **not** be read as "we need more posts." It can be a signal that existing pages are competing with each other, and that the content budget should move from new production to consolidation and refresh.

---

## 2. The gate that runs *before* publishing: the intent test

**[DERIVED][LOW]** The corpus converges on **intent, not keyword coverage**, as the test separating additive pages from cannibalizing ones. A review, a comparison table and a buying guide **can coexist** because they answer different questions; **three pages chasing the same question will fight**.

**[DERIVED][LOW]** The named failure pattern is **reactive page creation** — one page per new idea, campaign or keyword — versus **intentional expansion** tied to genuinely distinct services, audiences or geographies.

**[DERIVED][LOW]** The practical filter stated: **if you cannot state what a proposed page does that an existing page cannot, deepen the existing page instead.**

**Evidence note:** two independent sources state the same distinction in different vocabulary — one framing it as *informational vs commercial vs navigational* intent, the other as *intentional vs reactive* expansion — and neither derives from the other. That independence is worth something. But both are prescriptive assertions with **no measurement behind them**; nobody in the corpus tested a cohort of intent-distinct pages against a cohort of intent-duplicate pages. Rated LOW for that reason, not because the reasoning is weak.

**This is the closest thing in the corpus to an actual saturation definition:** *a cluster is saturated when no proposed page can answer a question the existing pages cannot.* That is a qualitative editorial test, applied per-brief, and it is the only forward-looking gate available. Everything else in this report is retrospective.

---

## 3. The routes that have nothing to do with what the pages say

**[DERIVED][LOW]** Content volume degrades rankings through mechanisms unrelated to content quality:

1. **Database and media bloat** slowing page load enough to hurt **Core Web Vitals across the whole site**.
2. **Finite crawl budget** spent on low-value new pages, so important pages get **recrawled less often**.

**[DERIVED][LOW]** The effect is described as **non-linear** — negligible at the first hundred pages, significant at thousands.

**[DERIVED][LOW]** Consequence: a sitewide drop after an expansion can be an **engineering** problem billed to the developer, not an **editorial** problem billed to the writers.

**Evidence quality is thin and I will not dress it up.** This comes from **one source**, with **no measured figures**, and **no corroboration** anywhere else in the corpus. The mechanisms are individually well-established in general SEO practice, but as stated here — particularly the non-linearity claim and the "hundreds vs thousands" threshold — they are **asserted, not demonstrated**. Do not build a publishing-freeze decision on this row alone. Do use it as a cheap pre-check: measuring CWV and crawl stats costs an hour and can save a quarter of misdirected editorial work.

---

## 4. Consolidated decision protocol

Synthesis of the above into an operating procedure. The **signals and thresholds are sourced**; the **sequencing and the cluster-level segmentation are mine** — **[HYPOTHESIS][ANALYST-INFERENCE]**.

| Step | Question | Instrument | Threshold | Verdict |
|---|---|---|---|---|
| **0** | Is this cluster seasonal? | GSC, YoY same-month | Same pattern in prior years | **No action** — not saturation |
| **1** | Sitewide or cluster-confined? | GSC, all-URL vs cluster | Sitewide → engineering | Route away from editorial |
| **2** | Dated to a known update? | GSC + update calendar | Sharp step change | Route to SEO |
| **3** | Clicks falling, position flat? | GSC page×query, L3M vs P3M | **20–30% clicks over 4–8 wks, position <1 place** | Decay confirmed |
| **4** | Are our own pages rotating? | GSC query→page mapping | Multiple URLs alternating on one query | **Cannibalization → consolidate + 301** |
| **5** | New posts landing dead? | GSC 72h impressions | Cluster zero-impression rate > site baseline | **Saturation signal** |
| **6** | Does the next brief add intent? | Editorial review | Cannot state what it does that no existing page does | **Kill the brief, deepen instead** |

**The stop rule that falls out of this:** stop adding to a cluster when **(5) new entries land without impressions at an above-baseline rate** *and* **(6) briefs can no longer clear the intent test** *and* **(4) existing pages already rotate against each other**. Any one alone is ambiguous; all three together is as close to a saturation determination as the evidence supports.

---

## 5. What nobody in the corpus measured — the gaps, named

An honest gap is a finding. These are the holes:

| Gap | Why it matters |
|---|---|
| **No marginal-return curve** | Nobody plotted incremental clicks per additional article per cluster. The entire question is a curve; the corpus contains no curve. |
| **No holdout or control** | Every before/after (notably 1,865 → 20,230) is uncontrolled. Confounders are unpriced. |
| **No cluster-size data** | Not a single figure for "articles per cluster" at which returns turned. |
| **No definition of cluster boundary** | "Cluster" is used throughout without an operational definition. Two teams will draw different boundaries and get different saturation answers from the same site. |
| **No AI-Overview-era baseline** | The 30–40% click loss at stable position implies the *entire* return curve shifted down. Pre-2024 saturation heuristics may be measuring a different economy. |
| **Single-source dependencies** | The crawl-budget/CWV mechanism, the 84% dead-post statistic, and the 11× refresh result each rest on one source. |

---

## 6. Measurement designs the corpus does not contain

All of this section is **[HYPOTHESIS][ANALYST-INFERENCE]** — my proposals, unvalidated, offered because you asked for what you hadn't thought of.

1. **Cohort survival curves per cluster.** Group posts by publish month and cluster; plot the share still above 50 sessions/month at 3, 6, 12 months. A cluster whose recent cohorts survive at a falling rate is saturating, and you see it a full quarter before aggregate traffic moves.

2. **Marginal impression yield.** For each cluster, regress cumulative cluster impressions against cumulative article count. The second derivative is the saturation signal. This is the missing curve; it is computable from Search Console exports alone.

3. **Query-space coverage ratio.** Count distinct queries the cluster receives impressions for, divided by article count. When adding an article no longer expands the distinct-query set, the cluster has stopped acquiring surface area — it is only re-dividing what it already has.

4. **Rotation entropy as a cannibalization metric.** For each query, measure how many of your URLs Google has served over 90 days. Entropy above ~0 on high-value queries is the machine-readable form of the rotation the sources describe qualitatively.

5. **Deliberate publishing holdouts.** Pick two comparable clusters; freeze publishing in one for a quarter. This is the only design in this list that produces causal evidence, and it is cheap. The corpus's biggest weakness — no controls — is fixable by any team willing to not write ten articles.

6. **Internal-link dilution index.** Track internal links per cluster page over time. Adding pages without adding links mechanically dilutes each page's internal authority; this is measurable before rankings move.

7. **Log-file crawl share per cluster.** Directly tests the crawl-budget mechanism the single source asserts without evidence. Turns a LOW-confidence claim into a measured one for your specific site.

---

## 7. The long view: what publishing history says about "saturation"

The corpus includes a second, historically-grounded strand. It does not answer the tactical question, but it reframes it, and the reframe is the more valuable finding.

### 7.1 Volume was never the moat — format was

**[VERIFIED][HIGH]** The publishers with the longest runs are identified by a **structural first, not by topic depth**:

- **The Saturday Evening Post** (1821–1969) pioneered **cover artwork** and ran recognizable names — Rockwell, Fitzgerald.
- **Life** reached **a million circulation within weeks** of its 1936 launch on the strength of a **photojournalism format**.
- **Simon & Schuster**, founded 1924, now ~**2,000 titles a year**, is credited with **returns-for-credit for booksellers**, the **mass-market paperback via Pocket Books (1939)**, the **six-day "instant book" (1945)**, and the **first major-author ebook (2000)**.

**[VERIFIED][HIGH]** Sustained volume **followed from** owning a format or channel competitors had to copy. Two independent contents — a media-history chapter and the Simon & Schuster corporate history — each attribute multi-decade output to named format/distribution firsts rather than subject specialisation.

**Translation to the question:** a competitor publishing 400 articles in your cluster is evidence they own a distribution mechanism, not evidence the topic supports 400 articles. Auditing them for **format and channel** rather than **topic coverage** is the higher-yield move.

### 7.2 Underpricing the reader was the growth lever

**[DERIVED][HIGH]** The magazines that scaled did **not** win by charging more. **McClure's cut its cover price to 15¢ in 1893**, **Cosmopolitan to 12.5¢**, **Munsey's to 10¢**. Munsey estimated the magazine-buying public grew from **250,000 to 750,000 between 1893 and 1899**.

**[DERIVED][HIGH]** Selling **below production cost** worked because larger circulation let them **raise advertising rates**; by **1900 advertising was the core of the business**, occupying **nearly half the content** of some women's titles.

**[DERIVED][HIGH]** Consequence: when content has a **second revenue payer**, deliberately underpricing the reader is the correct move, not a concession. The flywheel being built is **audience-size × advertiser-value**, not price × volume.

**Relevance, flagged as my inference — [HYPOTHESIS][ANALYST-INFERENCE]:** "Is this cluster saturated?" is the wrong question if the cluster's job is audience acquisition for a second payer. A cluster saturates *for direct conversion* long before it saturates *for reach*. Teams should ask which flywheel a cluster feeds before applying any of the thresholds in §4.

### 7.3 Format dominance is time-boxed — the sharpest warning in the corpus

**[DERIVED][HIGH]** Format dominance is **time-boxed rather than permanent**. The picture magazines all died in a narrow window: **Look ran 1937–1971**, **Life 1936–1972**, taking their imitators — **Focus, Peek, Foto, Pic, Click** — with them. **The Saturday Evening Post stopped in 1969** after nearly 150 years.

**[DERIVED][HIGH]** The **1830s cost decline** that let mass magazines exist was an **external input, not an achievement** of the publishers who exploited it.

**[DERIVED][HIGH]** Practical consequence: a rival's decade-long volume tells you a **distribution economics window is open**, not that it will stay open. Entry decisions should be priced against **how long that window has already been running**.

**Evidence note, stated plainly:** the closure dates and imitator titles are in the sources; **the conclusion that format windows close together is drawn by the analysis, not by the contents themselves.** That inferential step is mine and the corpus's — treat the dates as fact and the lesson as interpretation.

**The uncomfortable read-across — [HYPOTHESIS][ANALYST-INFERENCE]:** the 30–40% click loss at stable position (§1.2) and the 61% zero-traffic rate (§1.1) have the shape of a **window closing**, not a cluster filling. If that is what is happening, per-cluster saturation analysis is optimising inside a format — the SEO article — whose economics are being externally repriced by AI Overviews, exactly as photojournalism's were repriced by television. The imitators died *with* Life, not before it. Under that reading, the highest-value question is not "is this cluster saturated" but "how long has this format's window been open, and what is the next format." I flag this as speculation. It is consistent with every observed figure in the corpus, and it is not proven by any of them.

---

## 8. Bottom line

- **Teams do not detect saturation directly. They detect cannibalization, decay and dead-on-arrival posts, and infer.** **[ANALYST-INFERENCE]** on the framing; the underlying signals are **[VERIFIED][HIGH]** to **[DERIVED][LOW]**.
- **The single best-evidenced operational change** is to stop using rank tracking as the early warning and move to page×query click/impression/CTR comparisons across fixed windows — **[VERIFIED][HIGH]**, three independent sources.
- **The fastest available signal** is the 72-hour impression check, segmented by cluster — **[OBSERVED][HIGH]** for the signal, **[HYPOTHESIS]** for the cluster segmentation.
- **The only forward-looking gate** is the intent test: if a brief cannot state what it does that no existing page does, the cluster is saturated for that brief — **[DERIVED][LOW]**, prescriptive and unmeasured, but independently stated by two sources.
- **The thresholds worth writing into a runbook**: 20–30% sustained click drop over 4–8 weeks with position moving under one place; or 25%+ clicks with 15%+ conversions — **[VERIFIED][HIGH]**.
- **Check the infrastructure before blaming the writers** — **[DERIVED][LOW]**, single source, no figures, cheap to verify yourself.
- **And price the format, not just the cluster** — **[DERIVED][HIGH]** on the historical record, **[HYPOTHESIS]** on the read-across to search in 2026.

## Contradicciones detectadas (6)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [3] afirma: Post-expansion decline is dominantly caused by keyword cannibalization, and the remedy is merging weak overlapping pages into one authoritative page with permanent redirects. · Fuente [4] afirma: Pages targeting the same keyword space coexist fine as long as each serves a distinct search intent, so the operative filter is intent-differentiation rather than page-count consolidation.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Both can be read as compatible in principle, but as stated they prescribe opposite first moves on an overlapping cluster — [3] says merge and redirect, [4] says keep them if intents differ — so before consolidating, check whether the overlapping pages differ by intent, and treat the conflict as unresolved when they overlap on keyword but plausibly differ on intent.

**CONTRADICCIÓN** — Fuente [3] afirma: Traffic decline after publishing expansion is primarily a content-relationship problem (cannibalization) fixed editorially by consolidation and refresh. · Fuente [5] afirma: Volume-driven decline runs through non-content routes — database/media bloat hurting Core Web Vitals and crawl budget diverted to low-value pages — making it an engineering problem, not an editorial one.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: [5] explicitly scopes its mechanism as non-linear and material only at thousands of pages while [3] names no scale, so treat cannibalization as the default hypothesis for small-to-mid libraries and site performance/crawl load as the first check on large ones; neither source rules the other out, and the sources give no test to arbitrate at intermediate scale.

**CONTRADICCIÓN** — Fuente [4] afirma: Whether a new page helps or hurts is decided by whether it serves an unserved search intent — a content-semantic test. · Fuente [5] afirma: Page volume degrades rankings through routes that have nothing to do with what the pages say, so content quality and intent are not the operative variable.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The intent filter in [4] governs the commissioning decision for an individual page while [5] governs the aggregate cost of many pages, but as stated they disagree about whether the content of a marginal page is the relevant variable at all — cannot be resolved from these sources, both being DERIVED/LOW.

**CONTRADICCIÓN** — Fuente [0] afirma: A 72-hour impressions window is sufficient to decide whether a newly published post is worth fixing or writing off, with an 84% failure probability attached to a zero-impression first 72 hours. · Fuente [2] afirma: Action should be gated on sustained thresholds — roughly 20–30% drops over 4–8 weeks — precisely because a single bad measurement window is not a reliable signal.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: [0] concerns new-publication triage where no baseline exists and [2] concerns decline diagnosis on established pages with a baseline, so apply the 72-hour rule only to first-publication decisions and the 4–8 week thresholds only to existing-page declines — but note the two encode opposite stances on how much a short window can tell you, and [0] rests on a single unreplicated agency source.

**CONTRADICCIÓN** — Fuente [7] afirma: Owning a format or distribution mechanism is the durable asset that produced multi-decade publishing runs, so that is what should be invested in. · Fuente [8] afirma: Format dominance is time-boxed and expires — the picture magazines and their imitators all died within a narrow window — so a format-based position is not defensible and should be priced against how long its window has already run.
El conflicto NO está resuelto. Explicación probable: distinto año o periodo (TIMEFRAME).
Para el operador: [7] measures the asset over the decades a format is ascendant while [8] measures over the window's close, so read format ownership as durable-but-expiring: it explains past longevity without licensing a claim of future defensibility, and the sources give no method for estimating remaining window length.

**CONTRADICCIÓN** — Fuente [6] afirma: The cover-price cut plus advertising flywheel was a deliberate and correct strategic move that publishers can replicate when a second revenue payer exists. · Fuente [8] afirma: The 1830s cost decline that made mass magazines viable was an external input rather than an achievement of the publishers who exploited it, so the same economics were a window rather than a strategy.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The disagreement is over attribution — whether the mass-magazine outcome credits publisher decisions or exogenous printing economics — and it cannot be settled from these sources; an operator should treat the underprice-for-advertising move as conditional on the underlying cost environment persisting rather than as an independently replicable lever.

## Sources

- <https://blog.theseoengine.com/blog-traffic-analytics-the-measurement-framework-that-separates-growing-blogs-from-expensive-journals>
- <https://www.singlegrain.com/content-marketing-strategy-2/how-to-identify-content-that-quietly-lost-traffic-without-ranking-drops/>
- <https://www.singlegrain.com/content-marketing-strategy-2/how-to-identify-high-value-content-decay-before-rankings-drop/>
- <https://analytify.io/how-to-fix-content-decay-using-google-analytics-4/>
- <https://www.clicklaboratory.com/content-analytics/content-analytics-metrics/>
- <https://whitelabelcoders.com/blog/why-did-my-rankings-drop-after-adding-more-content/>
- <https://digitaledge.org/why-more-pages-doesnt-always-mean-a-better-website/>
- <https://www.skool.com/ai-seo/about>
- <https://crunchwiser.com/content-optimization/>
- <https://link.springer.com/chapter/10.1007/978-3-030-28592-0_5>
- <https://textbooks.whatcom.edu/mediaandculture/chapter/5-2-history-of-magazine-publishing/>
- <https://wsu.pressbooks.pub/com101/chapter/5-2-history-of-magazine-publishing/>
- <https://courses.lumenlearning.com/suny-massmedia/chapter/5-2-history-of-magazine-publishing/>
- <https://www.simonandschuster.biz/p/corporate-history/>

## Run metadata

- **Prompt:** how do content teams know when a topic cluster is saturated and adding more articles stops helping
- **Depth / breadth:** 1 / 4
- **Queries used:** 4 (budget 4)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 803.9 s
- **Errors during run:** 5
- **Started at:** 2026-08-18T14:15:54Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×2, D_VENDOR×1, UNKNOWN×14 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 1, VERIFIED 3, DERIVED 5 · 3 label(s) demoted by the evidence gates
- **E4 contradictions:** 6 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, D_VENDOR, UNKNOWN — _what measurable signals show up in analytics when a site keeps publishing on one subject a_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _why does adding more pages about the same subject eventually cause a site's existing pages_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families UNKNOWN — _what happens when a team consolidates or deletes underperforming articles on a subject and_
- `THIN` / HIGH [COUNTEREXAMPLE] — 5 source(s), families B_ACADEMIC, UNKNOWN — _which publishers kept producing large volumes of content on the same subject for years and_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.doubledome.com/blog/web-design/website-optimize-...': page-fetch: https://www.doubledome.com/blog/web-design/website-optimize-strat/: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `extract_learnings: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-08-18. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`

</details>
