# Evidence Report: What AI Code Review Can and Cannot Certify

**Scope:** The request was a path to the `gsd-code-review` skill with no question attached. I have treated the topic as *the evidentiary value of code review, and AI code review in particular, as a gate before shipping*, and I have written the implications section for someone designing or operating that skill.

**Reading guide.** Each claim carries a tag that shows how much weight it can bear.

| Tag | Meaning in this report |
|---|---|
| `[VERIFIED]` | Corroborated by two or more independent sources with concrete cases |
| `[OBSERVED]` | Reported measurement, usually from one primary source, sometimes with partial corroboration |
| `[DERIVED]` | A conclusion inferred from a corpus or from combining sources, not measured directly |
| `[HIGH]` / `[MEDIUM]` | Source quality as graded in the research phase |
| `[SYNTHESIS]` | **My own** inference across the learnings. Not in any source. |
| `[SPECULATION]` | **My own** forecast or design proposal. Unverified. Bet on it accordingly. |

The research base is **six learnings** drawn from roughly **eight sources**. That is thin for a field this active. Section 6 lists every place where a figure rests on a single source.

---

## 1. Executive Summary

1. **A silent AI reviewer is not a passing reviewer.** In a documented case, an AI model reviewed firmware weeks before a flaw in that firmware was exploited for more than $100M, and it reported nothing. In a separate study, Copilot reviewed 878 of 898 files in a suite known to be vulnerable and left zero comments. `[VERIFIED][HIGH]`
2. **Review speed and review value can move in opposite directions.** One team's PR cycle time fell 59% after AI review was introduced, while post-merge defects rose 23% over the same period. The proposed mechanism is noise: false-positive rates of 29–45% teach engineers to dismiss comments. `[OBSERVED][HIGH]`, but it is one team with no control group.
3. **Detection falls steeply as a defect becomes more context-dependent.** Reported rates are 70–85% for local bugs and 0–5% for business-rule violations. When the PR description says the code is safe, vulnerability detection drops by 16–93%. `[OBSERVED][HIGH]`
4. **The fault is often not in the diff at all.** It can sit in production-only data, in configuration, or in a handoff nobody communicated. A six-week clean staging soak made the real cause the *last* thing anyone suspected. `[OBSERVED][MEDIUM]`, `[DERIVED][MEDIUM]`
5. **The popular claim that "80% of incidents come from a change" is unsourced.** It also counts non-code changes, so it cannot be used to argue for more diff review. `[DERIVED][MEDIUM]`
6. **First hypotheses in incident investigations were wrong in 20 of 20 published cases.** `[DERIVED][MEDIUM]` I found an internal arithmetic inconsistency in how this source is summarised (§2.5), and there is a probable selection effect.

**The thesis in one line** `[SYNTHESIS]`: code review, whether done by a human or an AI, is an instrument that sees *text*. Most costly failures live in *behaviour, data, configuration and uncommunicated intent*. So a clean review is a statement about the instrument's aperture, not about the code.

---

## 2. Findings by Theme

### 2.1 Silence is not clearance `[VERIFIED][HIGH]`

**Coldcard (Coinkite) incident**

- Coinkite ran "a top AI model" over its Coldcard firmware weeks before attackers exploited a seed-generation flaw.
- The flaw was introduced in March 2021, so it was about five years old at exploitation.
- Affected firmware: versions 4.0.1 through 4.1.9.
- Losses passed $100M within about a week in July 2026.
- The model found nothing.

**Copilot study (2025)**

- GitHub Copilot reviewed 878 of 898 files (97.8%) in a known-vulnerable test suite.
- It posted no comments at all.

**Stated mechanism.** The failures that matter tend to live in how code behaves at runtime or how it is configured. A reviewer that reads only text cannot see either.

**Caveats.**
- The Coldcard model is unnamed, and we don't know the prompt, the scope, or whether the relevant code path was in the reviewed context.
- "Found nothing" in one run is a single observation.
- The incident is after my training cutoff. I am accepting the research-phase account as given.

