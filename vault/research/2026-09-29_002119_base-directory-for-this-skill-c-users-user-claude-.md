# Research Report: Does Code Review, Human or AI, Buy Quality? What the Evidence Supports and How to Measure It Yourself

**Date:** 2026-09-29 · **Scope note:** The prompt I received contained only the skill's base directory (`gsd-code-review`), with no explicit research question. I have taken the topic to be the one the learnings cover: **how well AI-assisted code review and approval gates actually protect production quality, and how a team should measure that.** If you meant a narrower question, such as how the `gsd-code-review` skill itself should behave, the "Implications for a review skill" section at the end is the part to read.

**How to read the tags:** each claim carries its tags from the research inline.

- **Epistemic tags:**
  - `[OBSERVED]` means reported by a source.
  - `[VERIFIED]` means corroborated by an independent second source or by primary documentation.
  - `[DERIVED]` means a conclusion reasoned from sources rather than stated by them.
- **Source-quality tags:** `[HIGH]` or `[MEDIUM]`.
- **My own additions:** anything I add beyond the learnings is marked **⚑ SPECULATION** or **⚑ MY INFERENCE**.

---

## 1. Executive summary

1. **No independent measurement exists of how often an AI reviewer catches a real defect versus how often developers correctly dismiss its findings.** `[OBSERVED][MEDIUM]`
   - The headline "1.7× more issues" figure comes from a vendor that sells AI review and counted with its own reviewer.
   - The independent studies measure defects in AI-*written* code, which is a different question.
2. **Faster review and worse stability can happen together, and a speed-only dashboard will report success while quality declines.** `[OBSERVED][MEDIUM]`
   - One team measured a 59% faster cycle time alongside 23% more post-merge defects.
   - DORA 2025 shows the same split at industry scale.
3. **By default, AI reviewers are advisory and leave no audit trail of dismissals,** so the cost of a wrong dismissal is currently unmeasurable in most setups. `[VERIFIED][HIGH]`
4. **Vendor "issues prevented" numbers count flags, not confirmed defects.** `[DERIVED][HIGH]`
   - The one practice that would validate them, tracing incidents back to PRs, is recommended by a vendor but no source reports doing it.
5. **A large share of quality risk sits at integration, not at review.** `[VERIFIED][MEDIUM]`
   - Individually green changes break main at rates that climb steeply with team size.
   - Merge-time validation against the future state of main nearly eliminated this at Atlassian.
6. **Approval by an external body, such as a change board or a manager, does not reduce change failure rate and does slow delivery.** `[VERIFIED][HIGH]`
   - Adding approvals after outages drives a cycle of larger, riskier releases. `[DERIVED][HIGH]`

**Bottom line:** The strongest evidence is negative. Heavyweight external approval does not buy safety, and advisory AI review is unmeasured by construction. The evidence for AI review *adding* safety is weak and largely vendor-sourced. The evidence for merge-time integration testing is the most concrete positive result in the set, but it rests on one vendor report plus one named case study.

---

## 2. Evidence inventory

