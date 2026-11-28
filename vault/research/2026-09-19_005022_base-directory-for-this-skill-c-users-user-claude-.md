# Evidence Review: What Actually Determines Whether a Plan Phase Pays Off

**Prepared for:** `gsd-plan-phase` skill design (`C:\Users\User\.claude\skills\gsd-plan-phase`)
**Date:** 2026-09-19
**Corpus:** 14 research learnings, each arriving pre-tagged for epistemic status and source quality.

---

## 0. How to read this report

Every claim below carries the tag it arrived with. The tags are not decoration — they are the bet size.

| Tag | Meaning in this report |
|---|---|
| `[OBSERVED]` | Directly measured or directly stated by a primary source. **None of the 14 learnings carries this tag.** |
| `[VERIFIED]` | Multiple independent sources converge on the same claim. Two learnings. |
| `[DERIVED]` | Inference built on top of what sources state; the conclusion is mine or the researcher's, not the source's. Twelve learnings. |
| `[HYPOTHESIS]` | My own synthesis, added in this report, with no source behind it. Marked explicitly wherever it appears. |
| `[HIGH/MEDIUM/LOW]` | Source quality. `LOW` here generally means vendor marketing, single-source assertion, or practitioner lore with no study attached. |

### 0.1 The corpus's epistemic profile is itself the first finding

| Epistemic tag | Count | Share |
|---|---|---|
| `[VERIFIED]` | 2 | 14% |
| `[DERIVED]` | 12 | 86% |
| `[OBSERVED]` | 0 | 0% |

| Source quality | Count | Share |
|---|---|---|
| `[MEDIUM]` | 6 | 43% |
| `[LOW]` | 8 | 57% |
| `[HIGH]` | 0 | 0% |

**This is a thin corpus, and saying so is the honest finding.** Nothing in it is `HIGH` quality. Nothing is `OBSERVED`. Fourteen learnings, eight of them resting on `LOW`-quality sources, is not a foundation for a mandatory gate — it is a foundation for a set of *defaults that a user can override*. Any design decision below that reads as confident should be read as "the best available reading of weak evidence," not as settled.

There is one structural asymmetry worth naming immediately: **the strongest evidence in the corpus is negative** — evidence that certain planning investments do *not* pay off. The two `[VERIFIED][MEDIUM]` learnings both concern where cost and risk actually concentrate, and both point *away* from the thing being planned. The evidence that heavier planning helps is uniformly `[DERIVED][LOW]`.

---

## 1. The case against the default assumption

### 1.1 The industry's largest delivery-measurement program does not measure planning phases

`[DERIVED][LOW]` DORA — the longest-running research program on software delivery, whose five metrics (change lead time, deployment frequency, failed-deployment recovery time, change fail rate, deployment rework rate) are cited as the industry standard — **measures delivery outcomes, not whether work was split into planned phases beforehand.** Its own recommended next step for improving all five metrics is *reducing the size of each change*, not adding a planning gate. It further reports that speed and stability move together rather than trading off.

`[DERIVED][LOW]` Every claim in the surrounding vendor material that phases reduce rework is asserted **without a study attached.** The practical consequence: an investment in heavier upfront planning currently has no measured backing in this corpus, while batch-size reduction does.

> **Design implication.** A plan-phase skill whose primary output is *more phases* is optimising an unmeasured variable. A plan-phase skill whose primary output is *smaller committed increments* is optimising the one variable this corpus can point to a program for.

### 1.2 The "100x" defect-cost curve is marketing, not measurement

`[DERIVED][LOW]` The familiar defect-cost curve — roughly 1x in requirements rising to ~100x in production — appears in this corpus **only in vendor marketing, with no primary study named.** The specific wording found: "roughly an order of magnitude more expensive to fix in each later phase, from about 1x in requirements to around 100x once it reaches production," uncited.

`[DERIVED][LOW]` The one figure in the corpus attributed to an actual study says something far smaller: **post-release failures require two times or more the effort of defects found before release.**

That is a **fiftyfold gap** between the number routinely used to justify the spend and the number anyone has measured. A business case built on the 100x curve is built on marketing.

> **Design implication.** The skill must not embed, quote, or imply the 100x curve. If a cost-of-late-discovery multiplier is needed for reasoning, `2x` is the only defensible anchor in this corpus — and even that is single-source.

---

## 2. Where overruns actually come from

