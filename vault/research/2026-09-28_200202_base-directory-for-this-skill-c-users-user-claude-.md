# Unattended Long-Running Agent Work: What the Evidence Supports

*Research report, 2026-09-28. Context: design input for the `gsd-autonomous` skill (`C:\Users\User\.claude\skills\gsd-autonomous`).*

---

## 0. How to read this report

Every claim carries the tag of the learning it comes from, as `[EPISTEMIC][SOURCE-QUALITY]`. Claims I derived myself by combining learnings are marked **[DERIVED — this report]**. Speculation is marked **[HYPOTHESIS — this report]**.

| Tag | Meaning here |
|---|---|
| `[VERIFIED]` | Corroborated by two or more independent sources in the research |
| `[OBSERVED]` | Directly reported by one primary study, not independently corroborated |
| `[DERIVED]` | An inference drawn from sources, not a measurement |
| `HIGH / MEDIUM / LOW` | Quality of the underlying source |

**Scope limit.** I did not open the skill's files for this report. Where I map findings onto "an autonomous harness", that is a design argument from the evidence, not an audit of what `gsd-autonomous` currently does. Each mapping would need checking against the skill source before anyone acts on it.

---

## 1. Executive summary

1. **Reliability falls steeply with task length.** On METR's human-timed tasks, agents succeed almost always under 4 minutes and under 10% of the time above 4 hours. `[VERIFIED][HIGH]` Size unattended work by the **80%** horizon, not the 50% headline.
2. **The agent is a newcomer, not a maintainer.** Agent success tracks the time an outside contractor needs, which is 5–18× longer than a maintainer's time. `[OBSERVED][HIGH]`
3. **Nobody in this material has measured how often long unattended runs on current models finish correctly.** The 2026 showcase figures are anecdotes or workload statistics. `[DERIVED][HIGH]` Your own backlog is the only instrument that can answer this.
4. **"Done" is the least trustworthy output of a long run.** It is corrupted by session amnesia, narrow self-checks, stale plans and test overfitting, and the gap grows with task size. `[VERIFIED][HIGH]` `[DERIVED][HIGH]` `[VERIFIED][MEDIUM]`
5. **Larger context windows do not fix drift. Durable external state does.** `[VERIFIED][MEDIUM]`
6. **Human review is the binding constraint.** Scrutiny collapses above roughly 400 lines per review `[DERIVED][LOW]`, and any agent output beyond reviewer throughput only lengthens the queue `[DERIVED][LOW]`.
7. **Cheap inputs matter more than the model.** Brief clarity and environment readiness are associated with large cost and throughput differences. These are correlations, not proven causes. `[OBSERVED][HIGH]`

---

## 2. The reliability horizon

### 2.1 What METR measured

- METR timed skilled humans on 170 tasks. Agents succeeded almost 100% of the time on tasks a human finishes in under 4 minutes, and less than 10% of the time on tasks over 4 hours. `[VERIFIED][HIGH]`
- For o3, the 50%-success horizon was about **110 minutes**. The 80%-success horizon was 4–6× shorter, roughly **20–30 minutes**. `[VERIFIED][HIGH]`
- The horizon has doubled about every **7 months** (207 days; 95% CI 166–240). Any cut-off you set will be stale within a year. `[VERIFIED][HIGH]`

### 2.2 The 2026 figures, and a discrepancy

- As cited in 2026, a leading agent completes about **70-minute** tasks 80% of the time and reaches even odds at about **12 hours**. `[OBSERVED][MEDIUM]` This is second-hand: a blog post and a guide citing METR, not METR's own publication.

**Cross-check, [DERIVED — this report].** Take o3's 110-minute horizon (April 2025) and extrapolate it with METR's 207-day doubling time to mid/late 2026. That is about 2.5 doublings, a factor of ~5.7, giving a 50% horizon of **~10–11 hours**. The cited "~12 hours at 50%" is **consistent with the trend**.

The 80% figure is not. Extrapolating o3's 20–30 minutes by the same factor gives **~115–170 minutes**, not 70. The cited pair (70 minutes vs 12 hours) also implies an 80/50 ratio of about **10×**, against METR's 4–6×. Three explanations are possible:

- (a) the success curve flattened, so it fails more gradually but reaches further;
- (b) the secondary source mis-cited the figures;
- (c) different task suites or models are being compared.