| # | Claim | Figures | Source(s) | Tags | Bias / limitation |
|---|---|---|---|---|---|
| E1 | AI-assisted PRs carry more issues | 10.83 vs 6.45 issues/PR (≈1.7×), 470 OSS PRs, Dec 2025 | CodeRabbit | `[OBSERVED][MEDIUM]` | Vendor counted with its own reviewer; categories include readability and formatting, not only bugs |
| E2 | Copilot use associated with more bugs | ~800 developers, +41% bugs | Uplevel | `[OBSERVED][MEDIUM]` | Measures defects in AI-written code, not reviewer efficacy |
| E3 | Defects in AI-generated code at scale | 507,044 paired samples | Cotroneo, Improta & Liguori | `[OBSERVED][MEDIUM]` | Same: generation quality, not review catch rate |
| E4 | Speed up, stability down after AI review | Cycle time −59%, post-merge defects +23% | One unnamed SaaS team | `[OBSERVED][MEDIUM]` | Single anonymous case; no controls reported |
| E5 | AI adoption: throughput up, stability down | Directional association | Google Cloud DORA 2025 | `[OBSERVED][MEDIUM]` | Associational survey data; AI *adoption* broadly, not review specifically |
| E6 | AI reviewer false-positive range | 29–45% of comments | Cited within the E4 source | `[OBSERVED][MEDIUM]` | Methodology for the range not given in the learnings |
| E7 | Copilot reviewer in Azure DevOps is comment-only | Never approves or blocks, never reads replies, no re-review after new commits | Microsoft documentation | `[VERIFIED][HIGH]` | Primary vendor docs describing the product's own behaviour |
| E8 | AI review is advisory until made a required check | — | A 2026 CI/CD guide | `[VERIFIED][HIGH]` | Corroborates E7 as a general property |
| E9 | Vendor value metrics count flags | 800+ "potential issues prevented"/month and 17% of PRs with high-severity findings (Monday.com); 80% of PRs needing no human comments (Qodo survey, n=609) | Qodo, Monday.com | `[DERIVED][HIGH]` | Flag counts and sentiment; no precision; no follow-through to production |
| E10 | Green changes break main when combined | 0.8% of merges at 2–5 engineers; 12.5% at 40+ | Mergify merge report | `[VERIFIED][MEDIUM]` | Vendor (sells merge queues); see the sample-size discrepancy below |
| E11 | Future-main validation at Atlassian Jira | CI merge failures 7–10% → ~0; incidents 3–5/week → rare; satisfaction 70% → 82%; 800+ devs, 300+ merges/day, 70+ repos, 30,000 PRs | Atlassian case | `[VERIFIED][MEDIUM]` | Single organisation; before/after, no control |
| E12 | External approval does not reduce change failure rate | No correlation with change failure rate; negative with lead time, deploy frequency and time to restore | Accelerate (2018, 2014–2017 data); DORA 2019 | `[VERIFIED][HIGH]` | Survey-based, but replicated across years and two publications |
| E13 | Heavier approvals after outages cause a vicious cycle | 168-hour example; four-criteria bypass rule | DORA plus an Octopus practitioner article | `[DERIVED][HIGH]` | The 168 h figure is arithmetic (a weekly board), **not a measurement** |

**Sample-size discrepancy in E10:** the learning cites "153,000 merges" in its body and "Mergify's 200,000-merge report" in its evidence line. The likeliest reading is that 153,000 merges in a 200,000-merge dataset met some inclusion criterion, but the learnings do not say. **The exact denominator is unresolved.** Treat the 0.8% and 12.5% figures as order-of-magnitude until the report itself is checked.

---

## 3. The AI-review evidence problem: what is measured versus what matters

### 3.1 The question nobody has answered independently

For an AI reviewer, the decision-relevant quantities are:

- **Recall:** of the real defects in a change, what share does the reviewer flag?
- **Precision:** of the reviewer's flags, what share are real?
- **Dismissal cost:** of the flags developers dismiss, how many pointed at defects that later reached users?

**None of the sources measures these independently of a vendor.** `[OBSERVED][MEDIUM]`

- CodeRabbit's 1.7× figure is a statement about *AI-authored PRs*, as judged by *CodeRabbit's own reviewer*. `[OBSERVED][MEDIUM]` The measuring instrument is also the product being sold, and its categories include formatting and readability. A reviewer that flags style will find "more issues" in any code with more style variance. **⚑ MY INFERENCE:** without a breakdown by category, that finding cannot be told apart from AI-written code merely being stylistically different.
- Uplevel (~800 developers, +41% bugs) and Cotroneo et al. (507,044 samples) are independent. `[OBSERVED][MEDIUM]` But they measure **generation** quality. Rising defects in AI-written code is an argument that review *matters more*. It is not evidence that AI review *delivers*.

**The honest gap:** the thing you most need to know, whether this reviewer catches real bugs at an acceptable noise level, has no trustworthy public number. The only credible figure is one you produce yourself. `[OBSERVED][MEDIUM]`

### 3.2 Speed is not evidence

- The unnamed SaaS case measured a 59% cycle-time reduction together with a 23% rise in post-merge defects. `[OBSERVED][MEDIUM]`
- DORA 2025 reports AI adoption associated positively with throughput and negatively with stability. `[OBSERVED][MEDIUM]`

These are two sources pointing the same way, so the direction is reasonably supported. The magnitude rests on one anonymous team and should not be generalised.

