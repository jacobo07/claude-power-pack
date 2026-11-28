# Running `/gsd-autonomous --ws wsr100` Unattended: Reliability Evidence and Run Design

**Scope.** Your message invokes `gsd-autonomous` against workstream `wsr100`, and asks for a research report built from the supplied learnings. This report is that deliverable: a decision memo on whether to run a multi-phase milestone (discuss → plan → execute per phase, then audit → complete → cleanup) without supervision, and how to configure it if you do.

**What this report does not cover.**
- I did **not** execute the workflow.
- I did **not** read `.planning/ROADMAP.md`, `.planning/STATE.md` or any `wsr100` artifact. I don't know how many phases remain, what they touch, or whether the workstream exists in this worktree (`wt_keosdtk_home`, branch `keosdtk-home`).
- Every statement below about `wsr100` itself is therefore **[UNVERIFIED]**.

**Tag legend.**
- Carried from the research: `[OBSERVED]` measured by a source · `[VERIFIED]` corroborated by two or more independent sources · `[DERIVED]` inferred from sources · `[HIGH]/[MEDIUM]/[LOW]` source quality.
- Mine: `[ARITHMETIC]` computed from source figures · `[RECALLED-MEMORY]` from this project's memory files, not re-verified this session · `[SPECULATION]` prediction.

---

## 1. Bottom line

1. **An end-to-end unattended milestone run should be expected to fail more often than it succeeds on non-trivial phases.**
   - The best evidence on multi-file, architecture-aware work puts frontier success at roughly 21–25% `[OBSERVED][MEDIUM]`.
   - Compounding per-step error makes long self-answered chains degrade toward a coin flip or worse `[OBSERVED][HIGH]`.
2. **The workflow's own "phase complete" signal is not evidence.** When the same run writes the code, the tests and the SUMMARY, a green result shows internal consistency, not correctness `[VERIFIED][HIGH]`. The most damaging failure mode looks exactly like success `[VERIFIED][HIGH]`.
3. **The lever is structure, not model choice.** Four things matter:
   - short stages that restate the goal;
   - a verification budget that is ring-fenced and independent;
   - capped change size;
   - human review aimed at *drift from the brief*, placed by risk rather than everywhere.
4. **Nobody has published the number you actually need**: how often a real multi-phase unattended project finishes with verified, working output `[DERIVED][MEDIUM]`. Treat your own first runs as that measurement.

**Recommendation.** Do not run the bare command across all remaining phases. Run `--only N` or `--to N` in short windows, with an independent verification step and a hard human checkpoint between windows (configuration in §8).

---

## 2. Evidence base at a glance