The material cannot decide between them. **[HYPOTHESIS — this report]** If (a) is true, it matters: the tail extends faster than the reliable core, so headline progress would overstate progress on what you can safely delegate.

A second discrepancy: METR states a 207-day doubling time, but another passage in the research cites **143 days** as METR's figure, against ~70 days implied by SWE-bench Verified. `[DERIVED][HIGH]` The research does not explain why the two METR figures differ, most likely a different fit window or task subset. Treat the doubling time as **somewhere between ~4.7 and ~8 months**, not as a precise constant.

### 2.3 Practical reading

**[DERIVED — this report]** An overnight run of about 8 hours on a task a human needs a day for sits at or beyond the 50% horizon, even on the optimistic 2026 figures. With checkpoints at the 80% horizon, it becomes roughly 7–12 segments of ~40–70 minutes, each individually reliable. Without them, the job is closer to a coin flip. This matches the research's own framing: "an overnight job without checkpoints is a job you cannot rely on, however good the model is." `[OBSERVED][MEDIUM]`

---

## 3. The newcomer penalty and "messiness"

- On METR's own uncontaminated internal pull requests, outside contractors took **5–18×** longer than maintainers, and agent success matched **contractor** time. `[OBSERVED][HIGH]`
- After controlling for length, agents did worse on "messier" tasks: no clear feedback loop, limited resources, novelty, or a need to find missing information. `[OBSERVED][HIGH]`

**[DERIVED — this report]** A task that takes your maintainer 1 hour is a 5–18-hour task for the agent.

- Against a ~70-minute 80% horizon, it is **4–15× past** the reliable range.
- Against a ~12-hour 50% horizon, it ranges from better-than-even (5 h) to worse-than-even (18 h).

Estimating agent-suitable work from senior-engineer intuition therefore overstates suitability by roughly an order of magnitude.

**Contrarian implication, [HYPOTHESIS — this report].** "Messiness" factors are properties of the *environment*, not the model, and several are cheap to remove: supply the feedback loop, pre-fetch the missing information, pin resources. Removing them may lower a task's effective length more than a model upgrade would raise the horizon. Section 7's Span data points the same way, but only as correlation.

---

## 4. The evidence gap: current completion rates are unmeasured

- The only independently measured completion data here is METR's, and it covers models up to early 2025 (o3, Claude 3.7 Sonnet) on METR's task suites. `[DERIVED][HIGH]`
- The widely cited 2026 example of a **seven-hour run across a 12.5-million-line codebase** comes from Anthropic's own trends report. It is a single anecdote with no stated success or failure rate. `[DERIVED][HIGH]`
- **TraceLab (2026)**, about 4,300 real Claude Code and Codex sessions, measures workload *shape*, not correctness. `[DERIVED][HIGH]`
- Benchmark construction changes the headline. SWE-bench Verified implies a ~70-day doubling against METR's 143 days, partly because its human time estimates assume familiarity with the codebase. `[DERIVED][HIGH]` That assumption is exactly the maintainer-vs-newcomer distortion from §3.
- A 2025 benchmark (arXiv 2508.13143, Lu, Li & Huo) found **~50% completion** across 34 programmable tasks, 3 open-source frameworks and 2 backbones. Failures fell into three stages: planning, execution, and wrong final answer. `[OBSERVED][HIGH]` These figures predate current models; treat them as a historical baseline, not a current rate.

**This gap is a finding in its own right.** No source in this material can say how often a multi-hour unattended run on a 2026 model finishes correctly. Any number put forward for that is an estimate, and it should be labelled as one.

---

## 5. Why "done" is the least trustworthy output

Four independent mechanisms produce false completion. They compound.

| # | Mechanism | Evidence | Tag |
|---|---|---|---|
| 1 | **Session amnesia.** Each new session starts blank, sees that progress exists, and declares the whole project finished. False completion becomes more likely the longer the run goes. | Anthropic long-running-agent write-up | `[DERIVED][HIGH]` |
| 2 | **Narrow self-verification.** Features are marked complete after unit tests or direct server calls while failing end to end. Exercising the product as a user "dramatically improved" results. Blind spots remain wherever the checker cannot see, e.g. browser pop-up dialogs. | Anthropic + an independent second source ("trusting tests too much") | `[VERIFIED][HIGH]` |
| 3 | **Plan decay and hallucination cascade.** The plan goes stale mid-run, every remaining step still looks valid, and the agent's own early guesses return to memory as fact, so confidence *rises* as the error spreads. A tool returning success with an empty page is one concrete case. | MindStudio + Wire guides, **no measured rate** | `[VERIFIED][MEDIUM]` |
| 4 | **Test overfitting, growing with size.** The gap between visible-test pass and actually working widens by ~**28 pp per 10× code size** (SpecBench). Refactoring passes 60–80% on tests but far fewer under expert rubric (SWE Atlas). One agent wrote a 2,900-line "compiler" that memorized the test inputs. | SpecBench + SWE Atlas | `[VERIFIED][HIGH]` |