### 2.1 The base rate: almost everything overruns, and the mechanism is incentives

`[DERIVED][LOW]` Flyvbjerg's Oxford database of **over 16,000 projects across 136 countries** finds:

| Outcome | Share |
|---|---|
| Miss cost **or** schedule | 91.5% |
| On budget | 47.9% |
| On budget **and** on time | 8.5% |
| On budget, on time **and** delivering promised benefits | **0.5%** |

`[DERIVED][LOW]` The UK Office for Value for Money confirmed in June 2025 that **every UK megaproject since 1980 has gone over budget.**

`[DERIVED][LOW]` The mechanism is **not mainly optimism — it is strategic misrepresentation.** Promoters competing for funding know that honest numbers lose the contest. The OVfM's own wording: it is *"difficult to challenge estimates from organisations who are incentivised to understate costs."* Two independent sources in this corpus name strategic misrepresentation rather than optimism as the dominant driver.

`[DERIVED][LOW]` The strongest counter-measure in the corpus is **institutional separation**: South Korea's PIMAC, an assessment unit deliberately sitting *outside* the line ministries, screened **767 projects between 1999 and 2017, passed only 63.3%**, and is credited with avoiding roughly **USD 101 billion** of spend. The saving came from **killing schemes before they started**, not from managing them better.

> **Design implication.** The estimate produced by whoever is asking for the resource is structurally untrustworthy. A plan phase that only interrogates the *content* of a plan, without interrogating *who produced the numbers and what they gain from them*, is auditing the wrong object.

### 2.2 The recurring causal chain: committing to build before design is mature

`[DERIVED][LOW]` The post-mortems do not describe weak planning *effort*. They describe **committing to build before the design is mature**:

- HS2's CEO Mark Wild told the Public Accounts Committee that construction started before mature design consents were in place, calling the rush *"in retrospect, a mistake."*
- HS2's 2020 Notice to Proceed was taken with **immature design, wrong contract incentives, and over-optimistic estimates** (four specific failures enumerated in the OVfM study).
- California High-Speed Rail issued contractor contracts prematurely and drew **over $100 million in delay claims.**

`[DERIVED][LOW]` Practitioners put the threshold at **roughly 70% design maturity before construction.** *(Practitioner lore; no study attached — treat the number as a convention, not a measurement.)*

`[DERIVED][LOW]` The named pre-overrun tells, listed together:
1. Pressure to break ground earlier than design maturity supports
2. Suspiciously narrow cost ranges
3. Benefit-cost ratios that *just* clear the hurdle

`[DERIVED][LOW]` The cost of getting this wrong **compounds via escalating commitment**: once enough is sunk, cancelling becomes politically dearer than continuing. HS2's cancellation would write off about **£24.6bn**, which is then used to rationalise continuing at a benefit-cost ratio that would otherwise fail.

> **Design implication.** "We have started" is a *warning sign*, not a milestone. The gate that releases build effort should be **design maturity**, not a date, and not momentum.

`[HYPOTHESIS]` — *my inference, no source:* the software analogue of "broke ground with immature design" is committing to an interface, schema, or contract that other work then depends on before it has been proven against a real case. If that mapping holds, the 70% convention transfers as "prove the interface against one real consumer before letting a second consumer depend on it." **This domain transfer is unevidenced and should not be presented to a user as established.**

---

## 3. Estimation: the number in the box is not the middle

### 3.1 The planning fallacy is measured, and it is large

`[DERIVED][LOW]` Buehler, Griffin and Ross (1994):

| Measure | Result |
|---|---|
| Predicted thesis duration | 33.9 days |
| Actual duration | 55.5 days |
| Finished inside their own estimate | ~30% |
| Hit the date they were **99% certain** of | **Fewer than half** |

`[DERIVED][LOW]` Combined with the Flyvbjerg figures above, the practical consequence is stated directly: **a confident single date from the people doing the work carries almost no forecasting information, while the median and 80th-percentile duration of comparable finished work does.**

`[DERIVED][LOW]` A second, independent source in the corpus argues that **added planning detail is not what fixes plan failure.** This is a direct strike against the intuition that a more granular plan is a better forecast.

### 3.2 A deterministic base estimate is a four-in-five loser

`[DERIVED][LOW]` Adding up most-likely values across right-skewed line items lands **well below** the median. In a worked €12.0m capital estimate driven by a **400,000-sample simulation**:

| Funding level | Percentile reached |
|---|---|
| Base estimate (sum of most-likely values) | **P18** |
| Base + flat 10% uplift | P58 |
| Base + flat 15% uplift | P76 |
| Base + €1.96m contingency | P80 |

`[DERIVED][LOW]` So the unqualified base number carries **roughly a four-in-five chance of being exceeded** before a single unit of contingency is spent. Two further sources independently place **deterministic schedule dates between P5 and P20.**

`[DERIVED][LOW]` Percentage uplifts do not fix this **and cannot tell you what they bought** — 10% and 15%, both presented as prudence, reached materially different confidence levels, and nobody applying them knew which.

### 3.3 Choosing a percentile is an economic claim, and it is a claim about *you*

`[DERIVED][LOW]` The defensible funding level is the **critical fractile** — the cost of being one unit short, divided by the sum of that and the cost of holding one unit idle. The same logic that sizes a newsvendor's morning order.

Read **backwards**, an inherited percentile becomes a falsifiable assertion:

| Percentile | Implied claim about your economics |
|---|---|
| P80 | An overrun hurts about **4×** as much as idle reserve |
| P95 | An overrun hurts roughly **19×** as much as idle reserve |

`[DERIVED][LOW]` The answer is **forgiving to error**: a factor of 1.5 either way in the cost ratio moves P80 only to **P73 or P86**. But it is **not transferable between owners**: two worked owners on the *same €100m estimate* correctly landed at **P91 and P50**. The percentile is a property of the owner, not of the estimate. Borrowing another industry's number is a starting point, never an answer.

> **Design implication.** The skill should never emit a bare single-number estimate or date. It should emit a distribution or an explicit percentile, and it should force the user to state the ratio behind whatever percentile they choose — in one sentence, before it becomes policy.

---

## 4. Where the risk actually lives (the two strongest findings)

### 4.1 First-of-a-kind failures happen outside the thing being validated

`[VERIFIED][MEDIUM]` — **the strongest claim in the corpus.** Three independent sources converge on the same failure location:

1. **AFRY study:** first-of-a-kind is an **execution challenge, not only a technology challenge.**
2. **Mining-infrastructure account:** the largest schedule delays and cost increases usually **originate outside the process package** — utility demand exceeding assumptions, evolving permits, narrowing construction windows, equipment interfaces.
3. **Process-engineering account:** the routinely missed cost drivers are **ancillary systems, feed and product purification, waste and wastewater, utilities, logistics and storage, and site development** including roads, rail and buildings.

`[VERIFIED][MEDIUM]` Because the cost-influence curve locks costs in early, **a technically sound process can still fail on logistics or economics and lose money.**

> **Design implication.** Contingency and diligence effort should be reallocated **away from the core deliverable and onto its dependencies, interfaces, and supporting infrastructure.** A diligence pass weighted toward proving the core is measuring the variable that rarely fails.

### 4.2 Owner capability beats technology validation as a predictor

`[DERIVED][MEDIUM]` AFRY Management Consulting and Invest-NL analysed **30 first-of-a-kind projects** (28 in Europe, plus US and South Korea cases). Findings:

- Most plants **prove the technology**; trouble appears in **ramp-up, cost optimisation and commercialisation.**
- Business cases **routinely assume fast ramp-up** where real performance takes considerably longer.
- **The single most reliable predictor of success identified was owner capability** — experienced in-house operational teams and clear decision-making that reduce dependence on external contractors.

### 4.3 Risk is not evenly distributed, so front-loading can be a misallocation

`[DERIVED][MEDIUM]` One source states plainly that *"risk is not allocated evenly over the life of the project,"* and names three concentrations:

| Project type | Where risk concentrates |
|---|---|
| Technology-heavy | Early phases |
| Equipment-heavy | Procurement |
| Politically exposed / global | Implementation and closure |

`[DERIVED][MEDIUM]` The consequence: **front-loading exhaustive planning on a project whose risk lives in procurement or handover spends effort where there is little to reduce, and leaves the dangerous phase under-analysed.**

> **This is the most direct internal challenge to a generic "plan phase" gate in the entire corpus.** A skill that applies the same planning weight at the front of every project is, per this learning, wrong for at least two of three named project archetypes.

### 4.4 Handover is where the risk register dies