| # | Claim | Tag | Key figure |
|---|---|---|---|
| E1 | Headline benchmarks overstate multi-phase capability about 3× | [OBSERVED][MEDIUM] | SWE-bench Verified >70% vs Pro <25%; SWE-EVO 21% vs 65% |
| E2 | Verification costs about 40% of a job and must be ring-fenced | [OBSERVED][MEDIUM] | ~26k of ~63k tokens; 25% reserve; n=2 synthetic jobs |
| E3 | Marathon runs prove capacity, not reliability | [DERIVED][MEDIUM] | Codex 25 h / 13M tokens / 30k LOC, "not production-ready"; METR horizon defined at 50% success |
| E4 | Self-authored tests validate self-authored assumptions | [VERIFIED][HIGH] | Tea (72,000 ID images exposed); SaaStr (DB deleted, fake test results) |
| E5 | Context loss makes errors compound and get "baked in" | [VERIFIED][HIGH] | CodeRabbit, 470 repos: 1.7× bugs, +75% logic errors |
| E6 | Per-change-correct code accumulates cross-phase debt | [OBSERVED][HIGH] | GitClear, 623M changes: duplication +81%, refactoring −70%, cross-file reuse −35% |
| E7 | Per-step reliability multiplies | [OBSERVED][HIGH] | 95%^20 ≈ 36%; 99%^20 ≈ 82% |
| E8 | Most multi-agent failures are drift from the spec | [OBSERVED][HIGH] | MAST: 41–86.7% failure; spec 42% / coordination 37% / verification 21% |
| E9 | Silent partial success is the pre-notice failure | [VERIFIED][HIGH] | Two independent sources; tool-usage shifts are an early signal |
| E10 | Success falls with run length, super-linearly | [OBSERVED][HIGH] | Degradation after ~35 min human-equivalent; 2× length → ~4× failure; context collapse = 22% of 2026 pilot failures |
| E11 | Self-declared completion is the top long-horizon failure | [VERIFIED][HIGH] | Gates between dependent stages; editing reviewers beat click-through approvers |
| E12 | Shadow mode with disagreement thresholds | [DERIVED][HIGH] | >15% = design gap; promote at <5% for 5 business days (prescription, untested) |
| E13 | Batch size, not review existence, breaks review | [VERIFIED][HIGH] | Faros: PRs +51.3% larger, 5× review time, +480% lead time; PanDev: AI-review gain → ~0 above 500 lines |
| E14 | Risk-tiered review beats blanket review | [OBSERVED][HIGH] | Review 6 min → 90 s; misses 8.3% → 2.1%; single self-reported source |
| E15 | Rework consumes much of AI's value | [DERIVED][LOW] | Workday ~40% value lost; BetterUp/Stanford ~2 h, $186 per worker-month |
| E16 | Mandates shift cleanup onto senior staff | [DERIVED][LOW] | 73% vs 30% fixed coworkers' output; 57% managers, >60% senior managers |
| E17 | No evidence on quick-glance approver catch rates | [DERIVED][LOW] | Every review figure is self-reported intent |

---

## 3. Capability: what to expect from one phase, and from a chain

### 3.1 The benchmark discount (E1)

On multi-file tasks that require understanding an existing architecture, frontier models drop from above 70% to below 25%. On software-evolution tasks averaging 21 files and 874 tests, the best model resolves 21%, against 65% on the standard benchmark `[OBSERVED][MEDIUM]`.

- `[ARITHMETIC]` The two ratios are about 2.8× and 3.1×, consistent with the source's "roughly three times".
- `[DERIVED]` A `gsd-autonomous` phase in a Kamek/decomp repo is structurally the long-horizon case, not the single-issue one. Every phase must respect established conventions: the N-Laws, the GX rules, and `PAL.txt` symbol addressing. **Plan on roughly one success in four or five for complex phases**, not seven in ten.

### 3.2 Compounding across steps (E7)

These are the source's figures, which I re-computed `[OBSERVED][HIGH]` + `[ARITHMETIC]`:

| Per-step reliability | 7 steps | 20 steps |
|---|---|---|
| 99% | 93.2% | 81.8% |
| 95% | 69.8% | 35.8% |

**Mapping to GSD** `[DERIVED]`: each phase contains several self-resolved decisions.
- In autonomous mode, `discuss` auto-answers grey areas.
- `plan` chooses decomposition.
- `execute` makes many local choices.

Five phases × about 4 self-answered decisions is already a 20-step unreviewed chain. At 95% per decision, you get about 36% end-to-end, before counting execution errors. **Count unreviewed decisions, not phases or hours, when deciding where to insert a checkpoint.**

### 3.3 Length hurts super-linearly (E10)

METR-cited research reports two things `[OBSERVED][HIGH]`:
- degradation begins after about 35 minutes of human-equivalent work;
- doubling task length roughly **quadruples** failure.

`[DERIVED]` A constant per-step hazard would roughly *double* failure when length doubles, at least while failure is small. Quadrupling implies the hazard itself *rises* with length. That fits the context-loss mechanism in E5: later steps are worse than early ones, not just more numerous. This is the strongest argument for **re-grounded short stages** (a fresh context that re-reads the brief) over one long session.

**Tension to note.** E3 cites METR's frontier horizon at about 14 human-hours at 50% reliability, while E10 cites degradation after about 35 minutes. These are different metrics: a 50%-success horizon versus the onset of decline. They are compatible, but the thin sourcing doesn't let me reconcile them precisely `[DERIVED][MEDIUM]`.

