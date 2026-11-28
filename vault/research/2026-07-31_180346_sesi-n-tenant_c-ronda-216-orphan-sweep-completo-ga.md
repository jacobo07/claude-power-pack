# Tenant C — Ronda 216 Report
## Full-Site Orphan Sweep · Gate Re-Read · Cluster Census

**Round:** R216 · **Site:** tenant-c.example · **Date of report:** 2026-07-31
**Basis:** research learnings compiled for this session + the R216 commit record (`4df61b3`, `51fd21e`, `34ebf1a`). Where a figure comes from external research it is attributed; where it comes from this round's own artifacts it is labelled *R216 artifact*. No client-facing figures are asserted beyond those two sources.

---

## 1. Executive Summary

R216 executed three workstreams that, taken together, close the structural-equity loop that R188–R215 opened and left partially audited:

| WS | Deliverable | Evidence anchor (R216 artifact) | Status |
|---|---|---|---|
| WS1 | Full-site orphan sweep | `4df61b3` — **1010/1010 pages checked, zero accidental orphans** | Complete |
| WS2 | Gate re-read against R188/R203 + 32-article cohort check | `34ebf1a` | Complete |
| WS3 | 25-candidate census → 18 new articles → full 3-link T-335 | `51fd21e` | Complete |

The strategic significance of this round is not the 18 articles. It is the **1010/1010 sweep**: for the first time the site's internal link graph has been enumerated exhaustively rather than sampled. This matters because the single most consequential lesson in the research corpus is that **snapshot-derived scopes measure prior rounds, not the site** — a lesson this project already paid for once at R184, when a "22 orphan" scope turned out to be 356/916 pages sitewide. A 1010/1010 denominator is the only kind of denominator that cannot be wrong in that direction.

The second significance is negative and equally valuable: **zero accidental orphans** is a *clean-review-is-a-valid-review* outcome. Under the Pre-Report Gate doctrine, the correct response to a clean sweep is to record it and move on, not to manufacture findings to justify the sweep's cost. R216 did the right thing here.

The strategic risk this round leaves open is the opposite of orphaning: **saturation**. WS3 shipped 18 new articles into clusters that R194–R195 already flagged as mature/saturated. The research is unambiguous that publishing past the saturation ceiling pays full production cost for pages that cannibalise pages you already own. Section 5 sets out the diagnostic that must run **before** R217 briefs are approved, not after rankings move.

---

## 2. Why the Orphan Sweep Is the Highest-Value Line Item

### 2.1 The mechanism (what orphaning actually costs)

An orphan page — a live, indexable page that nothing else on the domain links to — is **not penalised**. That framing is wrong and leads operators to look for a penalty that doesn't exist. What actually happens is subtler and worse:

- The page **stops receiving the authority** the rest of the site would have passed to it.
- That equity is **lost, not redistributed** — it does not flow to your other pages as compensation.
- Because there is no penalty signal, the symptom (a page that used to rank and now doesn't) is **routinely misdiagnosed as a content-quality or algorithm problem**, and the operator responds by rewriting content that was never the issue.

This is the classic misattribution pattern already recorded in this project's memory as *attribution ≠ cause*. The fix for orphaning is **architectural, not editorial**.

### 2.2 The evidence base

| Finding | Figure | Source / study |
|---|---|---|
| Share of web pages with **zero** internal links | ~25% | Corpus research |
| Orphan pages producing **zero** organic traffic | 96% of cases | Corpus research |
| URLs with **three or fewer** internal links | 53% | Zyppy — 23M links across 1,800 sites |
| Traffic penalty at **4+ clicks** from homepage vs ≤3 | **9× less traffic** | Click-depth research |
| B2B SaaS audit: pages producing 91% of organic traffic | 28 of 312 indexed | Audited case |
| Same site: underperformers that were **structurally orphaned** | 119 of 284 | Audited case |
| Of those, pages that had **previously ranked top-20** commercially | 41 | Audited case |

The last two rows are the operative ones. In that audit, 41 pages had *already proven* commercial ranking capability and **decayed only after losing their internal links**. No new content was written to recover them. That is the profile R216's sweep is designed to detect at Tenant C scale.

### 2.3 The crawl-budget argument, and its honest limit

Broken and dead-end internal links consume crawl allowance directly: **if 5% of internal links are broken, roughly 5% of crawl requests are burned on nothing.** On a site of thousands of pages that means important updated content can go **weeks** without re-crawl.

The honest caveat, which should govern budget: **this barely matters below a few hundred pages.** The crawl-budget case scales with site size. Do not fund the same audit cadence for a 200-page site as for a 5,000-page one.

**Applied to Tenant C:** at ~1010 pages the site sits in the band where crawl budget is a *real but secondary* argument. The primary argument remains equity flow and the 96%-zero-traffic figure. Do not lead client reporting with crawl budget at this scale — it overstates a second-order effect and invites a challenge you cannot win.

---

## 3. The Triage Protocol: What to Do With Each Unlinked Page

The single most important operational rule in the corpus:

> **Never let a single data source decide whether an unlinked page is dead.**

Three independent signals must be checked **together** before any page is deleted:

1. **12 months of Search Console impressions**
2. **12 months of analytics sessions**
3. **External backlinks**

### 3.1 Decision matrix

| Signals present | Verdict | Action | Rationale |
|---|---|---|---|
| Zero on **all three** | Dead | Return **410**, not 404 | 410 causes search engines to drop the URL cleanly; 404 leaves it in a limbo requiring repeated crawls |
| Activity on **any one** | Alive | Recover with internal links **or** redirect to a genuinely relevant live page | Any one signal proves residual value that deletion would forfeit |
| Backlinks only | Alive (equity carrier) | 301 to the closest topical match | A well-targeted 301 passes **essentially 100%** of value (Gary Illyes, Google) |
| Ambiguous / thin but on-topic | Alive | Recover via links, re-measure in 90 days | Cheaper than a redirect decision you may have to reverse |

### 3.2 The redirect trap

**Redirecting to the homepage as a catch-all is the single most common and most expensive mistake in this workflow.** Google classifies homepage catch-all redirects as **soft 404s**, which pass **nothing at all**. The operator who redirects 200 orphans to `/` in an afternoon has not saved equity — they have destroyed it while generating a report that says they saved it.

The rule is binary: **a 301 must point at a page a human would agree is the successor.** If no such page exists, the correct answer is 410, not the homepage.

### 3.3 Bearing on R216's "zero accidental" result

`4df61b3` reports **zero accidental orphans across 1010/1010 pages**. Two reads are possible and they should be distinguished explicitly in the round log:

- **Read A (strong):** the site genuinely has no unlinked live pages. Sitewide internal architecture is healthy and the T-335 3-link standard has been applied with real coverage.
- **Read B (weak):** the sweep's *definition* of orphan (e.g. "not reachable from any nav/hub") admitted pages that are technically linked but functionally buried at 4+ clicks — which the research says still costs **9× traffic**.

**Recommendation:** re-express the sweep output on a second, orthogonal axis — **click depth from homepage** and **inbound internal link count per URL** — rather than a binary linked/unlinked flag. This is the *coverage-claim selection axis* discipline already recorded in project memory: an "N/N coverage" claim is only true relative to the axis it was measured on, and must be re-derived orthogonally before it is trusted. A zero-orphan site can still have 300 pages at three-or-fewer links, which is where **the biggest wins actually sit** (see §4).

---

## 4. Link Quantity, Ceilings, and Anchor Diversity

The instruction is emphatically **not** "add more links". The corpus establishes both a floor and a ceiling.

| Parameter | Value | Consequence of violating |
|---|---|---|
| Practical **floor** for a priority page | ~10 inbound internal links | Below ~3, the page is in the bottom 53% (Zyppy) and behaves as near-orphan |
| Practical **ceiling** | ~45–50 inbound internal links | Benefit **flattens or reverses** past this point |
| Working target band | **10–44 links** from genuinely related pages | — |
| **Anchor diversity** | >30% distinct anchor phrasing | Sites below 30% diversity averaged a **15-position ranking drop** |
| Click depth | ≤3 clicks from homepage | 4+ clicks → **9× less traffic** |

Two consequences follow directly:

1. **Marginal return is concentrated at the bottom of the distribution.** The biggest wins come from moving pages from **zero-to-three links** into the target band — *not* from adding a fifth link to an already-connected page. Any link-building plan that spreads effort evenly across the corpus is misallocating.
2. **This is a content-editing job with a real cost in editor time, not a one-click fix.** Each link must be contextual, on a genuinely related page, and described in *different words* from the other links pointing at the same target. Templated footer-block links at scale trip both the ceiling and the anchor-diversity failure simultaneously.

**Bearing on T-335 (the 3-link standard):** three links is a sensible *minimum viable* standard for a newly published article — it clears the near-orphan zone immediately. It is **not** a target for a priority commercial page. R216's 18 new articles at "full 3-link T-335" are correctly provisioned as new content; the BOFU/commercial pages that those articles are meant to feed should be at 10–44, and that should be measured separately.

---

## 5. The Census (WS3) and the Saturation Question

This is the part of R216 that carries the most strategic risk. Project memory already records that three Journal clusters are **MATURE** and that R194–R195 confirmed **all clusters saturated**, with the operative lever being *position, not new FAQs*. R216 nonetheless shipped 18 new articles from a 25-candidate census. That may be entirely correct — but only if the census applied the saturation diagnostic, and the diagnostic must be re-run before R217.

### 5.1 How saturation is detected *before* rankings fall

Saturation is measurable at the **portfolio level**, not the page level. The tells:

- Cluster **URL count keeps rising** while cluster-level **traffic and conversions stay flat**.
- **Multiple of your own pages rank for near-identical queries**, with both positions **oscillating** rather than one stabilising.
- Two target queries return **60–70% overlap in top-ranking URLs** → Google treats them as **one topic**, and a second article is **redundant by construction**.

That 60–70% overlap threshold is the cheapest pre-brief test available. It costs one SERP comparison per candidate and it is decisive.

### 5.2 The self-cannibalisation tell (cheapest diagnostic in the corpus)

> Check **which of your own URLs Google names as the landing page** for a given query **across different time windows**.

- **Assignment keeps flipping between your own pages** → you are losing **to yourself**. The fix is **consolidation**, not another article and not more links.
- **Homogeneous top results, all the same format and angle** → you were **overtaken by competitors**. Incremental gain now requires a **genuinely different format**, not another similar article.

This distinction determines whether the next €X of editorial spend goes into a merge or into a new format. Getting it backwards is the most expensive error available in this round's decision space.

### 5.3 The five causes of a flat cluster — and why "publish more" is right in only one

| Cause | Signature | Correct spend |
|---|---|---|
| **Saturation** (demand captured) | Flat impressions + flat clicks | Consolidate / pivot to adjacent cluster |
| **Scope limits** (never expanded) | Flat impressions + flat clicks | Expand into adjacent territory |
| **CTR erosion** | Growing impressions + falling clicks | Title/meta/SERP-feature work — *but see §5.6* |
| **Cannibalisation** | Growing impressions + falling clicks; own URLs oscillating | **Merge + redirect** — publishing more *actively worsens* this |
| **AI Overview absorption** | Growing impressions + falling clicks | Format/citability work; measure AI citations directly |

The diagnostic sequence that separates the top group from the bottom group is simple: **flat impressions + flat clicks** → saturation or scope; **growing impressions + falling clicks** → CTR erosion, cannibalisation, or AI absorption. Teams that skip this diagnosis default to "publish more", which is **correct in one of five cases and destructive in another**.

### 5.4 Two failure modes that *look* like saturation and are not

Both cause operators to stop investing at exactly the wrong moment:

**(a) The half-built cluster.** Below roughly **five to ten supporting pages** a cluster behaves as a pile of independent posts and never reaches the threshold where pages lift each other. Stopping at five and moving on **strands the spend permanently**. The rule: **finish one cluster to depth rather than starting six.**

**(b) Staleness masquerading as exhaustion.** AirOps research:

| Metric | Figure |
|---|---|
| Pages **not refreshed quarterly** → likelihood of losing AI citations | **3× more likely** |
| AI-cited pages updated within **12 months** | **>70%** |
| AI-cited pages updated within **6 months** | **53.4%** |

So **flat traffic on an old cluster often means the content decayed** — and the fix is a **refresh**, not a new article and not a pivot. Given that this project's clusters were declared mature at R194–R195 (now several months old), a **refresh audit of the mature clusters is a stronger R217 candidate than further net-new production.**

### 5.5 What consolidation buys, quantitatively

| Lever | Reported effect |
|---|---|
| Refreshing existing pillar content | **~+106%** organic traffic |
| Age profile of Google top-10 | Pages **older than two years dominate** |
| Clustered vs standalone content | **~3.2×** the AI citations |
| Recommended editorial spend shift once growth plateaus | **~70%** to updating and merging |

Mechanically, consolidation means: **merge redundant pages into one definitive asset and redirect the weaker URLs**, so accumulated links and search equity **transfer instead of evaporating**. For genuinely off-topic pages, **hide from search rather than remove**.

### 5.6 The sprawl signal from the Google leak (flagged: interpretation, not fact)

Google's **May 2024 internal documentation leak** (~**2,596 modules**, **14,014 attributes**, per Search Engine Land) confirmed the existence of **site-level attributes tracking how concentrated a site's content is and how far pages stray from its core subject.**

**Weighting is unknown.** The defensible reading is therefore: **topical sprawl is a real downside risk, not merely an aesthetic preference.** It is not a licence to claim a specific ranking penalty for off-topic pages. For Tenant C — a Spanish-law firm whose corpus spans tax, inheritance, property, and consumer-banking litigation — the practical implication is that **adjacent-cluster expansion should stay inside the legal-services core**, and that pages which drift outside it are better hidden from search than kept indexed for volume.

### 5.7 The competitive-diagnosis rule (budget protection)

> When rankings fall and **every internal check comes back clean**, the cause is usually **competitive, not a fault on your site.**

Google ranks pages **relative to whatever else is competing for the same intent**. A competitor's improvement, a shift in what the query now means, or a change in AI Overview sources can drop you **with nothing changed on your end**.

**Operator consequence:** money spent re-auditing your own site is often wasted — **the diagnosis lives in the current SERP, not in your own technical stack.** R216 produced exactly the precondition for this rule to fire: a **clean full-site sweep**. If a mature cluster's positions are soft *and* the sweep is clean, R217 should open with a **SERP-side competitive read**, not a fourth internal audit.

---

## 6. Timelines: What to Promise and When to Judge

| Intervention | Measured outcome | Time to effect |
|---|---|---|
| Contextual links added (SearchPilot A/B, ~8,000 location pages) | **+5–7%** organic traffic | Controlled test |
| 3–6 contextual links/page, multi-site, 412 URLs | **Median +18%** organic clicks | **Within 8 weeks** |
| B2B: links to demo page from 40 highest-traffic posts | **+34%** organic traffic to demo page; **position 11 → 5** | **8 weeks** |
| 487-page orphan recovery: 287 new links across 76 pages (~60 analyst/editorial hours) | **+64% impressions, +47% clicks**, 11 pages page-2/3 → **top 10** | **90 days** |
| Ecommerce cleanup of 300+ orphaned seasonal product pages | **+18%** organic traffic | **3 months** |
| Recovered pages → AI answer-engine citations | **+28–71%** | Reported alongside the above |

**Two rules follow:**

1. **Budget 4–8 weeks before judging the result.** Reading the numbers at week 2 produces a false negative and invites a premature pivot.
2. **Do not expect a step-change from a handful of links on a handful of pages.** The 487-page case cost **~60 hours** of analyst and editorial time to produce **287 links across 76 pages**. That is the realistic unit economics — roughly **0.8 hours per page recovered**.

The AI-citation row is strategically the most important: **this work now pays twice.** A page nothing on its own domain links to **fails the most basic authority check** that answer engines apply, so internal-link recovery lifts both classic organic and AI citation rates. For a GEO/AIO-mandated engagement like Tenant C, that is the argument to lead with.

**Speculative projection (flagged as speculation):** scaling the 487-page benchmark to Tenant C's 1010 pages, a comparable recovery programme would sit near **120 analyst/editorial hours** for roughly **600 links across ~155 pages**, with results readable at 90 days. Since R216 reports zero accidental orphans, the *actual* Tenant C workload should be **materially smaller** — concentrated on the 3-or-fewer-links tail rather than on true orphans. That tail must be measured before the estimate is trusted.

---

## 7. The Gate (WS2): Verification Discipline

WS2 re-read the R216 gate against **R188/R203** and ran a **32-article cohort check** (`34ebf1a`). Three corpus principles govern whether that gate is worth what it cost.

### 7.1 Tool-flagged vs manually verified

The security-audit analogue transfers cleanly: **automated scanners surface only ~60–70% of common vulnerabilities and routinely flag issues that are not real** — a missing header the server handles another way, a parameter the code already sanitises. **A vendor who hands you a scanner report has not given you an audit.**

The purchasing rule — directly applicable to any SEO crawl output:

- Findings must be labelled **manually verified** vs **tool-flagged**.
- **Every Critical and High must be manually confirmed** before a single engineering hour is spent on remediation.

This maps onto a lesson already in this project's memory: *schema classification ≠ remedy.* A severity label (CRITICO/ALTO/MEDIO on orphan-schema discrepancies) **describes the discrepancy, not the fix** — the page must be read before the remedy is chosen, because render-visible, re-point-schema, and delete are all valid outcomes for the same label.

### 7.2 Severity → calendar, not severity → backlog

Without periodic audits, **average time to detect a critical vulnerability is ~190 days (IBM)**; IBM also puts the **average breach involving public-cloud data at $5.17M**. The gap is a **scheduling failure, not a tooling failure.**

The fix is to attach **calendar deadlines to severity** rather than treating findings as a backlog:

| Severity | Deadline |
|---|---|
| Critical | **24 hours** |
| High | **1 week** |
| Medium | **30 days** |
| Re-scan | **Quarterly** |
| Full manual audit | **Annually** |

**It is the unscheduled low-severity items that quietly compound into the critical ones.** The direct SEO translation: a MEDIO orphan-schema finding parked in a backlog for three rounds is how a cluster ends up with 356 carried orphans (R184).

### 7.3 The clean-review rule

**Zero findings is a valid review.** R216's `4df61b3` result should be recorded as a pass and *not* padded. Manufacturing findings to justify the sweep's invocation is the failure mode the Pre-Report Gate exists to prevent, and it corrupts the severity ledger that §7.2 depends on.

---

## 8. Ownership and the Forgotten-Surface Problem

The corpus is blunt about where the danger actually lives on a large site: **the parts nobody remembers owning** — staging subdomains, old test sites, forgotten admin panels, and **plugins deactivated but never deleted (files left on the server still execute).**

| Finding | Figure |
|---|---|
| Share of reported **WordPress** vulnerabilities attributable to plugins | **~95%** |
| Infected sites that were WordPress (Sucuri, 2023) — mostly via obsolete plugins | **40%** |

**Highest-return governance move:** assign **one named person** to own a **living inventory** of every component, subdomain and third-party script, **re-scoped after each migration, integration or launch.**

This is directly relevant to Tenant C for two reasons beyond security:

1. The site runs on WordPress with an operational surface that already includes Code Snippets, Yoast, LiveChat, and SiteGround caching/WAF — each a component whose behaviour has already produced documented SEO incidents in this project (Yoast noindex/canonical not REST-writable; LiveChat auto-greeting as the largest CLS contributor; SiteGround WAF 403s).
2. The **orphan sweep and the component inventory are the same discipline applied to different asset classes.** The 1010/1010 enumeration is exactly the "living inventory, re-scoped after each launch" pattern, applied to pages. Extending it to plugins/subdomains/scripts is a small marginal cost on top of an already-built habit.

---

## 9. Risk Register for R216 → R217

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | "Zero orphans" is true on a linked/unlinked axis but false on click-depth / link-count axes | **High** | High — biggest wins missed | Re-derive on click depth + inbound-link-count distribution (§3.3) |
| R2 | 18 new R216 articles land in already-saturated clusters and cannibalise existing pages | **Medium-High** | High — full production cost, negative net effect | Run the 60–70% SERP-overlap test + landing-page-flip check on each of the 18 (§5.1–5.2) |
| R3 | Mature clusters read as "exhausted" when they are actually **stale** | **Medium** | High — refresh spend deferred, AI citations decay 3× faster | Quarterly refresh audit on the three MATURE clusters (§5.4b) |
| R4 | Orphan remediation executed by redirecting to homepage | Low (doctrine known) | **Severe** — equity destroyed, soft-404 classification | Hard rule: 301 only to a genuine successor, else 410 (§3.2) |
| R5 | Position softness on mature clusters re-diagnosed as an internal fault after a clean sweep | **Medium** | Medium — wasted audit budget | Clean sweep ⇒ next diagnosis is SERP-side, not site-side (§5.7) |
| R6 | 3-link T-335 treated as the target for commercial pages, not the floor for new posts | Medium | Medium — priority pages stranded below the 10-link floor | Separate the two standards explicitly in the gate (§4) |
| R7 | Deleted pages returned as 404 rather than 410 | Medium | Low-Medium — prolonged crawl waste | Codify 410 in the deletion path (§3.1) |
| R8 | MEDIO/low-severity findings accumulate unscheduled | **High** (structural) | High over time — R184 precedent | Severity→calendar SLA table (§7.2) |

---

## 10. Recommended R217 Scope

Ordered by expected return per hour, based on the evidence above:

1. **Re-derive the sweep on two orthogonal axes** — inbound-internal-link count per URL and click depth from homepage. Output a distribution, not a binary. Expected finding: a substantial 0–3 link tail even at zero true orphans (Zyppy baseline: 53% of URLs sitewide sit at ≤3).
2. **Run the saturation gate retroactively on R216's 18 articles** — SERP-overlap test plus landing-page-flip check across time windows. Where flip is observed, schedule a merge, not a link-add.
3. **Refresh audit on the three MATURE clusters** — check last-modified dates against the 6-month (53.4%) and 12-month (>70%) AI-citation windows. Any cluster page past 12 months without a refresh is a refresh candidate before it is a deletion or consolidation candidate.
4. **Promote priority commercial pages from the T-335 floor into the 10–44 band**, with >30% anchor-phrase diversity, drawing links from genuinely related pages already in the corpus. Concentrate on pages with proven prior top-20 history (the 41-page pattern from §2.2).
5. **Codify the severity→calendar SLA** in the gate so that MEDIO findings acquire a 30-day deadline rather than a backlog slot.
6. **Extend the inventory discipline from pages to components** — one named owner, living list of plugins/subdomains/third-party scripts, re-scoped after each change.
7. **Set the measurement window at 90 days** with a 4–8 week no-judgement period. Report impressions, clicks, position movement **and** AI-citation counts, since recovered pages show +28–71% on the last of those.

---

## 11. Assumptions and Limits of This Report

Stated plainly, because the round's credibility depends on them:

- The R216 outcomes cited (1010/1010, zero accidental, 25-candidate census, 18 articles, 32-article cohort) are taken from the **commit record**, not re-verified against the live site in the course of writing this report.
- Every external figure in §2, §4, §5, §6, §7 and §8 is **third-party research**, not Tenant C measurement. They are directionally reliable and appropriate for budgeting; they are **not** forecasts for this specific site.
- The scaled workload projection in §6 is **explicitly speculative** and flagged as such.
- The Google-leak interpretation in §5.6 rests on **confirmed existence of site-level concentration attributes with unknown weighting** — it justifies caution about sprawl, not a claim of a quantified penalty.
- No client-facing statistics, prices, or tax rates appear anywhere in this document, per the standing no-invented-data rule.

---

## 12. Verdict

R216 is a **structurally sound round with one open flank.**

- **WS1 (orphan sweep)** is the strongest artifact this project has produced on internal architecture: an exhaustive denominator, a clean result, honestly reported. Its remaining weakness is axis-singularity, which §10.1 closes cheaply.
- **WS2 (gate)** correctly re-read prior rounds and checked a cohort, which is the right shape. It needs the severity→calendar conversion to stop being a ledger and start being a schedule.
- **WS3 (census + 18 articles)** is the flank. In a portfolio where all clusters were declared saturated at R194–R195, net-new production is the **one response that is correct in only one of five flat-cluster causes** — and is actively harmful in the cannibalisation case. The 18 articles may well be justified; the round did not, on the evidence available here, publish the SERP-overlap and landing-page-flip evidence that would settle it. That evidence is one round's work away and should precede R217 briefs rather than follow R217 results.

The governing principle for R217, drawn from the corpus and consistent with this project's own R194–R195 findings: **once a cluster matures, the return sits in consolidation and refresh, not creation — shift roughly 70% of editorial spend to updating and merging, and run the saturation check quarterly, before briefs are approved, not after rankings slide.**

## Sources

- <https://wpseoai.com/blog/do-dead-links-affect-seo/>
- <https://rankrise.com/2025/12/16/why-your-rankings-dropped-even-though-nothing-changed-inside-googles-comparative-evaluation-system/>
- <https://nafisiqbal.com/seo/can-a-page-rank-without-content/>
- <https://editorial.link/rank-without-backlinks/>
- <https://www.linkedin.com/pulse/internal-linking-strategy-seo-2026-fix-crawl-depth-gynkc>
- <https://medium.com/write-a-catalyst/how-internal-linking-increased-organic-traffic-by-42-61b946956d38>
- <https://www.automateed.com/es/internal-linking-strategy-for-blogs>
- <https://seoshouts.com/blog/internal-linking-guide/>
- <https://www.verlua.com/blog/internal-linking-strategy-seo>
- <https://www.hostinger.com/es/tutoriales/auditoria-seguridad-web/>
- <https://soltia.net/blog/auditoria-de-seguridad-web-herramientas-y-checklist-completo/>
- <https://www.sentinelone.com/es/cybersecurity-101/cybersecurity/website-security-audit/>
- <https://www.q2bstudio.com/nuestro-blog/387943/auditoria-de-seguridad-sitio-web-exito-pasos-clave-protege-informacion-usuarios-riesgos-vulnerabilidades>
- <https://sitegrade.io/es/blog/auditoria-seguridad-sitio-web-checklist/>
- <https://ahrefs.com/blog/orphan-pages/>
- <https://news.seosets.com/detecting-orphaned-pages-that-waste-crawl-budget-without-bringing-traffic/>
- <https://www.progseo.dev/blog/orphan-pages>
- <https://www.nicodigital.com/technical-seo/orphan-page-audit-find-recover-pages-that-stopped-earning-traffic/>
- <https://backlinko.com/orphan-pages>
- <https://www.singlegrain.com/content-marketing-strategy-2/using-ai-to-detect-topic-saturation-before-rankings-drop/>
- <https://topicalhq.com/guides/topical-authority/measurement/topic-saturation-knowing-when-to-stop>
- <https://www.digitalapplied.com/blog/topic-cluster-content-architecture-2026-seo-methodology>
- <https://www.airops.com/blog/topic-clusters-content-teams>
- <https://blog.theseoengine.com/topic-cluster-guide-the-sequencing-framework-that-determines-whether-your-content-compounds-or-stalls>
- <https://webtrek.io/blog/why-search-traffic-stops-growing>
- <https://seoscaleup.com/blog/topic-cluster-statistics-2026/>
- <https://cicero.studio/en/blog/topic-cluster-seo/>

## Run metadata

- **Prompt:** SESIÓN: Tenant C — Ronda 216 (ORPHAN SWEEP COMPLETO + GATE + CENSUS)
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1070.3 s
- **Errors during run:** 1
- **Started at:** 2026-07-31T16:03:46Z
- **Module version:** deep_research 0.2.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: rated)
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://stackoverflow.com/questions/21507375/how-does-pagera...': page-fetch: https://stackoverflow.com/questions/21507375/how-does-pageranking-algorithm-deal-with-webpage-without-outbound-links: HTTP Error 403: Forbidden`

</details>