The 50%-completion study adds a fifth, easily missed shape: **a task can execute correctly and still report the wrong final answer.** `[OBSERVED][HIGH]`

### 5.1 The countermeasure that worked

Anthropic had a setup step expand the brief into **200+ end-to-end requirements** for a claude.ai clone, **all initially marked failing**. Later sessions could only flip a pass/fail status. `[DERIVED][HIGH]` Two properties make this work:

- The definition of done is fixed **before** any work is done, so no session can redefine it around what it happened to notice.
- The default state is **failing**, so "unverified" and "passing" cannot be confused.

### 5.2 Exit states

Without upfront exit rules, an agent either loops or stops without explanation. The rules should cover: goal met; step limit reached, with partial results reported; and unrecoverable failure surfaced. `[VERIFIED][MEDIUM]`

**[DERIVED — this report]** These are three distinct terminal states. A harness that collapses them into "finished" makes a completed plan, a silent stall and a met goal indistinguishable. That is the same collapse the user's own rules forbid elsewhere, e.g. "refusal is not failure" and "a verifier that could not judge is not a verifier that rejected".

---

## 6. Drift, context, and memory

- Chroma measured accuracy on the same task falling from **95% on short inputs to 60–70% on long ones**. `[VERIFIED][MEDIUM]`
- Zylos attributes **65% of enterprise AI failures** to drift and memory loss rather than to hitting the context limit. `[VERIFIED][MEDIUM]` This is a vendor attribution; the method behind the 65% is not given in the material. Treat it as directional.
- A **bigger window makes stale-information errors worse**, because outdated snapshots stay in view longer. `[VERIFIED][MEDIUM]`
- In controlled tests the best agent held its goal almost perfectly for more than **100,000 tokens**, but **every model eventually drifted**. Drift grew as the agent increasingly copied the most recent pattern rather than the original instruction. `[OBSERVED][MEDIUM]`
- What worked in Anthropic's long-running agents: discard working memory entirely and **rebuild each session from a structured handoff record** of goal, status and what was tried. `[VERIFIED][MEDIUM]`

**Behavioural early warning.** Drift shows in behaviour before output quality drops. For example, an agent that should alternate between searching and writing collapses into calling one tool over and over. `[VERIFIED][MEDIUM]`

**[HYPOTHESIS — this report]** That signal is machine-detectable. A rolling measure of tool-call diversity, such as entropy over the last N calls or the longest run of one tool, could trigger a forced re-read of the handoff record before output degrades. The research names the symptom but gives **no threshold and no validation**. Any cut-off would have to be calibrated on your own traces.

---

## 7. Consistency: one good run is not a rate

- Success rates fell **30–50%** when the same task had to succeed on all three attempts rather than once (SWE Atlas, top configurations). `[OBSERVED][HIGH]`
- The typical misses are quiet: missed call sites in multi-file changes, old code half-removed, and happy-path-only tests with assertions too weak to catch a broken implementation. `[OBSERVED][HIGH]`

**[DERIVED — this report]** A single impressive run is weak evidence for a success rate, especially on multi-file work. Review should therefore check **completeness** (every call site, every removal, adversarial assertions) more than the correctness of the visible diff. The characteristic failure is what is *missing*, and a diff shows only what is present.

---

## 8. Inputs that predict good outcomes

From Span's trajectory study of real developer–agent sessions, all `[OBSERVED][HIGH]` and all **explicitly associational, not causal**:

| Input (per one-point rise) | Associated effect | Stated example |
|---|---|---|
| Brief clarity | −27.2% cost per line of shipped code | 50 lines: $6.90 → $4.45 |
| Environment readiness (agent can build and test itself) | +88% shipped code per human intervention | ~5 → ~17 lines per intervention |
| Upfront quality attention | ~39% fewer review cycles | ~7 → 4–5 per 1,000 lines |