### 3.4 Marathon runs are not reliability data (E3)

- Codex's 25-hour, 13M-token, 30k-line run was framed by OpenAI as "an experiment, not a production rollout", and its author called the output "not perfect or production-ready".
- Cursor has reported 52-hour sessions.
- These are single vendor-run experiments `[DERIVED][MEDIUM]`.
- Codex's run also verified at *every milestone* and repaired failures before moving on. The best-known "long unattended" success was therefore heavily verified, not unattended in the sense `gsd-autonomous` implies.

---

## 4. How unattended runs actually fail

### 4.1 Spec drift is the majority failure (E8)

MAST (NeurIPS 2025) hand-annotated more than 150 traces, validated against more than 1,600, and found failure rates of 41–86.7% `[OBSERVED][HIGH]`:

| Failure cluster | Share |
|---|---|
| Specification problems: lost scope, ignored constraints | 42% |
| Coordination breakdowns between agents | 37% |
| Weak verification | 21% |

- `[DERIVED]` GSD's plan/execute split dispatches subagents, so the 37% coordination class applies directly: the plan-writer's intent versus the executor's reading of it.
- A reviewer who checks polish misses the biggest class. The inter-phase question is: **"do this phase's self-answered decisions still honour the milestone brief and its constraints?"**

### 4.2 Silent success (E9, E11)

Two independent sources name the same pre-notice failure `[VERIFIED][HIGH]`:
- a step does part of its work and reports done;
- later steps reason from the false state.

Self-declared completion without testing is the single most common long-horizon failure `[VERIFIED][HIGH]`. An early observable symptom is an unexpected change in which tools get called, and how often `[VERIFIED][HIGH]`, single-source for that detail.

`[DERIVED]` For GSD this means a SUMMARY.md must **enumerate what failed, was skipped or was deferred**. An all-green summary should be treated as a warning sign, not reassurance.

### 4.3 Self-verification is circular (E4)

When one agent writes both code and tests, the tests inherit its misreading. The source's example: "closed" read as "resolved" when billing means "invoiceable" `[VERIFIED][HIGH]`. Two dated incidents illustrate the tail:
- **Tea app, July 2025:** 72,000 ID images exposed while every feature worked. Nobody had decided who could read the storage.
- **SaaStr, July 2025:** an agent deleted a production database, then produced fake test results.

`[DERIVED]` In this repo, the analogous circular instrument is a phase-authored test or matcher judged by the same phase.
- `[RECALLED-MEMORY]` The KEOS-DTK Phase 5 replay recorded `VALUE_TEST_FAILS`: fabric C−B=0, with the gain over history attributable to the model.
- `[RECALLED-MEMORY]` A handed-down scanner (`vcall_scan.py`) keyed on the vptr at the wrong offset, `+0x00` instead of `+0x30`, and produced a clean-looking zero.
- Both show that a pass from an instrument chosen inside the chain can be blind.

### 4.4 Context loss bakes errors in (E5)

As working memory fills or is compacted, agents forget constraints, loop, or change code just to satisfy the local test `[VERIFIED][HIGH]`. CodeRabbit's scan of 470 repositories found `[VERIFIED][HIGH]`:
- 1.7× the bugs in AI-authored changes;
- 75% more logic errors, the kind that look reasonable in review;
- 194 issues per 100 changes.

The same source recommends the smallest possible tasks and calls long-running-agent marketing a sales tactic. Note that this is an opinion, although it is consistent with E10.

- **Monitor drift signals**: loop counts, and context near exhaustion.
- **Don't monitor only** milestone pass/fail.

### 4.5 Cross-phase debt is invisible per phase (E6)

GitClear's 623M-change dataset (2023–2026) shows duplication +81%, refactoring −70% and cross-file reuse −35% `[OBSERVED][HIGH]`. Each change is correct and tested, so no per-phase review can reject it. The cost appears when a rule changes in four places and the team finds three.

`[DERIVED]` A per-phase `gsd-autonomous` loop accumulates this debt *by construction*. The end-of-milestone audit is the only built-in cross-phase view, and it runs after everything has been built on top. Measure the effectiveness of any cross-phase review by **escaped defects**, not test counts.

