# Code Review Effectiveness: What the Evidence Supports, What It Doesn't, and What to Do About It

*Research synthesis, 2026-09-29. Context: input for the `gsd-code-review` skill.*

---

## 0. How to read this report

Every claim carries the tags it arrived with. Where I add analysis, arithmetic or background knowledge of my own, it is marked separately so it cannot pass for research.

| Tag | Meaning | How much to bet |
|---|---|---|
| **[VERIFIED][HIGH]** | Corroborated by more than one independent source with specific figures | Plan on it, but note any secondary-citation caveats |
| **[OBSERVED][HIGH]** | A measured figure from a named organization or study | Plan on it for that organization's context; check transferability |
| **[DERIVED][LOW]** | Inferred from sources that overlap, share a vendor, or propose rather than measure | Directional only; don't use as a hard threshold without your own data |
| **[AUTHOR-ARITHMETIC]** | My recomputation from figures in the learnings | As strong as its inputs |
| **[AUTHOR-BACKGROUND]** | My own prior knowledge, not produced by this research | Verify before relying on it |
| **[HYPOTHESIS]** | Speculation or prediction | Explicitly unproven |

**Overall evidence quality:** thin in places. Six learnings underlie this report. Two are HIGH-confidence measurements (§2, §3). One is HIGH-confidence but rests on secondary citations of 1976–2013 studies (§1). Three are LOW-confidence and lean heavily on one vendor, SmartBear (§4, §5). No learning covers AI-reviewer *recall* (bugs caught) in production. No learning covers defect *severity* weighting. Those gaps are material and are listed in §7.

---

## 1. Executive summary

1. **Process sets the detection rate; the reviewer doesn't.** Informal PR-style review removes about 15–30% of defects present. Prepared, paced inspection removes about 60–90% [VERIFIED][HIGH]. Most review comments are about clarification and style, not defects; one analysis puts defect-identifying comments at about 15% [VERIFIED][HIGH].
2. **Size and pace are the controllable variables.** 70–90% discovery appears only at ≤200–400 lines, ≤60–90 minutes, and below about 500 LOC/hour [VERIFIED][HIGH] / [DERIVED][LOW]. The two confidence levels conflict for the same thresholds; see §4.
3. **AI code-review precision in production is unmeasured by anyone independent of a vendor.** The "developer acted on it" proxy ranges from 0.9% to 73.8% depending on tool and measurement design [OBSERVED][HIGH]. LLM-as-judge usefulness scoring does no better than "mark everything useful" [OBSERVED][HIGH].
4. **Noise has a measurable cost and a known governance pattern.** Tencent: 76% false alarms at 10–20 minutes each [OBSERVED][HIGH]. Google Tricorder disables any check whose "Not useful" rate exceeds 10% [OBSERVED][HIGH].
5. **Heavier review is not better review.** Lightweight tool-assisted review matched formal inspection's yield in under 20% of the time. Two reviewers is about optimal. Spot-checking 20–33% still lowered defect density through author behaviour [DERIVED][LOW].
6. **Rubber-stamping has a detectable signature:** zero-comment approvals on risky code, plus concentration of review load on a few people [DERIVED][LOW].

**Bottom line:** treat code review as a noisy, bounded-capacity instrument. Its yield is governed by change size, pace, reviewer load and signal-to-noise. Don't treat it as a primary quality gate. Adopt an AI reviewer only under a noise budget you measure yourself.

---

## 2. Human review: effectiveness is a property of the process

### 2.1 The headline range

- Across studies attributed to IBM (Fagan, 1976), AT&T (1987), HP (1996) and Microsoft (2013), **informal PR-style review removes ~15–30% of defects present**, while **prepared and paced inspections remove ~60–90%** [VERIFIED][HIGH].
- SmartBear's analysis of **2,500 Cisco reviews covering 3.2M lines** found **70–90% discovery only when a review stayed under 200–400 lines and 60–90 minutes** [VERIFIED][HIGH].
- Kemerer and Paulk report a range from **~30% to over 90%** depending on process [VERIFIED][HIGH].
- **Caveat carried from the source:** the historical attributions are *secondary citations* and were not checked against the original papers [VERIFIED][HIGH, with that caveat]. The HIGH tag reflects agreement between sources on the *range*, not verification of each attribution.