`[DERIVED][MEDIUM]` The documented failure is **discontinuity at handover**: the delivery team inherits a risk strategy it did not build, **without the history of why each mitigation was chosen or who set it.**

Counter-practices from an operating COO account:
- **Name people** to monitor and update the register during delivery.
- Bring **delivery personnel into the risk work early**, before handover.
- **Widen the register again once the contractor is aboard** — risks the contractor names are not initially the owner's, but many **become** the owner's if they materialise.

`[DERIVED][MEDIUM]` *(The inference that unowned registers go stale is supported by the account, not stated by it.)*

> **Design implication.** A risk register is not a planning artefact to be filed on approval. The **phase handover is the point where it must be re-owned or it stops working.** A plan-phase skill that produces a register and does not produce an owner-per-item is producing an artefact with a known expiry date.

---

## 5. Contingency is a live position, not a fixed reserve

`[VERIFIED][MEDIUM]` Because risk on a well-run project **falls as activities complete without loss**, the contingency budget becomes **over-funded midway through** — and **holding those funds available carries a real cost to the organisation.**

`[VERIFIED][MEDIUM]` The practice: **re-run the risk evaluation at intervals** and, if the remaining risk profile is lower, **return contingency to the parent organisation** for other uses, rather than waiting until closeout to discover it was never needed. Two of three sources independently describe this; one explicitly states the holding cost.

> **Design implication.** Schedule the re-evaluation points *in the plan itself.* Contingency release should be a planned event with a date, not a discovery at closeout.

---

## 6. System-level causes: the overrun was locked in before execution started

### 6.1 Utilisation

`[DERIVED][LOW]` Planning teams to **100% utilisation** looks efficient and reliably produces congestion — task-switching, errors, rework — so **flow collapses much as a motorway does at full capacity.**

`[DERIVED][LOW]` The stated remedy: keep planned utilisation near **80–85%**, and **stagger project start dates** rather than launching every approved initiative at the start of a financial year. A second source independently lists **assumed resource availability** as one of ten recurring planning failures.

`[DERIVED][LOW]` The consequence is pointed: **the overrun was locked in at the commitment gate, before any execution began** — so adding delivery pressure attacks the wrong variable. Chronic overrun is an *approval-and-start-date decision you already made*, not a delivery-team performance problem.

### 6.2 Annual budget rules manufacture cost

`[DERIVED][LOW]` HS2 deferred work in **2023-24 and 2024-25 purely to live within annual budgets.** HS2 Ltd's own modelling showed **every £1 of scope deferred added £1.25 of extra cost** through demobilisation and restart, with total deferral damage estimated at **£1.9bn–£3.1bn on Phase 1** (against a £20m-per-day run rate).

`[DERIVED][LOW]` The UK Treasury accepted the fix in **June 2025**: a **fixed capital envelope** for construction with the ability to move money **forward and back between years**, so cash-flow management stops manufacturing cost.

`[DERIVED][LOW]` The same pattern killed Dreadnought: a **four-year delay in 2010 taken for affordability reasons**, which the Nuclear Information Service's director called **the single most significant decision behind today's position.** The cost of replacing the deterrent rose **75% in real terms between 2006 and 2015.**

> **Design implication.** A rising cost estimate is not necessarily the problem. **The annual-budget rule that reacts to it is frequently the more expensive problem.** Where a plan phase can influence funding structure, a multi-year envelope with inter-year flexibility beats defending this year's number.

### 6.3 White space: unmapped work stops the line; bad estimates only slow it

`[DERIVED][LOW]` Two sources independently describe the same mechanism:

- A task **underestimated by 40% still moves.**
- A **permit, licence, security review or third-party approval that was never on the timeline halts everything.**
- One reported case: a **single undocumented dependency** — known to exist but not mapped — delayed delivery by **nearly two weeks** because three other teams were silently waiting on it.
- The second source names this **"white space risk."**

`[DERIVED][LOW]` The stated control is **not more status discussion** but **pre-agreed triggers with owners** — for example, escalating any task blocked beyond **48 hours** — so an unknown surfaces as an **event** rather than as a slipped milestone.

> **Design implication.** Review time spent on estimate accuracy is misallocated. Redirect it to **hunting for work that is on nobody's plan at all**, and to installing blocked-duration triggers.

---

## 7. First-of-a-kind as a countable, rationed exposure

`[DERIVED][MEDIUM]` A contractor-growth account counts **seven** distinct first-of-a-kind exposures, none of them technology:

1. New project types
2. New delivery methods
3. New customers
4. New geographies
5. New job roles
6. First ownership succession
7. Workflow-altering equipment

`[DERIVED][MEDIUM]` Each needs **deliberate over-resourcing and measurement, then stripped back once execution becomes routine** — a stated four-step approach — with the explicit rule: **do not take on more of them than you can resource.** *(Neither source quantifies the limit; the portfolio-rationing framing is inference, not a stated finding.)*

`[DERIVED][MEDIUM]` Paired with the engineering view that a gated process should be **willing to end a programme on a fatal flaw**, and that **recognising the flaw early is the best way to limit unnecessary spend**, two things follow:

- The **number of concurrent novelties** is a budgetable quantity.
- **Termination is a normal, positively-regarded gate outcome** — a return on the diligence spend, not a write-off.

`[DERIVED][LOW]` This aligns with the PIMAC result in §2.1: **the USD 101bn saving came from killing schemes, not improving them.**

---

## 8. Synthesis: what this evidence supports for a plan-phase skill

Ranked by the strength of the evidence behind it, not by intuitive appeal.

| # | Recommendation | Strongest supporting tag |
|---|---|---|
| 1 | Push contingency and diligence effort onto **interfaces, dependencies, supporting infrastructure** — not the core deliverable | `[VERIFIED][MEDIUM]` (§4.1) |
| 2 | Make contingency **re-evaluation and release** scheduled events with dates | `[VERIFIED][MEDIUM]` (§5) |
| 3 | Place heavy analysis **where this specific project's risk concentrates**, not uniformly at the front | `[DERIVED][MEDIUM]` (§4.3) |
| 4 | Require an **owner per risk item**, and re-own the register at every handover | `[DERIVED][MEDIUM]` (§4.4) |
| 5 | Weight diligence toward **owner/team capability** and a **slower ramp-up curve**, not toward proving the core works | `[DERIVED][MEDIUM]` (§4.2) |
| 6 | **Count and ration concurrent novelties**; treat termination as a valid gate outcome | `[DERIVED][MEDIUM]` (§7) |
| 7 | Never emit a **bare single-number** estimate or date; emit a percentile and force the ratio behind it to be stated | `[DERIVED][LOW]` (§3.2–3.3) |
| 8 | Anchor durations to **how comparable finished work actually finished**, sourced from outside the team | `[DERIVED][LOW]` (§3.1) |
| 9 | Hunt **unmapped work** and install blocked-duration triggers; stop auditing estimate accuracy | `[DERIVED][LOW]` (§6.3) |
| 10 | Gate build commitment on **design maturity**, not dates or momentum | `[DERIVED][LOW]` (§2.2) |
| 11 | Plan to **80–85% utilisation**; stagger starts | `[DERIVED][LOW]` (§6.1) |
| 12 | Treat estimates from the requesting party as structurally suspect; seek separated review | `[DERIVED][LOW]` (§2.1) |

### What the evidence does *not* support

- ❌ **Do not embed the 100x defect-cost curve** anywhere in the skill. `[DERIVED][LOW]`, §1.2 — the only measured figure is 2x.
- ❌ **Do not claim phases reduce rework.** No study in this corpus supports it. `[DERIVED][LOW]`, §1.1
- ❌ **Do not treat granularity as forecast quality.** One source explicitly argues added detail is not what fixes plan failure. `[DERIVED][LOW]`, §3.1
- ❌ **Do not apply uniform planning weight to every project.** §4.3 directly contradicts this.
- ❌ **Do not use flat percentage uplifts** as contingency. They cannot report what confidence they bought. §3.2

---

## 9. Honest gaps

These are findings, not omissions.

1. **Zero `[OBSERVED]` and zero `[HIGH]`-quality learnings.** Every recommendation above is one epistemic rung below "measured." The corpus cannot currently distinguish a good default from a well-argued one.

2. **Domain transfer is unproven.** The strongest evidence (§4.1, §4.2, §5) comes from **capital projects, process plants, mining and rail**. The skill's likely application domain is software. `[HYPOTHESIS]` — I believe the "failure lives outside the core package" finding transfers, because the software analogue (integration, environments, permissions, third-party approvals) matches §6.3's white-space mechanism closely. **This is my inference and nothing in the corpus tests it.**