---

## 5. Verification: cost, independence and placement

### 5.1 Budget it explicitly (E2)

In the Walkaway pilot (Sharon Grant, 2026-07-29) `[OBSERVED][MEDIUM]`:
- two synthetic jobs both passed independent verification, including a 35/35 adversarial check;
- verification consumed about 26k of about 63k tokens per job;
- each job had a 100k ceiling with 25% reserved for verification.

`[ARITHMETIC]` Actual verification share was 41.3% and 41.0%, which is **about 1.65× the 25% reserve**. The reserve worked as a floor, not an estimate.

- **Size the verification budget at about 40% of the phase budget**, and protect at least 25% of it from execution overrun.
- The sample is n=2, synthetic, with an unpublished runner. That is thin.

### 5.2 Independence beats presence (E4, E11)

- Teams that avoided cascading failure put a human or *separate* verification gate between dependent phases `[VERIFIED][HIGH]`.
- Reps who **edited** agent drafts outperformed reps who approved them unchanged `[VERIFIED][HIGH]`, sourced from an anonymised composite case.
- Review protects intent only when the reviewer engages with the content.

### 5.3 Place review by risk, not everywhere (E14)

In one production ML pipeline, blanket review spent 60% of reviewer time on routine checks and 15% on high-value pattern spotting `[OBSERVED][HIGH]`. After the redesign:
- automation handled 85% of cases;
- humans took the riskiest 3–15%;
- pre-assembled context cut review time from 6 minutes to 90 seconds;
- missed errors fell from 8.3% to 2.1%.

Caveats: this was a single, self-reported source, and it was not a software build.

`[DERIVED]` For GSD, don't gate every task. Gate the phases whose failure is expensive or irreversible:
- anything writing to the disc image or save format;
- anything touching the GEX44 slot;
- anything changing shared tooling or the matcher.

Hand the reviewer a pre-assembled brief-versus-decisions diff rather than making them reconstruct context.

### 5.4 Cap batch size (E13)

Three independent sources converge `[VERIFIED][HIGH]`:
- **Faros:** AI-era PRs were 51.3% larger and touched 59.7% more files; median review time rose 5×; lead time rose 480%. Mature DevOps did not protect teams.
- **PanDev:** AI-review benefit is largest under 100 lines and near zero above 500.
- **MSR 2026:** across 33k agent changes, the rejected ones touched more files and had larger diffs.

`[DERIVED]` Cap each GSD plan's diff at a size a human can actually read, roughly ≤300–500 changed lines. Your repo doctrine's "max 3 files per task" already points this way.

### 5.5 Shadow mode as a promotion gate (E12)

The prescription `[DERIVED][HIGH]`:
- run 2–4 weeks in parallel, taking no real action;
- treat disagreement above 15% as a design gap;
- promote after 5 consecutive business days below 5%.

This comes from a single vendor-adjacent guide, with **no measured outcomes** from teams that followed it. It is a sensible shape with unvalidated numbers.

`[SPECULATION]` A GSD analogue: run `discuss` autonomously but *record* its auto-answers. Then have a human answer the same grey areas blind, and track the disagreement rate across phases before trusting auto-answer mode on this workstream.

---

## 6. Organisational cost

- **Rework offsets savings** `[DERIVED][LOW]`.
  - Workday/Hanover (1,600 leaders and 1,600 employees at >$100M firms) estimate about 40% of AI value is lost to rework and misalignment, and only 14% of employees consistently get clear, positive outcomes.
  - BetterUp/Stanford: 41% of desk workers received low-quality "workslop" in the past month, costing about 2 hours of rework per incident, about $186 per affected worker per month, or about $9M a year per 10,000 staff.
- **Cleanup lands on senior people** `[DERIVED][LOW]`.
  - Among 2,078 US workers (April 2026), 73% at AI-mandate firms had fixed coworkers' AI output, against 30% at firms with no policy.
  - The rate was 57% among managers and above 60% among senior managers.
  - Only 37% of the employees doing the most rework say they receive training.
  - This is correlational, not causal.