### 2.2 What reviewers actually spend time on

- Microsoft's Bacchelli and Bird study, and a secondary analysis claiming **only ~15% of comments identify defects**, both indicate that **most review effort goes to clarification and style rather than bug-finding** [VERIFIED][HIGH].
- **Possible citation inconsistency:** the learning dates Bacchelli and Bird to 2015 while also listing "Microsoft (2013)". My recollection is that Bacchelli and Bird's *Expectations, Outcomes, and Challenges of Modern Code Review* appeared at ICSE 2013. The "~15% of comments are defect-related" figure is more commonly associated with Czerwonka et al., *Code Reviews Do Not Find Bugs* (Microsoft, 2015) [AUTHOR-BACKGROUND]. That may explain the conflated date. The substantive claim is unaffected, but cite the primary papers before quoting either figure externally.

### 2.3 Implication

- Detection rate is set by *how* review is run. The same reviewers, given large skimmed changes, will let most defects through [VERIFIED][HIGH].
- **Capability this unlocks:** stop treating PR review as the main defence against production bugs. Reserve structured, prepared review for high-risk changes, and fund testing and staged rollout for the rest [VERIFIED][HIGH, as stated in source].
- **Contrarian reading** [HYPOTHESIS]: if roughly 85% of review output is knowledge transfer and style, then review's real ROI may be *organizational* (shared understanding, bus-factor reduction) rather than *defect-removal*. That argues for measuring and optimizing it on those terms, and for moving style entirely to formatters and linters so the human budget isn't spent there.

---

## 3. AI code review: precision is the missing number

### 3.1 The measurement vacuum

As of July 2026, **no vendor-independent measurement exists of how precise AI code reviewers are in real production** [OBSERVED][HIGH].

| Measurement | Figure | Design caveat |
|---|---|---|
| Gan et al.: "developer acted on comment", 16 tools, 178 OSS repos | **0.9%–19.2%** | Open-source, voluntary adoption [OBSERVED][HIGH] |
| Human reviewer comments, same proxy | **~60%** | Baseline for comparison [OBSERVED][HIGH] |
| Cihan et al. at Beko | **73.8%** | Counted **merged PRs only**, and developers were **required to mark every comment before merging** [OBSERVED][HIGH] |
| Qodo 2025 report (609 developers) | Words "false positive" and "precision" **never appear** | Vendor survey [OBSERVED][HIGH] |
| Qodo's self-designed benchmark | Winner (Qodo) scored **60.1% F1** | Vendor built the benchmark and won it [OBSERVED][HIGH] |
| Best LLM judge of comment usefulness | **MCC ≈ 0; F1 0.76** vs **0.799** for "always useful" baseline | The judge is worse than a constant [OBSERVED][HIGH] |

### 3.2 Why the Beko figure should not be compared to Gan et al.

[AUTHOR-ARITHMETIC / analysis] The two numbers measure different things:
- **Survivorship:** counting only merged PRs drops the PRs that died, possibly *because of* noisy review. That inflates the rate.
- **Forced interaction:** making developers mark every comment before merge turns "acted on" into partly "clicked something in order to merge". The measurement changes the behaviour it reports.
- The resulting 0.9% → 73.8% spread is roughly 80× and says more about instrument design than tool quality. **Neither number is a precision measurement.**

### 3.3 LLM-as-judge is disqualified as an evaluator here