`[SYNTHESIS]` A seed-generation flaw is almost by definition a *distributional* property: the output looks random and isn't. That property is invisible to anything that reads the code without measuring its output. This fits the stated mechanism well. It is a textbook case of an instrument that cannot return the other answer.

### 2.2 Throughput versus quality: the noise dynamic `[OBSERVED][HIGH]`

| Metric | Value | Source count |
|---|---|---|
| PR cycle time after AI review | **−59%** | 1 (single SaaS team) |
| Post-merge defects, same period | **+23%** | 1 |
| AI-review false-positive rate | **29–45%** | 1 |
| MRs of 500+ lines rubber-stamped | **73%** | 1 |

- **Mechanism (claimed):** a high false-positive rate trains engineers to dismiss comments quickly, and the dismissal habit carries over to true positives.
- **Corroboration:** a second, independent source recommends tracking *production escapes* and *action rate* over comment volume, and names "noise" and "coverage theater" as failure modes. That corroborates the framing, not the numbers.
- **Earliest warning signal:** a falling rate of acted-on comments.
- **Outcome signal:** production escapes.

**Caveats (mine).**
- The 59%/23% pairing is one team's before/after with no control. Other changes in the same period could explain the defect rise, and the causal story is plausible but not demonstrated.
- The 73% figure does not say whether the rubber stamp was human, AI, or both. In any case the effect is attributed to size, not to AI specifically.

### 2.3 The detection gradient by context-dependence `[OBSERVED][HIGH]`

| Defect class | Reported detection rate |
|---|---|
| Local (null checks, off-by-one) | **70–85%** |
| Logic errors | **10–15%** |
| Cross-module coupling | **5–10%** |
| Business-rule violations | **0–5%** |

**Framing attack / anchoring (March 2026 study)**

- When the change description frames the code as safe, AI vulnerability detection drops by **16–93%**.
- The width of that range suggests a strong dependence on model or setup. That is my reading; the learning does not break it down.
- In a corpus of **25,264 agentic PRs**, the same developer both reviews and edits the work in **79%** of cases.

**The structural point** (a third source, independently): behaviour nobody has encoded cannot be verified statically. A business rule that exists only in people's heads or in documents cannot be caught by *any* reviewer, human or AI, until it is an executable check.

**Caveats.**
- The per-category rates come from one source. The tool, the benchmark and the definition of "caught" are unknown to me.
- Treat the gradient's *shape* as more trustworthy than its exact numbers. Its monotone decline is consistent with the other two sources.

`[SYNTHESIS]` The 79% figure matters more than it looks. An agent-authored PR usually has a description written by the same agent or developer who then reviews it. So the framing effect is not an adversarial edge case. It is the **default operating condition** of agentic PRs: the author's own confidence is fed into the reviewer as context.

### 2.4 The fault is often outside the diff `[OBSERVED][MEDIUM]`

**DNAnexus job-scheduling incident (Kestrel account)**

- The change passed QA and ran cleanly in staging for **six weeks**.
- On **9 May 2023** it failed new jobs immediately after the production deploy. Dated public status-page entries exist.
- **Root cause:** years-old customer templates carried fields that staging's clean, recent data never contained.
- About **45 minutes** were spent suspecting other changes, because this one was considered "proven". The team then had to separate it from a multi-change deploy bundle before rolling it back.
- **Insight:** a long clean soak works *against* the investigation, because it pushes the true cause to the bottom of the suspect list.

**Change attribution** `[DERIVED][MEDIUM]`

- "Up to 80% of major incidents trace to a recent change" appears in a ServiceNow post **without a source**.
- The Sherlocks corpus counts config values, feature flags, certificate rotations and dependency updates as "changes".
- Concrete cases in the sources:
  - A connection-pool setting changed three days earlier.
  - A data shape that existed only in production (the DNAnexus case).
  - A manufacturing case where a chemical concentration was raised from 15% to 22%. Production approved it, and the maintenance team was never told.