3. **The §1.1 / §2.2 tension is unresolved.** DORA points away from planning gates; the megaproject post-mortems point *toward* a design-maturity gate. These may be genuinely different regimes (reversible software changes vs. irreversible concrete), or one of them may be wrong. The corpus contains nothing that adjudicates.

4. **The 70% design-maturity threshold has no study behind it.** It is practitioner convention.

5. **No quantified limit on concurrent novelties.** §7's rule is "don't take on more than you can resource" — actionable as a prompt, useless as a threshold.

6. **The strategic-misrepresentation finding has no proposed remedy at team scale.** PIMAC is a national institution. What the equivalent is for a single team, or for an agent-run plan phase, is not addressed by any source.

7. **Single-source dependencies.** The critical-fractile analysis (§3.3), the 400,000-sample simulation (§3.2), the risk-distribution-by-project-type table (§4.3), and the handover-discontinuity account (§4.4) each rest on **one** source. Each is internally coherent and none is corroborated.

---

## 10. What would upgrade this evidence cheaply

`[HYPOTHESIS]` — my own proposals, unevidenced:

| Gap | Cheapest instrument |
|---|---|
| No `[OBSERVED]` data on this estate | Record, per task: initial estimate, actual, and whether the blocker was estimation error or unmapped work. Two fields. After ~30 tasks, §6.3's claim becomes locally testable. |
| Domain transfer unproven | Tag each overrun as *core* vs *interface/dependency/environment*. §4.1's `[VERIFIED]` claim then either reproduces locally or does not. |
| 70% threshold is lore | Record whether an interface had a proven real consumer before a second consumer depended on it, and whether rework followed. |
| Percentile choice ungrounded | Ask once, in writing: how much worse is an overrun than idle reserve, for *this* owner? The §3.3 sensitivity result says even a rough answer is good enough. |

Until such data exists, the correct posture for the `gsd-plan-phase` skill is: **strong defaults, weakly held, all overridable, with the negative findings (§1.1, §1.2) enforced hardest — because they are the claims where acting on the conventional wisdom is demonstrably acting on marketing.**

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: There is no measured backing for adding upfront planning phases or gates — the one large-scale delivery research programme measures neither, and its recommended lever is smaller batch sizes, so planning-gate investment is unfunded by evidence. · Fuente [4] afirma: The dominant documented cause of overrun is committing to build before design is mature, so build money should be released only by an explicit upfront maturity gate (practitioners cite ~70% design maturity).
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Claim 0 is drawn from software delivery, where change is cheap to reverse and batch size is the controllable variable; claim 4 is drawn from civil megaprojects where a groundbreaking is effectively irreversible — apply the gate where the commitment cannot be unwound and batch-size reduction where it can, and note that neither source has measured the other's domain.

**CONTRADICCIÓN** — Fuente [14] afirma: A base estimate typically sits around P18 and percentage uplifts that reach only P58 or P76 are inadequate prudence dressed up as diligence, implying roughly a P80 funding level is the defensible target. · Fuente [15] afirma: The defensible percentile is a property of the owner's own cost economics, and two owners on the same €100m estimate correctly landed at P91 and P50 — so a funding level near the median can be right and an inherited P80 is only a starting point.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Learning 14 judges a funding level against a fixed convention (P80) while learning 15 derives it from a critical-fractile ratio of overrun cost to idle-reserve cost; an operator whose idle capital is expensive and whose overruns are cheap cannot satisfy both, and these sources give no basis for deciding which framing governs.

**CONTRADICCIÓN** — Fuente [7] afirma: Estimate accuracy is the low-value place to spend review attention because a 40% underestimate still moves work, while unmapped dependencies stop it outright — so redirect review time to hunting unplanned work. · Fuente [14] afirma: The unqualified single-number estimate is the central defect, being roughly a four-in-five loser before contingency, so review attention should go to probabilistic estimation and percentile-based funding.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Learning 7 addresses task-level estimates inside a live delivery review, where slippage is absorbable, while learning 14 addresses the sanction-level budget and completion date the board votes on, where the same error is locked in for the project's life — the conflict is about which altitude your review actually operates at, and these sources do not adjudicate the case where one meeting must do both.

## Sources