- An MCC of about zero means the judge's labels are uncorrelated with ground truth. The "always useful" baseline beating it on F1 (0.799 vs 0.76) confirms that it adds no information [OBSERVED][HIGH].
- **Consequence:** any vendor dashboard or internal pipeline that scores AI review comments with an LLM judge measures nothing [DERIVED from the above, author inference]. This directly affects any automated review skill that self-grades.

### 3.4 Capability

Decline to buy or renew an AI code-review tool on "catches N% of bugs" or "PRs need no human" claims unless the vendor states **its false-positive rate and who built the ground truth**. Otherwise, require a pilot in which your own engineers sample and grade the comments [OBSERVED][HIGH]. **Reading a sample yourself is currently the only reliable method** [OBSERVED][HIGH].

---

## 4. The economics of noise

### 4.1 Tencent: what false alarms cost

- **76% of 433 real alarms** (328 false) from an in-house analyzer, September 2024 – June 2025 [OBSERVED][HIGH].
- **10–20 minutes of triage per alarm.** Every 100 alarms costs about **13–25 hours** on false alarms alone [OBSERVED][HIGH]. [AUTHOR-ARITHMETIC: 100 × 0.76 × 10–20 min = 12.7–25.3 h. Consistent.]
- The authors estimate the **true false-positive rate is above 90%** [OBSERVED][HIGH as a reported estimate; the >90% itself is the authors' inference, not a measurement]. That implies the observed 76% is a *floor*: some alarms marked "true" may not survive scrutiny.

### 4.2 Google Tricorder: the governance pattern that works

- Review-stage checks must stay under a **10% "effective false positive" rate**, measured by reviewers clicking **"Not useful"** [OBSERVED][HIGH].
- **Any analyzer that exceeds the threshold is disabled until its owners fix it** [OBSERVED][HIGH].
- 2018 volume: about **250 "Not useful" vs over 5,000 "Please fix" clicks per day** [OBSERVED][HIGH]. [AUTHOR-ARITHMETIC: about 4.8% of clicks were "Not useful", comfortably below the threshold.]
- **Note what "effective" means:** it is *perceived* usefulness by the person reading the finding, not ground-truth correctness. A technically correct finding a developer won't act on counts as a false positive. That definition is deliberate, and it is arguably the right one for a tool whose output is consumed by humans [AUTHOR-BACKGROUND / analysis].

### 4.3 Bot-only review and merge outcomes

- MSR 2026: PRs reviewed **only by bots merged 45.2%** of the time vs **68.4%** for human-reviewed PRs (p < 0.001). Comments on abandoned PRs were mostly low-signal [OBSERVED][HIGH].
- **The authors caution that this is correlation, not causation** [OBSERVED][HIGH]. Plausible confounders [HYPOTHESIS]: bot-only PRs may skew toward drive-by contributions, dependency bumps or low-priority work that would have been abandoned anyway. Humans may choose to engage precisely with PRs that are likely to land.

### 4.4 Capability

Set an **explicit noise budget** for any automated review or scanning tool, with a **rule that a check exceeding it is switched off**. Judge the tool on **reviewer hours spent on junk**, not on bugs found [OBSERVED][HIGH].

---

## 5. Human limits: size, pace, headcount, fatigue

### 5.1 Size and pace ceilings

- Detection drops sharply beyond **~400 lines per session**, beyond **~60 minutes in one sitting**, or faster than **~500 LOC/hour**. Within 200–400 lines over 60–90 minutes, reviewers found 70–90% of defects [DERIVED][LOW].
- Above the ceiling, reviewers skim. **Subtle logic, edge-case and security flaws get through, while the approval looks exactly like a thorough one** [DERIVED][LOW].
- **Confidence conflict:** the same 200–400 line / 60–90 min figures appear in §2 under [VERIFIED][HIGH] and here under [DERIVED][LOW]. The reason given for LOW is that **two of the three corroborating sources trace back to one vendor's (SmartBear's) research**. A third is a Microsoft Research citation of decision fatigue at about 400 lines/session. My reading [AUTHOR-ANALYSIS]: the *existence* of a size/pace ceiling is well supported. The *specific numbers* are effectively a single-source finding, from a vendor that sells review tooling and rests on one company's (Cisco's) review culture. Treat 400 lines as a reasonable default, not a law.
- [AUTHOR-ARITHMETIC] The thresholds are internally consistent: 200–400 lines in 60–90 minutes is about 133–400 LOC/hour, under the 500 LOC/hour cliff.
- **Capability:** a hard ceiling on how much change one person reviews at once. Treat a larger submission as a **planning failure to send back**, not a review to push through [DERIVED][LOW].