**The proposed mechanism: alert fatigue.** A 29–45% false-positive rate trains engineers to dismiss AI comments quickly, including the correct ones. `[OBSERVED][MEDIUM]`

- **⚑ MY INFERENCE:** this is a classic signal-detection problem. When the prior probability that any given flag is real drops low enough, a rational reviewer's dismissal threshold shifts, and true positives are dismissed along with the noise.
- The implication is that **precision, not recall, may be the binding constraint** on an AI reviewer's real-world value. A reviewer that catches everything but is ignored catches nothing.

**Compounding factor:** if an AI approval is treated as equivalent to a human one, the degradation gets worse. `[OBSERVED][MEDIUM]` The learning states this; it does not quantify it.

### 3.3 Advisory by construction, so unmeasured by construction

GitHub Copilot's reviewer in Azure DevOps:

- only ever leaves a plain comment;
- never approves and never requests changes;
- never reads replies;
- does not re-review after new commits. `[VERIFIED][HIGH]`

A 2026 CI/CD guide generalises the point: AI review is advisory until it is made a required status check. `[VERIFIED][HIGH]`

The consequence matters more than it first appears. **A dismissed comment leaves no durable disposition record,** so nothing can later join "this comment was dismissed" to "this bug reached users." `[VERIFIED][HIGH]` The dismissal rate and the cost of wrong dismissals are not merely unmeasured. **With default configuration they cannot be measured.** Installing the tool does not mean its findings are acted on.

### 3.4 Vendor success metrics count the wrong thing

- Monday.com reports "800+ potential issues prevented monthly" and 17% of PRs carrying high-severity findings. `[DERIVED][HIGH]`
- Qodo's survey of 609 developers reports that 80% of PRs needed no human comments. `[DERIVED][HIGH]`

All of these are flag counts or sentiment:

- none separates true findings from noise;
- none follows dismissed comments into production;
- "potential issues prevented" presupposes that every flag was both real and acted on, which the E6 false-positive range directly contradicts.

The same vendor's checklist recommends **tracing production incidents back to their PRs**. That is the only mechanism in the whole evidence set that could measure dismissal cost, and **no source reports having done it or publishes a result.** `[DERIVED][HIGH]`

**⚑ SPECULATION:** a vendor has little commercial incentive to publish the outcome of that trace, because it is the one analysis that could show the product's value is lower than its flag counts suggest. The absence of the result is itself mildly informative, though I would not weight it heavily.

---

## 4. Where the quality risk actually lives: integration, not review

The most concrete positive finding in the set does not concern review at all.

- **Semantic merge conflicts are a scale effect.** Changes that each pass review and tests break main when landed together. Across the Mergify dataset this happened on 0.8% of merges at 2–5 engineers and 12.5% at 40 or more. `[VERIFIED][MEDIUM]`
  - That is roughly a 15× increase. Review cannot see this class of failure, because each reviewer sees one change against the *current* main, not the main it will actually land on.
- **The Atlassian Jira intervention** began testing every change against the *future* state of main before merging. `[VERIFIED][MEDIUM]`

  | Metric | Before | After |
  |---|---|---|
  | Merge-related CI failures | 7–10% | nearly zero |
  | Merge-related incidents | 3–5 per week | rare edge cases |
  | Developer satisfaction | 70% | 82% |

  The scale was 800+ developers, 300+ merges a day, 70+ repositories and 30,000 PRs.

**The adoption threshold.** The learning suggests merge-time validation pays for itself at roughly 15–20 engineers on a shared codebase.

- **Caution:** that threshold is **not directly supported** by the two data points given, 0.8% at 2–5 engineers and 12.5% at 40+. It is an interpolation, and the curve between those points is not reported.
- **⚑ MY INFERENCE:** the break-even depends on merge frequency, CI cost and the cost of a broken main in developer-hours. A 12-person team merging 50 times a day could cross it earlier than a 30-person team merging weekly. Compute it from your own broken-main rate rather than from headcount alone.

**Source caveat:** Mergify sells merge queues, so it is an interested party, just as CodeRabbit is for AI review. The corroborating Atlassian case is one organisation with a before/after design and no control. The two results agree, but **one vendor report plus one case study is moderate evidence, not strong evidence.**

---

## 5. Approval gates: the best-supported finding in the set