- **None of the sources measures how often the fault was visible in the changed lines.**
- **Recurring pattern:** a change whose effect lands on someone who was never told about it.

**Implication:** change-attribution statistics say little about whether diff review would have prevented an incident. Change governance has to cover configuration, data and handoffs, not only code.

### 2.5 Investigation epistemics `[DERIVED][MEDIUM]`

**The Sherlocks AI corpus, as reported:**

| Measure | Value |
|---|---|
| Published real investigations | 20 |
| Cases where the first, obvious explanation was wrong | **20 of 20** |
| Hypotheses tested | 157 (≈7.9 per incident) |
| Hypotheses rejected on evidence | 94 (≈60%) |
| Cases where the next question needed a system investigators could not access | **8 of 20** |

The eventual causes were often environmental rather than code: a missing credential object, a monitoring collector that had restarted, a single unbounded query.

**⚠ Arithmetic inconsistency I found.** The learning describes 94 rejections as "a little over three dead ends per incident". But 94 ÷ 20 = **4.7**. The figure that *is* "a little over three" is (157 − 94) ÷ 20 = **3.15**, which is the hypotheses per incident that were **not** rejected. Either the summary mislabelled which quantity it meant, or the source defines "dead end" differently. In either case, **use 4.7 rejected hypotheses per incident** if you quote this. Treat the "three" as unreliable until the primary source is checked.

**⚠ Probable selection effect** (my assessment). The corpus comes from a vendor that sells investigation tooling. "20 of 20 first hypotheses wrong" is exactly what a set of *published* investigations would show, because cases where the obvious answer was right are not interesting enough to write up. The finding is best read as *"the obvious answer being wrong is common enough to design for"*, not as a base rate.

**What still holds:** a post-incident report with one tidy root cause, no list of rejected alternatives and no named blind spots is weak evidence. Access gaps block real investigations, 8 of 20 in this corpus.

---

## 3. Cross-Cutting Synthesis `[SYNTHESIS]`

All six learnings express one structural fact from different sides:

> **Review observes the diff. Incidents are caused by the diff *composed with* runtime behaviour, data, configuration, and the people who were never told.**

| Blind spot | Where it appears | Why review cannot see it |
|---|---|---|
| Runtime distribution | Coldcard seed generation | The property exists only in executed output |
| Production-only data | DNAnexus templates | The input population is absent from both the review and staging |
| Configuration and flags | Connection-pool case; Sherlocks change classes | Not in the code diff at all |
| Uncommunicated intent | 15% → 22% concentration | The affected party is outside the approval graph |
| Unencoded business rules | 0–5% detection | No artifact exists to compare against |
| Author framing | 16–93% drop; 79% self-review | The reviewer's context is supplied by the party under review |
| Reviewer fatigue | 29–45% false positives, 73% stamping | The instrument's own noise degrades the human consumer |

**The counter-intuitive dynamic.** Several apparent *proofs* of safety actively reduce safety:

- A clean AI review lowers scrutiny.
- A long staging soak moves the true cause down the suspect list.
- A faster cycle time looks like success while defects rise.
- A confident PR description suppresses detection.

Each of these is a green signal from an instrument that could not have returned red for the failure class in question. The report's central recommendation follows from that: **gate on evidence the instrument can actually produce, and label everything else as unjudged.**

---

## 4. Implications for the `gsd-code-review` Skill `[SPECULATION]`

These are design proposals derived from the evidence. None has been tested.

### 4.1 Verdicts need a fourth outcome

- Replace APPROVE/WARNING/BLOCK-only output with an explicit **`UNJUDGED: <class>`** field. It would list the defect classes this review structurally could not assess: runtime distribution, production data shapes, config, business rules with no executable test, cross-module effects outside the context window.
- **Why:** this turns silence from implicit clearance (§2.1) into a stated aperture. It is the "zero findings is valid" doctrine with the missing half added. Zero findings is valid *about what was examined*.

### 4.2 Strip or quarantine author framing