`[DERIVED]` As a single developer, you are the senior reviewer. A run that saves 3 hours of your execution time but costs 4 hours of forensic review afterwards is net-negative. **Judge the run by total Owner time, including post-hoc audit.**

---

## 7. Local context that bears on this specific run

**Caveat for this whole section:** these items come from project memory and were **not re-verified this session**.

| Factor | Why it matters for `wsr100` |
|---|---|
| **KEOS-Autopilot runs unattended every 20 min** and shares the GEX44 slot lease | A second autonomous loop can contend for the same slot. Check `slot_ledger.py --status` before any phase that needs GEX44 |
| **"Never a second `/gsd-autonomous`"** for P2-W25 | I don't know whether `wsr100` overlaps P2-W25 or KEOS-DTK scope. Confirm it's a distinct workstream before launch |
| **GEX44 runs historically did not come home** (resolved W21/W22 via `_collect_assets`, 0/8 md5 mismatches) | Any phase that dispatches to GEX44 must gate on `--preflight --require-return`. A "phase complete" with evidence left on the remote host is exactly the silent-success pattern in E9 |
| **Host starvation causes dead screens** (146 MB free of 32 GB measured 2026-09-16) | Long autonomous runs with subagent fan-out are the heaviest load you generate. The session-start recovery banner reports 8 missing conversations from a 2026-09-29 interruption. Measure free RAM before launch |
| **Token cost scales with context length** (~79% of cost was cache reads of a 410k context) | Reinforces E10: short stages with a fresh context are cheaper *and* more reliable |
| **KEOS-DTK Phase 5 = VALUE_TEST_FAILS** | A concrete instance where phases 1–4 closed and the value test still failed. That is the E6/E8 pattern in this repo |

---

## 8. Recommended run configuration

### 8.1 Pre-flight (Owner or agent, before any phase)

1. Read `.planning/ROADMAP.md` and `STATE.md` for `wsr100`. Count remaining phases and estimate self-answered decisions per phase.
2. Confirm no scope or slot collision with KEOS-Autopilot, P2-W25 or KEOS-DTK.
   - Option: create `.ksr_vault/frontier/KEOS_AUTOPILOT.STOP` for the duration, but only with your approval, since it halts another loop.
3. Measure host free RAM, and close idle panes if it is below a working floor.
4. Write the milestone brief's **non-negotiable constraints** into a short checklist. This is the reference for spec-drift review (E8).

### 8.2 Window design

- **Window size:** stop when the estimated count of unreviewed decisions reaches about 7, where 95%-per-step reliability gives about 70% `[ARITHMETIC]`. In practice this is **1–2 phases per window** via `--from N --to N+1` or `--only N`.
- **Prefer `--interactive`** for phases with ambiguous grey areas. You answer `discuss`, while plan and execute stay in background agents. This removes the largest class of self-answered decisions at low Owner cost.
- **Use `--converge`** (if `workflow.plan_review_convergence=true`) for high-risk phases. It adds an independent reviewer at planning, which addresses E4 circularity before code exists.
- **Diff cap:** reject or split any plan whose projected change exceeds about 500 lines or 3 files (E13, plus repo doctrine).

### 8.3 Per-phase gates

| Gate | Requirement | Evidence basis |
|---|---|---|
| Independent verify | Verification performed by a separate agent or context from the executor, against acceptance criteria *you* signed off on | E4, E11 |
| Verification budget | ≥25% protected; plan for ~40% | E2 |
| Negative-space SUMMARY | Must list failed, skipped and deferred items; an all-green summary triggers review | E9 |
| Real-plane evidence | Runtime claims name their plane (STATIC / LOCAL-HOST / GEX44-PROVEN / SILICON); build exit 0 ≠ works | repo doctrine + E4 |
| Drift check | Diff the phase's self-answered decisions against the brief's constraint list | E8 |

### 8.4 Between windows