### 5.1 External approval does not reduce failure

Analysis of the 2014–2017 State of DevOps data, published in *Accelerate* (2018), found that approval by an external body such as a manager or change advisory board:

- had **no correlation** with change failure rate;
- was **negatively correlated** with lead time, deployment frequency and time to restore service;
- was judged by the authors to be **worse than no approval process at all.** `[VERIFIED][HIGH]`

DORA's 2019 research independently found no evidence that more formal external review lowered change failure rates. `[VERIFIED][HIGH]`

This is the strongest claim in the report: replicated across years, published twice, and reaching the same conclusion. It is survey-based and associational, so it cannot rule out that dysfunctional organisations adopt heavy change boards *because* they are dysfunctional. The replication and the consistent direction make it the most bet-worthy result here all the same.

**Scope matters.** The finding concerns approval by an **external body**. It is not about peer review within the team, which the bypass rule below retains.

### 5.2 The vicious cycle

Responding to outages with heavier approvals raises lead times and batch sizes, and that produces larger, riskier releases. `[DERIVED][HIGH]`

- **The 168-hour example** (Octopus): with a board that meets weekly, a change written in one hour can wait 168 hours to reach users. This is arithmetic, **not a measured result.** `[DERIVED][HIGH]`
- **The four-criteria bypass rule** (Octopus). A change skips the board if all four hold:
  1. the team stayed within its error budget for the last 30 days;
  2. the change went through an automated pipeline;
  3. a teammate reviewed it;
  4. it passed tests at the agreed coverage level.

  `[DERIVED][HIGH]`

The rule's value is structural. It concentrates human scrutiny on the changes that fail a criterion, and it gives teams a reason to invest in automation. **No outcome data for the rule itself appears in the learnings.** It is a proposal backed by the DORA finding, not a validated intervention.

---

## 6. Synthesis: a coherent model across the findings

**⚑ MY INFERENCE (a synthesis, not a finding of any single source):**

| Control | What it can see | What it cannot see | Evidence it improves outcomes |
|---|---|---|---|
| External approval (board, manager) | Nothing the author's team cannot | Everything technical | **Negative:** no failure-rate benefit, measurable delay `[VERIFIED][HIGH]` |
| Human peer review | Logic and design in one diff | Interactions with concurrent changes | Not measured in this evidence set |
| AI review, advisory | Patterns in one diff | Interactions; whether its own comments were right | **Unmeasured**; vendor flag counts only `[DERIVED][HIGH]` |
| Merge-time validation against future main | Interactions between concurrent changes | Logic errors that tests do not cover | **Positive**, one vendor report plus one case `[VERIFIED][MEDIUM]` |
| Fast recovery (time to restore) | Everything, after the fact | Nothing is prevented | Correlated with high performance (DORA) `[VERIFIED][HIGH]` |

The pattern across the table: **controls that are mechanical, and that observe the state which will actually ship, have evidence behind them. Controls that rely on human attention over a single diff, or on sign-off from outside the team, do not.** AI review sits awkwardly between the two. It is mechanical, but it inherits the human-attention bottleneck at the moment of dismissal.

---

## 7. How to produce the number no one has published

The learnings prescribe this measurement:

- tag which changes an AI touched;
- count only defects that reached users;
- normalise by change size;
- run for at least two months. `[OBSERVED][MEDIUM]`

Report post-merge defects beside cycle time, never cycle time alone. `[OBSERVED][MEDIUM]`

Below are extensions I would add, each flagged as my own proposal.

### 7.1 A disposition ledger (prerequisite)

**⚑ MY INFERENCE:** nothing else is possible until every AI comment gets a recorded disposition: *fixed*, *dismissed-false-positive*, *dismissed-won't-fix*, or *deferred*. Two routes:

- make the AI check a required status check that clears only when all comments have a disposition; or
- scrape comment resolution state via the platform API.

Without this, the §3.3 gap cannot be closed.

### 7.2 Historical replay for recall, answered in days rather than months

**⚑ MY INFERENCE:** do not wait two months for incidents to accrue.

1. Take the last 6–12 months of production incidents.
2. Trace each to its originating PR. This is the vendor-recommended practice nobody reports doing.
3. Run the AI reviewer on the **pre-merge diff** of those PRs.
4. The share of incident-causing PRs where it flags the causal line is a direct **recall estimate on your own defects.**