- Run the review pass **first with the PR description withheld**, then a second pass with it.
- Report any finding that appears only in the blind pass as "suppressed by framing".
- **Why:** the 16–93% framing effect (§2.3), combined with 79% self-review on agentic PRs, makes the description an adversarial input by default.
- This costs one extra pass. It is cheap relative to the effect size, *if* the effect replicates on the model in use.

### 4.3 Demand runtime evidence for high-stakes paths

- For changes touching entropy, crypto, money, persistence or scheduling, require an artifact showing the code **ran**: a test that executed, output, a trace. The review text alone should not be enough.
- This aligns with the existing "compiles ≠ works" and "develop here, prove there" doctrine. The Coldcard case is the external validation of that doctrine.

### 4.4 Ask the production-delta question

Every risky change should answer one required prompt: *"What does production hold that the test environment has never seen?"* This covers legacy data shapes, customer templates, old config values and long-lived records. It is the DNAnexus lesson turned into a checklist field.

### 4.5 Size gate

For diffs of 500+ lines (73% rubber-stamp rate), refuse a single verdict and require decomposition, or emit findings per region with an explicit coverage count ("judged N of M hunks"). A review that does not report its denominator can pass on nothing.

### 4.6 Measure the skill by escapes, not output

Instrument three numbers:

1. **Action rate:** the share of findings that led to a code change. This is the leading indicator of noise fatigue.
2. **False-positive rate:** watch the 29–45% band.
3. **Production escapes attributable to reviewed PRs.** This is the only outcome metric.

Comment volume and cycle time should be explicitly **not** success metrics (§2.2).

### 4.7 Fund encoding business rules over more review

Given 0–5% detection on business rules, the highest-return use of the skill may be to **flag business-rule-bearing changes that lack an executable test**, instead of trying to judge them. "This changes pricing logic; no test encodes the rule; UNJUDGED" is more honest and more actionable than a guess.

---

## 5. Contrarian Angles and Things You May Not Have Considered

1. **AI review may be net-negative for mature teams** `[SPECULATION]`. If a team already catches local bugs through types, linters and tests, AI review adds mostly the 70–85% local-bug band, which is redundant, plus 29–45% noise. The marginal detection is low and the fatigue cost is real. The 59%/23% case is consistent with this, but does not prove it.
2. **Review could be retargeted at the handoff graph rather than the code** `[SPECULATION]`. The 15% → 22% case and the "change lands on someone never told" pattern suggest a reviewer whose main question is *"who consumes this, and were they notified?"* That is dependency and ownership analysis, not correctness analysis, and it may be more valuable.
3. **Long soak should raise suspicion, not lower it, when data is the differentiator** `[SYNTHESIS]`. The standard runbook heuristic of "ruling out the long-soaked change first" is exactly backwards when the failure is data-dependent.
4. **Investigation reports should be reviewed like PRs** `[SPECULATION]`. Require a rejected-hypotheses list and a named blind-spots section. A root-cause document with neither is the incident-response equivalent of a clean AI review.
5. **Adversarial framing as a red-team test for the reviewer itself** `[SPECULATION]`. Periodically feed the review skill known-vulnerable diffs with reassuring descriptions. If detection drops, the skill has the framing vulnerability, and you have a positive control that measures it. This is a standing drill, not a one-off.

---

## 6. Evidence Quality Audit