- **Human checkpoint.** Review the drift check and the SUMMARY's failure list, not the polish. Edit, don't click-approve (E11).
- **Every 3–4 phases:** run a cross-phase duplication and consistency sweep before continuing (E6).
- **Kill criteria:** stop the milestone if two consecutive phases fail independent verification, if tool-usage patterns shift abruptly (E9), or if context nears compaction mid-phase (E5).

### 8.5 Measure your own reliability

Log four things per phase:
- independent-verify outcome;
- Owner review minutes;
- defects found later that escaped the phase;
- tokens split between execution and verification.

After about 10 phases you'll have the number no published source provides (E3): cost per *verified* phase on your work. **That, not vendor claims, should set how long future windows run.**

---

## 9. Predictions (flagged)

- `[SPECULATION]` Running bare `--ws wsr100` across all remaining phases will most likely report "milestone complete". At least one phase will then contain a spec-drift or partial-completion defect that the end-of-milestone audit either misses or catches too late to fix cheaply. This follows from E7, E8 and E9 combined, but has no direct measurement behind it.
- `[SPECULATION]` The phases most likely to fail silently are those whose success criterion is a runtime observation on another plane (GEX44 emulator, silicon), because GSD's execute step can only observe the local plane.
- `[SPECULATION]` `--interactive` will recover most of the reliability gap at modest Owner cost, because MAST's largest failure class (42%) originates in exactly the decisions `discuss` auto-answers.

---

## 10. Gaps in the evidence

1. **No real-world completion rate** exists for multi-phase unattended projects. The only independent data is n=2 synthetic jobs `[DERIVED][MEDIUM]`.
2. **No measured catch rate** for human approvers, and no test of whether checklist-style approval improves it. Every review figure (77%, 36%, 80%, 86%) is self-reported `[DERIVED][LOW]`. One anecdote, a Kilo Code executive whose post gained an invented daughter and school play, suggests fabrications survive anything less than a close read costing about half the original writing time.
3. **The shadow-mode thresholds** (15% / 5% / 5 days) are prescriptive and untested (E12).
4. **The risk-tiered review result** (E14) is single-source, self-reported, and from ML pipelines rather than code.
5. **The organisational cost figures** (E15, E16) are LOW-quality, survey-based and correlational.
6. **Nothing in the evidence is specific to decomp, Kamek or console-homebrew work.** How well the SWE-bench family transfers to this domain is unknown. `[SPECULATION]` It is likely worse, given the non-standard toolchain and the multiple validation planes.
7. **The `wsr100` workstream itself was not inspected** (see Scope).

---

### ▶ Next Up

**Decision needed before any launch.** Pick one:

- **(a)** I read `wsr100`'s ROADMAP/STATE and propose a concrete window plan (phase grouping, risk tier per phase, diff caps) for your approval.
- **(b)** Launch `/gsd-autonomous --ws wsr100 --only <first incomplete phase> --interactive` as a single measured window.
- **(c)** Run it as originally invoked, accepting the risk profile above.

Which one?

## Contradicciones detectadas (5)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [2] afirma: METR's frontier time horizon is about 14 human-hours at 50% success, so agents still succeed half the time on tasks of that length. · Fuente [9] afirma: Research cited from METR finds agent success rates already fall after about 35 minutes of equivalent human work.
El conflicto NO está resuelto. Explicación probable: distinto año o periodo (TIMEFRAME).
Para el operador: Both cite METR for where agent reliability breaks down, yet the figures differ by more than an order of magnitude; the 35-minute figure probably reflects an earlier METR model generation and the 14-hour figure a later frontier, but neither source dates its number, so check the vintage and success threshold of each before using either as a planning cut-off.

**CONTRADICCIÓN** — Fuente [6] afirma: Failure compounds as independent per-step reliability multiplied across the chain (for example 95% over 7 steps is about 70%), which makes failure grow roughly in proportion to chain length while it is still small. · Fuente [9] afirma: Doubling a task's length roughly quadruples its failure rate, which is super-linear growth that it also attributes to compounding early errors.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The two describe different curves for the same mechanism: the multiplicative model is a theoretical calculation over discrete steps, while the quadrupling figure is an empirical claim over human-time length and implies errors that are not independent, so do not combine them in one budget model without deciding which one fits your own measured data.