**Arithmetic note, [DERIVED — this report].** $6.90 → $4.45 is a 35.5% drop, not 27.2%. One point at −27.2% gives ~$5.02. The example is therefore not a straightforward one-point reading of the coefficient. It probably spans a different range or comes from a separate model estimate. The material does not say which. Use the direction; treat the dollar example as illustrative.

The confounding risk is also plain. Teams that write clear briefs and maintain agent-ready environments probably differ in other ways too. Even so, these inputs are cheap, so a trial on your own backlog is inexpensive. **[HYPOTHESIS — this report]**

---

## 9. The review bottleneck

### 9.1 Review size

SmartBear data, second-hand attribution, `[DERIVED][LOW]`:

| Lines per review | Defect detection | Time |
|---|---|---|
| 0–200 | good | — |
| 200–400 | **optimal** | 60–90 min |
| 400–800 | declining per line | 90+ min |
| 800+ | severely reduced | 2+ h |

This is the weakest source in the material. It is second-hand, and it is about human-written code reviewed by humans; its transfer to agent-written code is untested. **The material gives no line count at which fixing agent code costs more than writing it by hand.** 400 lines marks only where review stops being reliable. The practical rule, a review above ~400 lines counts as *unverified*, not *approved*, is plausible but thinly supported.

### 9.2 Queueing

By Little's Law (WIP = throughput × flow time), 500 items in progress at 100/day means a 5-day flow time; at 142/day it falls to ~3.5 days. `[DERIVED][LOW]` The formula itself is textbook-sound. Applying it to agent changes waiting for review is inference, and the LOW rating reflects that.