This is cheap, needs no production exposure, and yields the single most decision-relevant number available. **Caveat:** the reviewer model may have been trained on public code containing later fixes, so some contamination is possible if your code is public. Hold out private repositories for a cleaner measurement.

### 7.3 Sampled adjudication for precision

**⚑ MY INFERENCE:** each week, have a senior engineer blind-grade a random sample of 30–50 AI comments as true or false positive. This gives a running precision estimate with a confidence interval, and makes it possible to check the 29–45% vendor-adjacent range against your own codebase.

### 7.4 A randomised controlled rollout

**⚑ SPECULATION on feasibility; sound as design.**

- Enable the AI reviewer on a random 50% of PRs (by PR-ID hash, not by team) for one quarter.
- Compare escaped defects per KLOC between the two arms.

This is the only design that separates the reviewer's effect from secular trends such as seasonality, team changes and concurrent AI *authoring* adoption, which confounds every before/after number in §3. It is feasible because PRs are high-volume and independent units.

### 7.5 A severity-gated split

**⚑ MY INFERENCE:** if §7.3 shows a precision gap between high-severity and low-severity flags, make only the high-precision tier blocking and batch the rest into a non-blocking digest. This attacks alert fatigue (§3.2) directly by raising the base rate of the channel engineers actually have to look at.

### 7.6 Integration risk: measure before you buy

**⚑ MY INFERENCE:** before buying a merge queue, measure the current rate of main-branch breakage that is attributable to the combination of individually green PRs rather than to any one of them. If the rate is below about 1%, you are likely in the 2–5-engineer regime of the Mergify curve. Above 5%, the Atlassian result suggests a large, fast win.

---

## 8. Recommendations, ranked by evidence strength

| Priority | Action | Evidence strength |
|---|---|---|
| 1 | Replace external change-board approval with objective bypass criteria (error budget, pipeline, peer review, tests); reinvest in time to restore | **Strong** `[VERIFIED][HIGH]` |
| 2 | Do not add approval layers in response to outages | **Strong** `[DERIVED][HIGH]` |
| 3 | Always report post-merge defects beside cycle time; never accept speed alone as proof of AI-review value | **Moderate:** two directional sources `[OBSERVED][MEDIUM]` |
| 4 | Instrument AI-review dispositions before judging the tool (§7.1) | **Strong** as a necessity `[VERIFIED][HIGH]`; the design is mine |
| 5 | Run a historical incident replay for recall (§7.2) and sampled adjudication for precision (§7.3) before renewing or expanding the AI reviewer | Method only; ⚑ my proposal |
| 6 | Adopt merge-time validation against future main once the measured broken-main rate justifies it | **Moderate** `[VERIFIED][MEDIUM]`, vendor-adjacent |
| 7 | Reject vendor "issues prevented" figures as ROI evidence | **Strong** as critique `[DERIVED][HIGH]` |

---

## 9. Open questions and honest gaps

1. **Independent catch-versus-dismissal data for AI reviewers does not exist in this evidence set.** This is the central gap, not a minor one.
2. **Human peer review efficacy** is untouched by the learnings. I cannot say whether AI review is better or worse than the human review it partially replaces.
3. **The 29–45% false-positive range** has an unknown methodology and provenance within its source.
4. **The Mergify denominator** (153,000 vs 200,000) is unresolved, and the curve between 5 and 40 engineers is not reported. The 15–20-engineer threshold is interpolated.
5. **The four-criteria bypass rule** has no outcome data of its own.
6. **Confounding in DORA 2025:** "AI adoption" bundles authoring and reviewing. The stability decline may come from AI-*written* code (consistent with Uplevel and Cotroneo) rather than from AI review. **The evidence cannot currently separate these two.**

---

## 10. Implications for a code-review skill (`gsd-code-review`)

Given the skill path in the prompt, here is how the findings bear on a review skill's design. **⚑ All of this is my inference.**