### 5.2 Heavier is not better

- In the Cisco study, lightweight tool-assisted review took **under 20% of the time** of formal inspection, which averaged **9 hours per 200 lines with up to six people**, and **found as many bugs** [DERIVED][LOW]. [AUTHOR-ARITHMETIC: under about 1.8 person-hours per 200 lines vs 9.]
- **Spot-checking only 20–33% of code still lowered defect density**, because authors checked their own work more carefully when they knew it might be reviewed [DERIVED][LOW].
- **Two reviewers catch most defects.** A third or more spreads responsibility so thinly that each assumes someone else is being thorough [DERIVED][LOW]. Two other sources independently put the optimum at two.
- **Capability:** stop paying for more reviewers, formal inspection meetings or every-line review on the assumption that they catch more defects [DERIVED][LOW].

### 5.3 Rubber-stamp detection

- **Signature:** an **approval with no comments on a change that touched risky code** [DERIVED][LOW]. Two independent sources name this.
- Usually **accompanied by** review work concentrated on a few people and a rise in after-hours reviews [DERIVED][LOW].
- **Proposed alarm thresholds (not measured results):** one reviewer carrying **more than 3× the average load**, or the **top three reviewers doing more than 50%** of all reviews [DERIVED][LOW].
- If escaped bugs keep tracing to the same overloaded reviewer pool, **the fix is to spread the load and shrink the changes, not to demand more rigor** [DERIVED][LOW].
- **Capability:** detect review failure *before* customer-facing defects, instead of waiting for incidents [DERIVED][LOW].
- **Caveat** [AUTHOR-ANALYSIS]: "zero comments" is not proof of a rubber stamp, because a genuinely clean change deserves a silent approval. The signal is the *conjunction* of zero comments, risky path touched, and overloaded reviewer. Any one alone will produce false alarms, which is §4's lesson applied to the monitor itself.

---

## 6. Synthesis: a consistent model across human and AI review

[AUTHOR-ANALYSIS, built from the tagged findings above]

All six learnings fit one frame: **review is an attention-limited detector whose output is only as valuable as its signal-to-noise ratio at the point of human consumption.**

| Failure mode | Human reviewer | AI / static reviewer | Shared control |
|---|---|---|---|
| Input exceeds capacity | >400 LOC, >60 min → skim [DERIVED][LOW] | Large diffs, lost context [HYPOTHESIS] | Cap change size |
| Output mostly not defects | ~15% of comments are defects [VERIFIED][HIGH] | 0.9–19.2% acted on [OBSERVED][HIGH] | Measure acted-on rate by sampling |
| Noise trains people to ignore it | Rubber-stamp approvals [DERIVED][LOW] | 76% false alarms, 10–20 min each [OBSERVED][HIGH] | Noise budget with auto-disable [OBSERVED][HIGH] |
| Self-assessment unreliable | Approval looks thorough regardless [DERIVED][LOW] | LLM judge MCC ≈ 0 [OBSERVED][HIGH] | Independent human grading of a sample |
| More reviewers ≠ more coverage | Diffusion beyond 2 [DERIVED][LOW] | Stacking bots → bot-only PRs merge less (correlational) [OBSERVED][HIGH] | Two strong reviewers beat many weak ones |