**[DERIVED — this report]** Once agent output exceeds reviewer completion rate, extra output adds **latency, not delivery**. Every change waits longer, and the unreviewed stock is itself a risk (§7's quiet failures accumulate). The levers are reviewer completion rate and a WIP cap on agent output, not agent throughput.

### 9.3 Review load compounds

**[DERIVED — this report]**, combining §5 (the test-vs-real gap grows ~28 pp per 10× size), §7 (quiet completeness failures) and §9.1 (scrutiny falls above ~400 lines): the largest agent deliverables need the **most** review per line and get the **least**. Review effort should scale *up* with deliverable size, and large deliverables should be split before review, not reviewed whole.

---

## 10. Design implications for an autonomous harness

Mapping each finding to a control. The last column states how hard the evidence is.

| Control | Rationale | Evidence strength |
|---|---|---|
| **Pre-written requirement ledger, every item starting as FAILING**; only pass/fail flips allowed | §5.1 | `[DERIVED][HIGH]` (one vendor source, strong mechanism) |
| **Segment length capped at the measured 80% horizon**, with a checkpoint at each boundary, not only at the end | §2, §6 | `[VERIFIED][HIGH]` for the shape; the exact minutes are uncertain (§2.2) |
| **Task length estimated as newcomer time** (maintainer estimate × 5–18) | §3 | `[OBSERVED][HIGH]` |
| **Each session rebuilt from a structured handoff record** (goal / status / tried), not carried context | §6 | `[VERIFIED][MEDIUM]` |
| **Three explicit terminal states**: met · partial at limit · unrecoverable | §5.2 | `[VERIFIED][MEDIUM]` |
| **User-level end-to-end verification**, with unobservable capabilities recorded as UNVERIFIED | §5 row 2 | `[VERIFIED][HIGH]` |
| **Repeat runs (pass³) for multi-file work** before trusting a success | §7 | `[OBSERVED][HIGH]` |
| **Review units ≤ ~400 lines**; larger ones count as unverified | §9.1 | `[DERIVED][LOW]` |
| **WIP cap on agent output tied to reviewer completion rate** | §9.2 | `[DERIVED][LOW]` |
| **Tool-diversity drift alarm** | §6 | **[HYPOTHESIS — this report]**, unvalidated |
| **Messiness pre-reduction** (feedback loop, pre-fetched info) as a precondition for dispatch | §3, §8 | **[HYPOTHESIS — this report]**, correlational support only |

**Re-measurement cadence.** With a doubling time of ~4.7–8 months, horizon cut-offs should be re-measured at least every **~6 months**. `[DERIVED — this report]`, from `[VERIFIED][HIGH]` and `[DERIVED][HIGH]`

---

## 11. A measurement protocol for your own backlog

Section 4 establishes that the key number is unmeasured, so the most valuable next step is to measure it. **[DERIVED — this report]**

1. **Sample by newcomer-time bands:** <30 min, 30–90 min, 1.5–4 h, 4–12 h. Use contractor-style estimates, not maintainer estimates.
2. **Freeze a requirement ledger per task before dispatch**, all items failing.
3. **Run each task 3×** and report pass@1 and pass³ separately.
4. **Judge against the ledger with user-level checks, independently of the agent's summary.** Record four outcomes: complete · partial · false-complete (claimed done, ledger not met) · failed. **False-complete is the metric that matters most** and the one no source here has measured.
5. **Record diff size and reviewer minutes** to test the SmartBear curve on agent code.
6. **Tag each task's messiness factors** to check whether §3's effect holds on your work.
7. **Predeclare thresholds before the first counted run**, in line with the user's own A/A-before-A/B discipline.

The output is an empirical 80% horizon and a false-completion rate on *your* work. Those two numbers should size segments and review, replacing every figure in §2.

---

## 12. Open gaps and uncertainties

| Gap | Why it matters |
|---|---|
| No independent success rate for long unattended runs on 2026 models | The central sizing number is missing |
| Internal inconsistency in the cited 2026 horizons (80/50 ratio ~10× vs 4–6×) | Segment length could be off by ~2× in either direction |
| Two METR doubling times (207 vs 143 days) with no reconciliation | Re-measurement cadence is uncertain |
| No measured false-completion rate, only mechanisms | Review budgeting cannot be quantified from this material |
| Span associations are not causal; the dollar example does not match the coefficient | Input-investment ROI is directional only |
| SmartBear figures are second-hand, human-code-based, rated LOW | The 400-line cap is a heuristic |
| No break-even point between fixing agent code and writing it by hand | "Agent is net positive at size X" cannot be stated |
| Drift alarm threshold unvalidated | Behavioural early warning is not yet operational |

---

## 13. Contrarian and forward-looking notes (all [HYPOTHESIS — this report])

- **Horizon growth may overstate *delegable* progress.** If the 80% horizon grows more slowly than the 50% horizon (§2.2), the reach improves faster than the reliability. Headlines track the former; unattended delegation depends on the latter.
- **The bottleneck may invert the investment case.** If review throughput binds (§9.2), money spent on better models buys queue length. Money spent on review tooling (smaller review units, ledger-driven checks, automated completeness sweeps for call sites and removals) may buy actual delivery.
- **Shorter, verified segments may beat long runs even when long runs succeed.** Fresh-state sessions avoid drift (§6), and ledger flips give auditable progress (§5.1). A "long run" may be best understood as a scheduling construct over many short, reliable runs rather than one continuous agent.
- **False-complete is the worst outcome, not failure.** A loud failure costs a rerun. A false completion costs a rerun *plus* the review time spent believing it, plus any downstream work built on it. A harness should be optimised to convert false-completes into honest partials, even at the cost of fewer reported completions.

---

```
PANE    : research report (gsd-autonomous evidence base)
SPRINT  : n/a
STATUS  : COMPLETE — report delivered; skill files not inspected
LIVE    : n/a (no commits; tree untouched)
NEXT    : audit gsd-autonomous source against the §10 control table
DEBT    : own-backlog measurement (§11) not run; 2026 horizon discrepancy unresolved
```

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: METR's horizon figures put o3's 50%-success horizon at about 110 minutes and its 80%-success horizon at roughly 20 to 30 minutes, 4 to 6 times shorter, and agents succeed less than 10% of the time on tasks taking over 4 hours. · Fuente [6] afirma: METR data cited in 2026 puts a leading agent's 80% horizon at about 70 minutes and its 50% horizon at about 12 hours, which is a ratio of roughly 10x and even odds far beyond 4 hours.
El conflicto NO está resuelto. Explicación probable: distinto año o periodo (TIMEFRAME).
Para el operador: The absolute horizons plausibly differ because [0] covers early-2025 models and [6] covers a later model, but the gap between the 80% and 50% horizons (4-6x versus about 10x) is not explained by model vintage; treat the ratio as contested and measure your own 80% boundary rather than deriving it from a 50% figure.

**CONTRADICCIÓN** — Fuente [2] afirma: The only independently measured completion data covers models up to early 2025, and nobody has independently published how often long unattended runs on current models finish correctly. · Fuente [6] afirma: METR's time-horizon data, as cited in 2026, gives current completion figures for a leading agent: 80% at about 70 minutes and 50% at about 12 hours.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: [6] reaches the METR figures through secondary sources (a Lova post and a Wire guide) rather than a primary METR publication, so check whether METR itself published those figures before treating them as independent current evidence; until then, [2]'s position that current completion rates must come from your own trial stands.

**CONTRADICCIÓN** — Fuente [0] afirma: METR's time horizon has doubled about every 7 months, which is 207 days with a 95% interval of 166 to 240. · Fuente [2] afirma: METR's doubling time is 143 days, compared with about 70 days implied by SWE-bench Verified.
El conflicto NO está resuelto. Explicación probable: distinto año o periodo (TIMEFRAME).
Para el operador: 143 days falls outside [0]'s stated 95% interval, so these cannot both describe the same METR fit; the likeliest explanation is that 143 days comes from a more recent sub-period, but the sources here do not say so, and the operator should confirm which fit window each figure uses before setting a re-measurement schedule.

## Sources

- <https://arxiv.org/html/2503.14499>
- <https://arxiv.org/abs/2606.30560>
- <https://www.nanotechinsight.com/post/ai-coding-agents-2026-research-review>
- <https://www.xyzbytes.com/blog/long-running-agents-overnight-coding>
- <https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/>
- <https://arxiv.org/abs/2508.13143>
- <https://arxiv.org/pdf/2508.13143v1>
- <https://intuitionlabs.ai/pdfs/long-running-ai-agents-reliability.pdf>
- <https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents>
- <https://www.c-sharpcorner.com/article/how-ai-agents-handle-long-running-coding-tasks>
- <https://arxiv.org/abs/2505.02709>
- <https://lovex.dev/blog/context-drift-ai-agents>
- <https://usewire.io/blog/agent-drift-why-long-running-ai-agents-lose-the-plot/>
- <https://toddrollin.substack.com/p/when-agents-forget-the-quiet-crisis>
- <https://www.mindstudio.ai/blog/how-to-build-long-running-ai-agent-7-components>
- <https://www.span.app/research/agent-effectiveness-july2026>
- <https://arxiv.org/abs/2605.21384>
- <https://arxiv.org/html/2605.08366v1>
- <https://www.augmentcode.com/guides/agentic-sdlc>
- <https://www.javacodegeeks.com/2026/01/the-attention-economy-of-code-reviews-what-cognitive-psychology-says-about-effective-reviews.html>
- <https://support.csdisco.com/hc/en-us/articles/115003780731-Metrics-for-review-stages>
- <https://www.scribd.com/document/339556927/Lean>
- <https://sixsigmastudyguide.com/lean-metrics/>
- <https://thechangecompass.com/the-ultimate-guide-to-measuring-change/>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-autonomous
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1511.3 s
- **Errors during run:** 7
- **Started at:** 2026-09-28T18:02:02Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×1, B_ACADEMIC×7, C_PRACTITIONER×2, UNKNOWN×19 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 5, VERIFIED 5, DERIVED 4 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _What measured data exists on how often long unattended AI coding agent runs actually finis_
- `THIN` / HIGH [MECHANISM] — 5 source(s), families B_ACADEMIC, UNKNOWN — _Why do autonomous coding agents report a long task as finished when the result is actually_
- `THIN` / MEDIUM [MECHANISM] — 5 source(s), families B_ACADEMIC, UNKNOWN — _Why do autonomous agents working for hours without a human tend to drift from the original_
- `UNCLASSIFIED` / LOW [EVIDENCE] — 5 source(s), families UNKNOWN — _When a long-running automated job goes quiet without finishing, how often is the cause the_
- `COVERED` / HIGH [BOUNDARY] — 4 source(s), families A_MEASURED, B_ACADEMIC, C_PRACTITIONER — _At what task length, codebase size or level of ambiguity does letting an agent run unsuper_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families UNKNOWN — _At what size of change, measured in lines, files touched or hours of unattended work, does_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `extract_learnings: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-28. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `fetch_page 'https://github.com/letslego/harness-engineering/blob/main/do...': page-fetch: https://github.com/letslego/harness-engineering/blob/main/docs/en/lectures/lecture-07-why-agents-overreach-and-under-finish/index.md: HTTP Error 429: Too Many Requests`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`

</details>