- **Emit a disposition-ready output, not prose.** Each finding should have a stable ID, severity, file:line and a confidence score, so that a downstream ledger (§7.1) can record fixed or dismissed. A skill whose findings cannot be joined to later incidents repeats the §3.3 defect.
- **Optimise for precision over volume.** The alert-fatigue mechanism (§3.2) means a noisy reviewer destroys its own true positives. The existing Pre-Report Gate and "Zero Findings Is Valid" doctrine in your global rules is aligned with the evidence here. Keep it; do not relax it to produce more findings.
- **Do not present a clean review as an approval.** An AI "APPROVE" treated as equal to a human approval worsens outcomes (§3.2). The verdict vocabulary should say *what was checked*, not *that the change is safe*.
- **State the observation domain.** A single-diff review cannot see integration breakage (§4). The skill's report should say so explicitly, so nobody reads a clean review as covering merge-combination risk.

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: No source provides an independent, vendor-free measurement of how many AI-reviewer findings are real versus dismissed, so the only trustworthy figure is one the operator measures directly. · Fuente [1] afirma: AI reviewers produce false positives on 29 to 45 percent of their comments, and this figure is presented as an established rate that explains why engineers learn to dismiss feedback.
El conflicto NO está resuelto. Explicación probable: causa no identificada (UNKNOWN).
Para el operador: These sources cannot resolve the conflict: [1] does not say who measured the 29–45% range or how, so treat it as unverified until its provenance is known, and rely on your own acted-on versus escaped-defect counts as [0] recommends.

## Sources

- <https://tianpan.co/blog/2026/04/20/ai-code-review-what-it-catches-misses>
- <https://zipdo.co/ai-code-review-statistics/>
- <https://www.testmuai.com/blog/ai-generated-code-bugs/>
- <https://www.kunalganglani.com/blog/ai-code-review-tools-2026-compared>
- <https://signal65.com/wp-content/uploads/2026/03/Signal65-Insights_Evaluating-AI-Code-Review-Tools.pdf>
- <https://screencli.sh/blog/set-up-automated-pr-review-github-workflow>
- <https://www.qodo.ai/blog/code-review-process/>
- <https://replicas.dev/resources/automated-code-review>
- <https://velt.dev/blog/manual-review-vs-automated-review>
- <https://learn.microsoft.com/en-us/azure/devops/repos/git/copilot-code-reviews?view=azure-devops>
- <https://mergify.com/reports/state-of-merge-queues-2026>
- <https://thenewstack.io/merge-gate-coding-agents/>
- <https://www.atlassian.com/blog/bitbucket/scale-your-code-review-with-custom-merge-checks>
- <https://www.atlassian.com/blog/bitbucket/merge-queues-how-we-ship-faster-with-fewer-incidents>
- <https://www.linkedin.com/posts/daanyaalchaudry_teams-without-mandatory-code-reviews-ship-activity-7396502516173271040-PQ8C>
- <https://www.harness.io/blog/software-release-management>
- <https://dora.dev/capabilities/streamlining-change-approval/>
- <https://www.superblocks.com/blog/software-change-management>
- <https://octopus.com/blog/change-advisory-boards-dont-work>

_Note: 1 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-code-review
- **Depth / breadth:** 2 / 3
- **Queries used:** 5 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1365.4 s
- **Errors during run:** 7
- **Started at:** 2026-09-28T22:21:19Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 2 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE)  — SHORTFALL: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×3, C_PRACTITIONER×4, D_VENDOR×3, UNKNOWN×14 · 0 question(s) refused as vendor-only · 3 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 2, VERIFIED 3, DERIVED 2 · 0 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families C_PRACTITIONER, D_VENDOR, UNKNOWN — _What measured data exists on how many real defects automated or AI-assisted code reviews c_
- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _When developers on real projects receive automated review comments on their changes, what _
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families D_VENDOR, UNKNOWN — _At what point does code review stop catching defects, for example when changes grow too la_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, UNKNOWN — _Which teams reduced or dropped mandatory pre-merge review and did not see more production _
- `COVERED` / HIGH [COUNTEREXAMPLE] — 4 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR, UNKNOWN — _Which software organisations stopped requiring a second person to approve every change bef_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `extract_learnings: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-29. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@anishrbn/release-management-evolution-ch...': page-fetch: https://medium.com/@anishrbn/release-management-evolution-challenges-and-the-future-of-software-delivery-b6b5e01709c0: HTTP Error 403: Forbidden`
- `learning dropped (landscape gate): `

</details>