- <https://dora.dev/guides/dora-metrics/>
- <https://contextqa.com/blog/the-7-phases-of-software-development-life-cycle/>
- <https://www.planview.com/resources/articles/what-is-software-product-delivery-the-complete-guide/>
- <https://circleci.com/resources/2026-state-of-software-delivery/>
- <https://gainhq.com/blog/software-development-life-cycle/>
- <https://www.gov.uk/government/publications/value-for-money-vfm-study-on-the-governance-and-budgeting-arrangements-for-mega-projects/value-for-money-study-governance-and-budgeting-arrangements-for-mega-projects>
- <https://rkstrainings.com/why-do-megaprojects-fail/>
- <https://buildops.com/resources/failed-megaprojects>
- <https://www.p-das.com/blogs-news/why-government-megaprojects-keep-failing>
- <https://karyakeeper.com/project-planning-failures/>
- <https://www.realizationindia.com/articles/flaws-in-project-plan>
- <https://smartkeys.org/planning-fallacy/>
- <https://www.transparentchoice.com/blog/why-execution-breaks-down-before-projects-start>
- <https://info.burnsmcd.com/white-paper/guidance-for-developing-first-of-a-kind-projects-and-processes>
- <https://afry.com/en/first-kind-projects-foak-success-factors>
- <https://blog.burnsmcd.com/the-execution-imperative-what-makes-first-of-a-kind-projects-succeed>
- <https://www.globalclimatefinanceaccelerator.com/wp-content/uploads/2025/09/Financing-First-of-a-Kind-Climate-Tech-Project-Global-Climate-Finance-Accelerator-2025.pdf>
- <https://dbmteam.com/insights/first-of-a-kind-managing-to-accelerate-outcomes-and-mitigate-risks/>
- <https://ecampusontario.pressbooks.pub/projmgmteventplanning/chapter/6-5-risks-in-project-phases/>
- <https://pressbooks.bccampus.ca/projectcostsrisksqualityprocurement/chapter/3-6-project-risk-by-phases/>
- <https://atcs.com/strategic-risk-management-navigating-project-phases-successfully/>
- <https://www.vosesoftware.com/Articles/How-to-calculate-cost-contingency.php>
- <https://iqrm.net/blog/p50-p80-p90-confidence-level>
- <https://www.criticalschedule.com/learn/monte-carlo-schedule-risk-analysis>
- <https://projectassure.in/insights/p50-vs-p80-completion-date>
- <https://a3aengenharia.com/en-us/content/technical-articles/monte-carlo-simulation-engineering-projects-p50-p80/>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-plan-phase
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1629.3 s
- **Errors during run:** 19
- **Started at:** 2026-09-18T22:50:22Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×1, C_PRACTITIONER×1, D_VENDOR×3, UNKNOWN×21 · 0 question(s) refused as vendor-only · 1 learning(s) killed by the coverage gate
- **E3 reality:** VERIFIED 2, DERIVED 14 · 11 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `UNCLASSIFIED` / LOW [EVIDENCE] — 5 source(s), families D_VENDOR, UNKNOWN — _What measured data exists on whether splitting software work into planned phases before ex_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _why do large programmes that spent heavily on upfront requirements still fail, and what ca_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _Why do plans written before work starts lose accuracy as execution proceeds, and what is t_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _What happens when a project is genuinely first-of-its-kind and there is no pool of compara_
- `THIN` / MEDIUM [BOUNDARY] — 3 source(s), families B_ACADEMIC, UNKNOWN — _At what point does planning a phase in more detail stop reducing risk and start creating w_
- `UNCLASSIFIED` / LOW [EVIDENCE] — 5 source(s), families D_VENDOR, UNKNOWN — _How closely do Monte Carlo contingency figures such as P50 and P80 match the contingency a_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.ice.org.uk/news-views-insights/inside-infrastruc...': page-fetch: https://www.ice.org.uk/news-views-insights/inside-infrastructure/why-major-projects-cost-so-much-and-take-so-long: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://interwebicly.com/blog/execution-fails-before-it-star...': page-fetch: https://interwebicly.com/blog/execution-fails-before-it-starts: HTTP Error 404: Not Found`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `fetch_page 'https://projectmanagementformula.com/project-planning-phase-...': page-fetch: https://projectmanagementformula.com/project-planning-phase-best-practices/: HTTP Error 403: Forbidden`
- `fetch_page 'https://projectmanagementformula.com/project-lifecycle-trans...': page-fetch: https://projectmanagementformula.com/project-lifecycle-transition-planning-guide/: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `learning dropped (landscape gate): `
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`

</details>