| Claim | Tag | Independent sources | Principal weakness |
|---|---|---|---|
| AI silence on known-flawed code | `[VERIFIED][HIGH]` | 2 | Coldcard model and prompt unnamed; post-cutoff event |
| −59% cycle time / +23% defects | `[OBSERVED][HIGH]` | 1 (+1 on framing only) | Single team, no control, confounding possible |
| 29–45% false positives | `[OBSERVED][HIGH]` | 1 | Tool and measurement method unknown |
| 73% stamping at 500+ lines | `[OBSERVED][HIGH]` | 1 | Unclear whether human or AI |
| Detection gradient 70–85% → 0–5% | `[OBSERVED][HIGH]` | 1 for numbers; 3 for shape | Benchmark undisclosed |
| Framing drop 16–93% | `[OBSERVED][HIGH]` | 1 | Very wide range, likely model-dependent |
| 79% self-review, 25,264 PRs | `[OBSERVED][HIGH]` | 1 | Corpus provenance not detailed |
| DNAnexus six-week soak case | `[OBSERVED][MEDIUM]` | 1 + public status page | Single narrative account |
| 20/20 first hypotheses wrong | `[DERIVED][MEDIUM]` | 1 (vendor) | Publication and selection bias; **per-incident arithmetic inconsistent** |
| "80% of incidents from change" | `[DERIVED][MEDIUM]` | Unsourced original | No measurement of diff-visibility exists in any source |

**Overall:** the *direction* of the findings is well supported, because several independent sources converge on "review sees text, failures live elsewhere". The *magnitudes* are mostly single-source and should not be quoted as base rates.

---

## 7. Open Gaps

1. **No source measures the share of incidents whose cause was visible in the reviewed diff.** This is the single most decision-relevant missing number. Without it, neither "review more" nor "review less" is evidence-based.
2. **No controlled comparison** exists of AI-reviewed versus non-AI-reviewed teams on production escapes.
3. **The framing effect has not been broken down by model.** The 16–93% range is too wide to act on without knowing where the model you use falls.
4. **The Sherlocks per-incident figure needs checking against the primary source** (4.7 versus ~3.15).
5. **No evidence** on whether withholding the PR description (§4.2) actually recovers detection. It is a plausible intervention, not a measured one.
6. **Business-rule detection at 0–5%** has no counterpart measurement for *human* reviewers in these sources. The claim that no reviewer can catch an unencoded rule rests on argument, not data.

**Bottom line:** treat any code-review verdict, including one from this skill, as a statement bounded by its aperture. Make the aperture explicit in the output. Measure the skill by production escapes. And require runtime or production-delta evidence wherever the failure class is one that text cannot reveal.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://arxiv.org/abs/2505.17928>
- <https://tianpan.co/blog/2026/04/20/ai-code-review-what-it-catches-misses>
- <https://aq.dev/guides/what-ai-code-review-can-and-cannot-catch/>
- <https://qodex.ai/blog/automated-code-review>
- <https://www.appsecmaster.net/blog/automated-code-review/>
- <https://usekestrel.ai/blog/causal-pr-search>
- <https://www.sherlocks.ai/blog/root-cause-analysis-for-production-incidents>
- <https://whytrace.com/en/blog/E10_rca-manufacturing>
- <https://www.servicenow.com/community/process-mining-blog/identifying-incidents-caused-by-changes-with-process-mining/ba-p/3287957>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-code-review
- **Depth / breadth:** 2 / 3
- **Queries used:** 4 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 967.4 s
- **Errors during run:** 5
- **Started at:** 2026-09-28T07:35:57Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE)  — SHORTFALL: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×5, B_ACADEMIC×2, C_PRACTITIONER×1, D_VENDOR×1, UNKNOWN×5 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 3, VERIFIED 1, DERIVED 2 · 1 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, B_ACADEMIC, D_VENDOR, UNKNOWN — _What measured data exists on how often defects flagged by automated or AI-assisted code re_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _At what point does an automated code review stop catching the defects that matter, for exa_
- `THIN` / MEDIUM [EVIDENCE] — 4 source(s), families A_MEASURED, UNKNOWN — _When companies trace their production incidents back to the change that caused them, how o_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `extract_learnings: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-28. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@raghavendra.jois/automating-incident-man...': page-fetch: https://medium.com/@raghavendra.jois/automating-incident-management-for-change-induced-production-outages-e2a36dbfc690: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `web_search 'Which teams adopted automated or AI-assi...': ddg: 0 hits parsed (possible block or empty SERP); brave: BRAVE_API_KEY not set; apify: APIFY_TOKEN / APIFU_API_KEY not set`

</details>