**Contrarian implication** [HYPOTHESIS]: adding an AI reviewer to a human process can *lower* total defect detection even if the AI finds real bugs. If its noise consumes the reviewer's fixed attention budget, or conditions reviewers to dismiss findings, the human's 15–30% can erode faster than the AI adds. No learning measured this interaction. It is the most important open question for anyone deploying AI review.

---

## 7. Gaps: what this research did NOT establish

These are findings too, and they limit every recommendation above.

1. **No production recall figure for AI reviewers.** We know acted-on rates, not what fraction of real defects AI tools catch. "Catches N% of bugs" claims are unverifiable from this evidence base [OBSERVED][HIGH that the gap exists].
2. **No severity weighting.** All detection rates count defects equally. A process that catches 30% of defects but 90% of security-critical ones would look identical to one that catches the reverse. Nothing here addresses that.
3. **Primary sources unverified** for the historical inspection studies (§2.1) [stated in source].
4. **Single-vendor dependence** for size/pace/headcount thresholds (§5), mostly SmartBear on Cisco data.
5. **Age of the human-review evidence.** Core studies span 1976–2013 plus a Cisco study. Modern monorepos, stacked diffs, CI-heavy workflows and AI-assisted *authoring* may shift the curves. [HYPOTHESIS: AI-authored code may produce larger, more uniform-looking diffs that make the size ceiling bind harder.]
6. **Human–AI interaction effects** (§6) are unmeasured.
7. **The rubber-stamp thresholds are proposals**, not validated detectors [DERIVED][LOW].

---

## 8. Recommendations

### 8.1 For a team's review process

| # | Action | Evidence basis |
|---|---|---|
| 1 | Cap reviewable change size (default ~400 LOC). Bounce larger PRs as planning failures | [DERIVED][LOW] + [VERIFIED][HIGH] range |
| 2 | Two reviewers maximum by default. Route high-risk paths to *prepared* review (checklist, time-boxed, author annotations) | [DERIVED][LOW]; [VERIFIED][HIGH] for prepared vs informal |
| 3 | Move all style/format comments to automated formatters so human attention goes to logic | [VERIFIED][HIGH] (~85% non-defect comments) + [AUTHOR-ANALYSIS] |
| 4 | Fund tests, staged rollout and canaries as the *primary* defect barrier; treat review as secondary | [VERIFIED][HIGH] |
| 5 | Monitor the conjunction: zero-comment approval + risky path + reviewer load >3× mean or top-3 >50% | [DERIVED][LOW] |
| 6 | Consider random spot-review (20–33%) of low-risk changes rather than every-line review | [DERIVED][LOW] |

### 8.2 For evaluating or deploying an AI reviewer

| # | Action | Evidence basis |
|---|---|---|
| 1 | Demand vendor FP rate plus ground-truth provenance; otherwise require a pilot | [OBSERVED][HIGH] |
| 2 | Pilot design: engineers grade a **random** sample of comments (not self-selected, not merged-only, not forced-marking) | [OBSERVED][HIGH] Beko design flaws |
| 3 | Set a Tricorder-style budget: ≤10% "not useful" per check category; auto-disable above it | [OBSERVED][HIGH] |
| 4 | Track **reviewer-hours spent on junk** as the primary cost metric | [OBSERVED][HIGH] |
| 5 | Never use an LLM judge to score the reviewer's usefulness | [OBSERVED][HIGH] |
| 6 | Never allow bot-only approval as the sole gate on merge | [OBSERVED][HIGH] (correlational) + [HYPOTHESIS] |
| 7 | Measure the human+AI combination against human-only on the same sample, to test the §6 attention-erosion hypothesis | [HYPOTHESIS] |

### 8.3 Implications for the `gsd-code-review` skill

[HYPOTHESIS / AUTHOR-ANALYSIS] These follow from the evidence. I have not inspected the skill's current implementation.