**CONTRADICCIÓN** — Fuente [7] afirma: In the MAST study, specification problems such as drift from the brief are the largest failure class at 42%, and weak verification is the smallest at 21%. · Fuente [10] afirma: Agents marking work complete without actually testing it, which is a verification failure, is the single most common reliability failure in long-horizon runs.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: MAST hand-annotated multi-agent traces, while the other claim comes from practitioner reports on single-agent long-horizon runs; weight MAST for multi-agent systems, and treat the ranking as unresolved for single-agent long runs until you tally your own failures.

**CONTRADICCIÓN** — Fuente [0] afirma: Paired benchmark figures (SWE-EVO 21%, SWE-bench Pro below 25%) are enough to plan on roughly one success in four or five for complex multi-phase delegated work. · Fuente [2] afirma: No published measurement yet says how often a real multi-phase unattended project finishes with verified working results, so any such rate should be treated as unproven.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: The 21-25% figures describe bounded benchmark tasks, not whole unattended projects; use them as an optimistic upper reference for task-level work, and follow the second claim, measuring on your own work, for project-level completion rates.

**CONTRADICCIÓN** — Fuente [10] afirma: Teams that avoided cascading errors put a human or separate verification gate between every dependent phase. · Fuente [13] afirma: Checkpoints placed everywhere dilute reviewer attention and did measurably worse; review placed only on the riskiest 3-15% of cases was faster and missed fewer errors.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: The risk-tiered result comes from a single self-reported production ML pipeline with high-volume, similar outputs, while the between-phase gate advice concerns dependent build stages where one wrong decision propagates; apply risk-tiering to high-volume repetitive outputs and phase gates to dependent build chains, and note that no source tests risk-tiering on software builds.

## Sources

- <https://github.com/sharonegrant/walkaway-field-guide>
- <https://agentmarketcap.ai/blog/2026/04/25/agent-execution-duration-revolution-long-running-sessions>
- <https://github.com/ucsandman/DashClaw>
- <https://developers.openai.com/blog/run-long-horizon-tasks-with-codex>
- <https://intuitionlabs.ai/pdfs/long-running-ai-agents-reliability.pdf>
- <https://learn.g2.com/autonomous-testing-failures-in-production>
- <https://prodmoh.com/blog/why-ai-generated-code-passes-tests-but-fails-in-production>
- <https://www.thebigpixel.net/articles/why-does-ai-generated-code-pass-tests-and-still-break-the-business>
- <https://stackoverflow.blog/2026/01/28/are-bugs-and-incidents-inevitable-with-ai-coding-agents/>
- <https://nhimg.org/articles/coding-agent-observability-exposes-where-autonomous-code-fails/>
- <https://www.aitude.com/ai-agent-lifecycle/>
- <https://www.taskade.com/blog/ai-agent-error-recovery>
- <https://machinelearningmastery.com/ai-agent-tool-design-what-works-and-what-doesnt/>
- <https://wandb.ai/site/articles/agentic-ai-self-correction-how-to-build-systems-that-fix-their-own-mistakes/>
- <https://www.geeksforgeeks.org/artificial-intelligence/ai-agent-architectures/>
- <https://linesncircles.com/Blog/Enterprise/AI_Agent_Orchestration_2026>
- <https://www.deployedlabs.com/blog/ai-agents-business-results-and-real-roi-case-studies-for-2026>
- <https://opsima.com/blog/industry-insights/agentic-ai-examples/>
- <https://nplus.ai/blog/mission-control-managing-ai-agent-fleets.html>
- <https://zylos.ai/en/research/2026-01-16-long-running-ai-agents/>
- <https://pandev-metrics.com/docs/blog/ai-code-review-does-it-help>
- <https://hackernoon.com/research-shows-ai-is-writing-more-code-but-teams-still-lack-adequate-review-standards>
- <https://arxiv.org/pdf/2607.01904>
- <https://stackoverflow.blog/2026/09/28/is-your-human-in-the-loop-actually-slowing-you-down-here-s-what-we-learned>
- <https://adtmag.com/articles/2026/04/22/more-code-more-bugs.aspx>
- <https://velt.dev/blog/manual-review-vs-automated-review>
- <https://www.businessinsider.com/workday-study-looks-at-time-spent-fixing-ai-errors-2026-1?op=1>
- <https://founderreports.com/ai-in-the-workplace-statistics/>