- **Refuse, don't skim, oversized diffs.** Past a size ceiling, the skill should split the review into bounded chunks by file or subsystem, or report the diff as too large to judge. The human-review literature says an oversized review looks exactly like a thorough one. An automated reviewer that returns a confident verdict on a 3,000-line diff reproduces that failure.
- **Default to few, high-confidence findings.** The existing Pre-Report Gate and "Zero Findings Is Valid" doctrine (`rules/common/code-review.md`) align with the evidence. Tricorder and Tencent both show that noise, not missed bugs, is what kills adoption.
- **Log findings with a disposition field** (fixed / not useful / deferred) so the skill's own effective-FP rate is measurable over time. Without it, the skill has the same measurement vacuum as the commercial tools in §3.
- **Never self-grade with an LLM judge.** Any "quality score" the skill emits about its own findings is, per §3.3, uninformative.
- **Report which plane the review observed.** A static read of a diff is not evidence that the change works. The verdict should say "diff-reviewed", not "verified".

---

## 9. One-paragraph takeaway

Code review, human or machine, is a bounded-attention detector. Its yield depends on how much you feed it, how fast, and how much noise it emits. Informal review catches roughly a quarter of defects [VERIFIED][HIGH]. Disciplined, size-capped review catches most of them [VERIFIED][HIGH], with thresholds that are directionally sound but single-vendor [DERIVED][LOW]. AI reviewers currently have **no independent production precision data at all** [OBSERVED][HIGH], and automated judging of their usefulness is no better than a constant [OBSERVED][HIGH]. The one proven governance pattern is Google's: measure "not useful" at the point of consumption and switch off anything over 10% [OBSERVED][HIGH]. Build that instrument before buying, expanding or trusting any reviewer.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://codequiry.com/blog/the-code-review-metrics-that-actually-predict-production-failures>
- <https://labhub.hopto.org/blog/2026-07-17-ai-code-review-measured-evidence?lang=en>
- <https://autotomy.dev/blog/pr-reviews-catch-15-to-30-percent-defects/>
- <https://rockstardeveloperuniversity.com/code-review-statistics/>
- <https://ascii.co.uk/news/article/news-20260105-2f9e95fd/code-review-catches-only-15-of-production-bugs-study-finds>
- <https://codepulsehq.com/guides/code-reviewer-best-practices>
- <https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/>
- <https://dev.to/rahulxsingh/code-review-best-practices-the-complete-guide-for-engineering-teams-2026-52a4>
- <https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/metrics-for-code-review.html>
- <https://www.propelcode.ai/blog/code-review-burnout-engineering-managers-guide>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-code-review
- **Depth / breadth:** 2 / 3
- **Queries used:** 4 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1233.1 s
- **Errors during run:** 11
- **Started at:** 2026-09-28T22:42:51Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: UNRATED)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×1, C_PRACTITIONER×1, D_VENDOR×3, UNKNOWN×9 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 2, VERIFIED 1, DERIVED 3 · 4 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: unavailable)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _What measured data exists on how many real defects code review actually catches before mer_
- `UNCLASSIFIED` / LOW [COUNTEREXAMPLE] — 4 source(s), families D_VENDOR, UNKNOWN — _When the original IBM, AT&T, HP and Microsoft studies are read directly, do any of them ac_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families D_VENDOR, UNKNOWN — _At what size of change, level of reviewer fatigue, or rate of false alarms does code revie_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://eden.dei.uc.pt/~mvieira/Fagan02.pdf...': page-fetch: https://eden.dei.uc.pt/~mvieira/Fagan02.pdf: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010)>`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `relevance filter unavailable: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-29. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `generate_serp_queries: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-29. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `no SERP queries generated`
- `web_search 'Why do reviewers, human or automated, mi...': ddg: 0 hits parsed (possible block or empty SERP); brave: BRAVE_API_KEY not set; apify: APIFY_TOKEN / APIFU_API_KEY not set`
- `contradiction detection unavailable: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-29. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`

</details>