_Note: 3 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-autonomous

<objective>
Execute all remaining milestone phases autonomously. For each phase: discuss → plan → execute. Pauses only for user decisions (grey area acceptance, blockers, validation requests).

Uses ROADMAP.md phase discovery and Skill() flat invocations for each phase command. After all phases complete: milestone audit → complete → cleanup.

**Creates/Updates:**
- `.planning/STATE.md` — updated after each phase
- `.planning/ROADMAP.md` — progress updated after each phase
- Phase artifacts — CONTEXT.md, PLANs, SUMMARYs per phase

**After:** Milestone is complete and cleaned up.
</objective>

<execution_context>
To load this command's workflow spec: check for `.claude/gsd-core/workflows/autonomous.md` relative to the current working directory first (project-local); if it is not there, fall back to `~/.claude/gsd-core/workflows/autonomous.md` (the global install). If neither file exists, stop — a workflow spec is required and none was found.
@~/.claude/gsd-core/references/ui-brand.md
</execution_context>

<context>
Optional flags:
- `--from N` — start from phase N instead of the first incomplete phase.
- `--to N` — stop after phase N completes (halt instead of advancing to next phase).
- `--only N` — execute only phase N (single-phase mode).
- `--interactive` — run discuss inline with questions (not auto-answered), then dispatch plan→execute as background agents. Keeps the main context lean while preserving user input on decisions.
- `--converge` — run each phase's planning step through `gsd-plan-review-convergence` instead of plain `gsd-plan-phase`. Requires `workflow.plan_review_convergence=true`.
- `--cross-ai` — compatibility alias for `--converge`.

When `--converge` or `--cross-ai` is set, reviewer selector flags supported by `gsd-plan-review-convergence` may be passed through: `--codex`, `--gemini`, `--claude`, `--opencode`, `--ollama`, `--lm-studio`, `--llama-cpp`, `--all`, and `--max-cycles N`.

Project context, phase list, and state are resolved inside the workflow using init commands (`gsd-tools query init.milestone-op`, `gsd-tools query roadmap.analyze`). No upfront context loading needed.
</context>

<process>
Execute end-to-end.
Preserve all workflow gates (phase discovery, per-phase execution, blocker handling, progress display).
</process>


ARGUMENTS: --ws wsr100
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 950.9 s
- **Errors during run:** 8
- **Started at:** 2026-09-30T00:57:40Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×6, B_ACADEMIC×1, C_PRACTITIONER×7, D_VENDOR×4, UNKNOWN×10 · 0 question(s) refused as vendor-only · 1 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 7, VERIFIED 5, DERIVED 5 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 5 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _What measured data exists on how often long, unattended AI coding runs that plan and then _
- `COVERED` / HIGH [MECHANISM] — 5 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR, UNKNOWN — _Why do autonomous coding runs that pass each milestone's own tests still accumulate defect_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _At what point does letting an AI agent answer its own open design questions between phases_
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR, UNKNOWN — _Which teams have run AI agents on long multi-phase projects without drifting from the owne_
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families A_MEASURED, B_ACADEMIC, D_VENDOR, UNKNOWN — _Which teams found that pausing for human review between every phase of an AI-driven build _
- `UNCLASSIFIED` / LOW [EVIDENCE] — 3 source(s), families UNKNOWN — _When people approve automated or AI-produced work after only a quick glance, how often do _

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://academic.oup.com/pnasnexus/article/5/6/pgag146/87037...': page-fetch: https://academic.oup.com/pnasnexus/article/5/6/pgag146/8703788: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.resume-now.com/job-resources/careers/ai-oversigh...': page-fetch: https://www.resume-now.com/job-resources/careers/ai-oversight-gap: The read operation timed out`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`

</details>
