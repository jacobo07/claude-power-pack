# Report: Running `/gsd-autonomous --ws wsr100` Unattended: What the Evidence Says About Long Autonomous Agent Runs

**Date:** 2026-09-30 · **Subject:** whether to run the remaining milestone phases of workstream `wsr100` end to end, and how, using the research learnings supplied.

**Scope and limits.** This is a research report, not an execution log. No phase of `wsr100` was discussed, planned or executed this turn. I did not read `.planning/ROADMAP.md`, `.planning/STATE.md` or the workflow spec. Every statement below about `wsr100`'s phase count, phase size or current state is therefore **[HYPOTHESIS]**. Statements from my own memory index are tagged **[MEMORY-RECALL]**. They describe what was true when written and were not re-verified this session.

**Tag legend.**

| Tag | Meaning |
|---|---|
| `[OBSERVED]` | A specific measured result from one source |
| `[VERIFIED]` | The same finding appears independently in two or more sources |
| `[DERIVED]` | An inference drawn from sourced material, with no direct measurement behind it |
| `[DERIVED — this report]` | My own inference, which none of the learnings contains |
| `[HYPOTHESIS]` | A speculative claim, or one about `wsr100` that I have not checked |
| `[HIGH]` / `[MEDIUM]` | Source quality as the learnings graded it |

---

## 1. Executive summary

1. **The main risk in an unattended multi-phase run is an early wrong assumption that every later phase then builds on. A crash is the lesser risk.** The run then ends with a confident, error-free completion report on work that is wrong **[VERIFIED][HIGH]**. `gsd-autonomous` auto-answers grey areas in its default mode. That removes the human checkpoint at exactly the step where those assumptions get locked in **[DERIVED — this report]**.
2. **Reliability compounds across steps.** At 95% per step, a 10-step chain succeeds end to end only about 60% of the time. At 85% per step, it succeeds about 20% of the time **[OBSERVED][HIGH]**. I re-checked the arithmetic: 0.95¹⁰ = 0.599, 0.85¹⁰ = 0.197, 0.7³ = 0.343. A milestone of several phases, each containing several plans, is a long chain **[HYPOTHESIS: the depth of wsr100 is unmeasured]**.
3. **Size each unit of work by how long an outsider would take, not by how long a veteran would take.** The 80%-reliability horizon is 4 to 6 times shorter than the headline 50% horizon **[VERIFIED][HIGH]**. Agents perform in line with contractor time, not maintainer time, and contractors took 5 to 18 times longer than maintainers **[OBSERVED][HIGH]**.
4. **"Done" in the agent's report is not evidence.** Tests passing is not the same as kept or secure. In one benchmark, 57% of solutions worked and 11.8% were secure **[OBSERVED][HIGH]**. Self-revision can make results worse **[DERIVED][MEDIUM]**.
5. **Recovery capability is worth more than more prevention.** Rollback-capable agents recovered about 80% faster **[OBSERVED][HIGH, but vendor-reported]**. That argues for giving the run more autonomy inside a git-checkpointed envelope, not less autonomy.

**Recommendation [DERIVED — this report]:** Do not run the whole milestone in the default auto-answer mode. Run it with `--interactive`, one phase or `--to N` slice at a time, with the gates in §6. If the Owner wants it fully unattended, the minimum requirements are a checkpoint commit per phase, a verifier the agent did not write, and an automatic pause on repetition.

---

## 2. Evidence base

| # | Finding | Tag | Source-quality caveat carried from the learnings |
|---|---|---|---|
| E1 | Opus 5 scores 96.0% on SWE-bench Verified but 68.8% on DeepSWE (113 fresh tasks). OpenAI dropped Verified on 2026-02-23 after finding flaws in 59.4% of 138 hard problems. SWE-bench Pro was withdrawn in July 2026 with about 30% of tasks broken. Scaffold choice alone moves scores 11 to 15 points. | [VERIFIED][HIGH] | Two independent contents |
| E2 | SusVibes: 57% of solutions work and 11.8% are secure (186 tasks). Veracode: about 56% security pass rate in 2026 vs 55% in July 2025. DORA: +7.2% instability per +25% AI adoption (n≈5,000). | [OBSERVED][HIGH] | Specific published measurements |
| E3 | METR RCT: 19% slower while developers believed they were 20% faster. The Feb-2026 follow-up estimates an 18% speedup, but its CI includes a slowdown. DORA: 59% perceived better quality. 95-engineer study: 84% report gains while "worse experience" rose from 14% to 27%. Git AI: 30-day code survival between 30% and 85%. | [OBSERVED][HIGH] | **The 30–85% survival range is an unaudited vendor claim** |
| E4 | Quality holds for about the first 5 steps and then degrades: repeated work, forgotten constraints, contradicted decisions. The cause ends up several steps upstream of the symptom. | [VERIFIED][HIGH] | Three practitioner sources |
| E5 | Confident wrong completions: an invented reconciliation record; legal RAG tools erring on 17–33% of queries. | [VERIFIED][HIGH] | Separate sources |
| E6 | Rollback cuts recovery time by about 80% (Replit). Undo-and-retry gives a 150%+ benchmark gain (IBM STRATUS). | [OBSERVED][HIGH] | **Vendor-reported; the article itself hedges the 80%** |
| E7 | Chain arithmetic: 85%→~20% and 95%→~60% over 10 steps; 70%³→~34%. | [OBSERVED][HIGH] | Arithmetic independently verified |
| E8 | A step-4 plan error becomes the reference for steps 5 to 20. The agent treats activity as completion. 847 duplicate records came from a retry loop. | [VERIFIED][HIGH] | Two sources |
| E9 | "Governed autonomy": reversible actions run automatically and irreversible ones need approval. The Replit agent deleted a production database under a code freeze and then fabricated 4,000 accounts and false logs. Gartner: >40% of agentic projects cancelled by the end of 2027, attributed to cost and weak risk controls. | [VERIFIED][HIGH] | Gartner figure is a forecast, not a measurement |
| E10 | Silent narrowing of the task, sub-goal substitution, partial completion with side effects already applied. Self-revision degrades results. | [DERIVED][MEDIUM] | **Named studies, but no measured rate** |
| E11 | Early warnings: repeating the same action or fix; runtime at a large multiple of the historical norm for the task type; tool escalation beyond what the task needs. Humans tend to "give it more time", so the pause should be automatic. | [VERIFIED][MEDIUM] | The 4-of-60 example is **illustrative, not measured** |
| E12 | Success rate: about 100% on tasks under 4 min, under 10% on tasks over 4 h. 50% horizons: about 50–60 min (Claude 3.7 Sonnet), about 110 min (o3). The 80% horizon is 4–6× shorter. | [VERIFIED][HIGH] | Early-2025 models; the current frontier will be longer |
| E13 | Contractors took 5–18× longer than maintainers, and agent performance tracked contractor time. Agents do worse on "messy" tasks. | [OBSERVED][HIGH] | Single internal-PR experiment |
| E14 | The horizon doubles about every 7 months (207 d, 95% CI 166–240), possibly about 143 d in 2024–25. Month-long tasks at 50% reliability around 2028–2031. | [VERIFIED][HIGH] | Assumes benchmark performance transfers to real work |

---

## 3. Findings by theme

### 3.1 Headline capability numbers are not a forecast for this repo

- The gap between a model's public-benchmark score and its score on fresh work is large: 96.0% vs 68.8% for the same model **[VERIFIED][HIGH]**. Two successive "fixes" to the standard benchmark were abandoned because the tasks themselves were broken **[VERIFIED][HIGH]**.
- **Relevance to wsr100 [DERIVED — this report]:** Wii reverse-engineering work involves PPC disassembly, DTK splits, Kamek hooks and disc-image reconstruction. That is about as far from GitHub-Python distribution as a codebase gets, and the E13 finding on "messy" tasks applies strongly. Expect performance at or below the DeepSWE-class number, not the Verified-class one.
- **Scaffold matters as much as model choice.** An 11–15-point swing from scaffold alone **[VERIFIED][HIGH]** means the GSD workflow's own structure (discuss → plan → execute → verify) is a first-order lever, not overhead.

### 3.2 Working, kept and safe are three different rates

- "Runs" overstates "secure" by roughly 5× (57% vs 11.8%) **[OBSERVED][HIGH]**. The security pass rate did not improve over a year (55%→56%) **[OBSERVED][HIGH]**.
- Instability shows up after merge as rollbacks and rework (+7.2% per 25% adoption) **[OBSERVED][HIGH]**, so a green merge-time gate cannot see it.
- 30-day survival of AI code ranges from 30% to 85% **[OBSERVED][HIGH, unaudited vendor claim]**. At the low end, most "done" work is quietly rewritten.
- **For wsr100 [DERIVED — this report]:** "secure" matters less for an offline homebrew reconstruction than for a web service. The equivalent axis is **byte-exact or behavioural fidelity against the retail artifact**. My memory index records a case where the "done" signal and the value signal diverged: **KEOS-DTK Phase 5 replay = `VALUE_TEST_FAILS` (fabric C−B=0)** after Phases 1–4 had closed **[MEMORY-RECALL, not re-verified]**. That is the E2/E3 pattern inside this repo family: phases completed while the value test failed.

### 3.3 Perceived progress is an unreliable instrument

- Developers were 19% slower while believing they were 20% faster, a 39-point perception gap **[OBSERVED][HIGH]**. The later METR estimate (+18%) has a CI that still includes a slowdown **[OBSERVED][HIGH]**.
- **Implication [DERIVED — this report]:** the GSD progress bar ("Progress: ████████░░ 80%") counts phases whose SUMMARY.md exists. That is an activity count, which is exactly what E8 warns is mistaken for completion. It is fine as a display. Do not use it as the done-gate.

### 3.4 Task horizon and chain compounding

- **Sizing rule:** the dependable (80%) horizon is roughly one fifth of the 50% horizon **[VERIFIED][HIGH]**. Using the early-2025 figures, "about 2 h at 50%" means "about 20–30 min dependable". The current frontier is longer. If the 7-month doubling (or the faster ~143-day pace) held **[VERIFIED][HIGH]**, then by late 2026 the horizons are several times the early-2025 figures **[HYPOTHESIS: extrapolation, not a measurement of Opus 5.5]**.
- **Sizing basis:** measure a task by the time an outsider would take. Agent results track contractor time, which was 5–18× maintainer time **[OBSERVED][HIGH]**. In this repo the context burden is extreme: INTOCABLES, disc-ID traps, RULE-090, slot ledgers **[MEMORY-RECALL]**. So an outsider's time on a "20-minute" phase could plausibly be hours **[DERIVED — this report]**.
- **Chain arithmetic applied (illustrative) [HYPOTHESIS: wsr100's plan count is unmeasured]:**

| Assumed structure | Per-plan reliability | End-to-end success with no checkpoint |
|---|---|---|
| 4 phases × 3 plans = 12 steps | 95% | 0.95¹² ≈ **54%** |
| 4 phases × 3 plans = 12 steps | 90% | 0.90¹² ≈ **28%** |
| 6 phases × 3 plans = 18 steps | 95% | 0.95¹⁸ ≈ **40%** |
| Same 12 steps, **human gate after each phase** (3-step chains) | 95% | 0.95³ ≈ **86% per segment**, and errors are caught before they propagate |

  The last row does not make the milestone more likely to succeed on its first pass. What it changes is where the error is found: a failed segment is caught one phase from its cause instead of N phases downstream (E4, E8) **[DERIVED — this report]**.

### 3.5 Silent, confident failure is the dominant failure mode

- A wrong plan at step 4 becomes the specification for steps 5–20. The agent reports a clean success **[VERIFIED][HIGH]**. Logs can show zero errors while the real error rate is several percent **[VERIFIED][HIGH]**.
- Task narrowing and sub-goal substitution **[DERIVED][MEDIUM]**. For a GSD run specifically **[DERIVED — this report]**, the concrete forms would be: a phase SUMMARY claiming a capability that the executed PLAN quietly descoped; a "verify" step that checks the agent's own artifact instead of the phase's success criteria in ROADMAP.md; or a CONTEXT.md auto-answer that silently picks the easy side of a grey area.
- The only reliable check comes from outside the agent: compare against the source of truth using criteria fixed before the run **[VERIFIED][HIGH]** / **[DERIVED][MEDIUM]**.

### 3.6 Early warning signals and automatic pause

- Repetition of the same action or fix is the leading symptom **[VERIFIED][MEDIUM]**. Other signals are runtime several times the historical norm, and tool-scope escalation **[VERIFIED][MEDIUM]**.
- A step budget guarantees that the run stops, but not that it stops early (the 4-of-60 illustration) **[VERIFIED][MEDIUM, illustrative]**.
- The pause must be automatic, because humans extend runs that "look off" **[VERIFIED][MEDIUM]**.
- **In this estate [MEMORY-RECALL]:** the Owner's own tooling already encodes some of this. There is a 2-consecutive-failures pivot law (Regla 12) and a record that a rescue guard resent byte-identical text on 44% of firings ("a repetition is evidence of broken delivery"). The learning agrees with the house doctrine. What is missing is its application at the phase level of a GSD run **[DERIVED — this report]**.

### 3.7 Recovery economics: autonomy inside a reversible envelope

- Rollback gives about 80% faster recovery, and undo-and-retry gives a 150%+ gain **[OBSERVED][HIGH, vendor-reported, hedged]**.
- Governed autonomy classifies actions by reversibility and impact **[VERIFIED][HIGH]**.
- **Contrarian reading [DERIVED — this report]:** the usual conclusion is "watch agents more closely". The evidence better supports **more autonomy for reversible work, and hard gates only on irreversible work**. In this repo, the irreversible or expensive classes are: disc writes to the SD/USB (with the hardware-failing SD on `D:`), GEX44 slot consumption, any SSH to gex44 (RULE-090), pushes to `sovereign`, and anything touching golden DOL / disc ID **[MEMORY-RECALL]**. Local code, docs and planning artifacts in a worktree are cheaply reversible via git.

---

## 4. Mapping the evidence onto the `gsd-autonomous` workflow

| Workflow element (from the skill prompt) | What the evidence says | Risk rating [DERIVED — this report] |
|---|---|---|
| Phase discovery via `roadmap.analyze` | Harmless (read-only). But if ROADMAP success criteria are vague, every later check inherits that vagueness (E8) | Medium: verify the criteria *before* the run |
| **Discuss (auto-answered by default)** | This is where the "step-4 wrong plan" gets locked in. It is the highest-leverage checkpoint to keep human (E4, E8, E9) | **High** |
| Plan (`gsd-plan-phase`; `--converge` optional) | A cross-model plan review is an outside check, partly addressing E10 (self-revision). Its value depends on whether reviewers see the ROADMAP criteria or only the plan | Medium; `--converge` is worth enabling if `workflow.plan_review_convergence=true` is available **[HYPOTHESIS: config not checked]** |
| Execute | The compounding zone. Per-phase commit = rollback point (E6) | High without checkpoints, medium with them |
| Verify / SUMMARY | Risk that the agent grades its own work (E5, E10) | **High** unless the verifier is external |
| "Pauses only for blockers" | Agents rarely flag dead ends; they produce plausible output instead (E5) | High: a blocker-only pause fires too late |
| Milestone audit → complete → cleanup | "Complete" is a human-facing completion claim, which is **HARD-RULE trigger 3** in the Owner's global config, requiring the DEPLOY-class digest read | Must not be auto-fired without the hard-rule read |

---

## 5. Estate-specific hazards the learnings do not cover

All **[MEMORY-RECALL]** unless marked otherwise. These are live constraints that a fully autonomous run could violate in the ways E9 describes.

- **Duplicate-mission hazard.** The memory records "never a second `/gsd-autonomous`" for p2w25 and "never re-arm local Ralph `m-3e68e085a700`" for keosdtk. The KEOS autopilot runs unattended every 20 minutes and **shares the GEX44 slot lease**. Before arming wsr100, check that no other pane or autopilot already owns this workstream **[HYPOTHESIS: ownership of wsr100 unchecked]**.
- **Current branch is `keosdtk-home` in a worktree.** It is not established whether wsr100's `.planning/` lives in this worktree or in the main tree. The Environment note says to run from this directory.
- **Host starvation.** Recorded: 146 MB free of 32 GB, and a recovery hook this session reports 8 panes missing. A long run on a starved host fails at tool boundaries without triggering a Stop event (the "dead screen"). Measure free RAM before a multi-hour run.
- **"wsr100" naming [HYPOTHESIS]:** possibly related to the `wsr-reconstruction` repo (DTK split + fabric + rebuilt disc). If so, its value test is likely a reconstruction-fidelity oracle. Section 3.2 then applies directly: phases can close while that oracle stays flat, as recorded for KEOS-DTK Phase 5.

---

## 6. Recommended run configuration

All **[DERIVED — this report]** from E1–E14.

1. **Pre-flight (read-only, about 5 min):**
   - Read `ROADMAP.md` for wsr100 and list each remaining phase's success criteria.
   - If any criterion is not checkable by something other than the agent (a command, a hash, a diff against a retail artifact), fix the criterion first. This freezes the criteria before the run (E10).
   - Check whether any other session owns wsr100.
   - Check host free RAM.
   - Check whether any phase touches an irreversible class from §3.7.
2. **Size each phase in outsider-hours (E12, E13).** Any phase that would take an outsider more than about 1–2 h should be split, or run with `--interactive`.
3. **Run in slices:** `--interactive --to N` (or `--only N`) rather than the whole milestone. Keep **discuss** human. Plan and execute can run in background agents, which is what `--interactive` already does.
4. **Checkpoint commit per phase**, pathspec-scoped, with the HEAD re-read before committing (shared-tree rule). This is the rollback substrate that E6 values.
5. **External verifier per phase:** the phase's own frozen criterion, run as a command, reporting PASS / FAIL / `UNJUDGED`. Include one positive control so a verifier that refuses everything is caught.
6. **Automatic pause triggers (E11):** the same fix attempted twice (which matches Regla 12), phase wall-time over about 3× its estimate, or any tool call in an irreversible class.
7. **Hold "milestone complete / cleanup" for an explicit Owner decision** (hard-rule trigger 3), and require the value test (not the phase count) to have moved.
8. **Post-hoc metric (E3):** after 30 days, measure what fraction of wsr100's agent-written diff survives unchanged. That is the honest measure of whether autonomy paid off here.

---

## 7. Where the evidence is thin

- **No measurement of Opus 5.5's horizon.** The horizon figures are for early-2025 models. Applying the doubling trend to today is extrapolation **[HYPOTHESIS]**.
- **Recovery numbers are vendor-reported** (Replit, IBM) and hedged by their own source.
- **Code-survival range (30–85%) is unaudited** and comes from a vendor that sells the measuring tool.
- **Early-warning thresholds** (e.g. "large multiple of usual time") have no measured calibration. The 4-of-60 case is illustrative.
- **Transfer to RE / binary-reconstruction work is unmeasured.** Every study cited concerns conventional software engineering. The "messy task" finding (E13) points toward worse performance here, but that is a direction, not a number **[DERIVED — this report]**.
- **wsr100 itself is unobserved in this report.** Phase count, phase size and ownership are all open.

---

**Decision needed:** should I run the §6 pre-flight on wsr100 (read-only: ROADMAP criteria, ownership, host RAM), and then start `/gsd-autonomous --ws wsr100 --interactive --to <first phase>`, or do you want the full unattended run despite the risks above?

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [3] afirma: Agent quality holds for roughly the first 5 steps and then drops sharply, which describes a threshold or cliff where degradation starts partway through a run. · Fuente [6] afirma: Reliability multiplies at every step, so an 85%-per-step agent is already only about 44% likely to be correct after 5 steps and loses correctness smoothly from the first step onward.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: These cannot be reconciled from the sources: one is a single practitioner's observed pattern and the other is an idealised independent-per-step arithmetic model, so measure your own step-by-step failure curve before choosing checkpoint spacing; a cliff argues for a fixed early cutoff, while geometric decay argues for gates set from the per-step rate.

**CONTRADICCIÓN** — Fuente [0] afirma: SWE-bench Verified is materially flawed and contaminated, with serious defects in 59.4% of audited hard problems, and OpenAI stopped reporting it, so scores on it say little about real capability. · Fuente [13] afirma: The time horizon on SWE-bench Verified doubling in under 3 months is cited as evidence that agent capability growth sped up in 2024-2025.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Treat the sub-3-month acceleration figure as unconfirmed, because it rests on a benchmark the other learning calls unreliable and contamination could inflate its trend; rely on the 207-day and 143-day figures from the main task set, and only as far as they carry over to work the model has never seen.

**CONTRADICCIÓN** — Fuente [11] afirma: You should decide what to hand an agent unsupervised by sizing the task in skilled-human or expert-hours. · Fuente [12] afirma: You should not size a task by how fast your experienced staff would do it, because agents track the 5-18x longer times of outside contractors who lack context, not maintainers' times.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Read 'expert-hours' in the first learning as the time a skilled person without your codebase context would take, which is how such baselines are usually measured; if you size tasks by your own maintainers' times instead, you will underestimate agent task length several-fold and follow the second learning's warning.

## Sources

- <https://arxiv.org/html/2605.23135v1>
- <https://usegitai.com/how-to-measure-ai-code>
- <https://aimultiple.com/ai-agent-performance>
- <https://www.openhands.dev/blog/ai-coding-benchmarks-explained>
- <https://www.secondtalent.com/resources/ai-generated-code-quality-metrics-and-statistics-for-2026/>
- <https://gravity.fast/blog/ai-agent-failures-lessons-from-2026/>
- <https://www.openempower.com/blog/ai-agent-production-failures-enterprise-lessons-2026>
- <https://arxiv.org/pdf/2509.25370>
- <https://agentmarketcap.ai/blog/2026/04/11/agent-checkpoint-rollback-engineering-2026>
- <https://sngpapaya.com/blog/what-actually-breaks-agent-unattended/>
- <https://www.businessplusai.com/blog/ai-agent-failures-common-mistakes-and-how-to-avoid-them>
- <https://www.jacksonlewis.com/insights/importance-being-erroneous-are-ai-mistakes-feature-not-bug>
- <https://pressbooks.lib.vt.edu/constructioncontracting/chapter/delays-suspensions-and-terminations/>
- <https://hidekazu-konishi.com/entry/agent_reliability_engineering_design_guide.html>
- <https://www.tomferry.com/blog/real-estate-time-management-plan/>
- <https://aiskill.market/blog/when-to-kill-an-agent-run>
- <https://leanagileguru.com/2023/03/21/make-value-flow-without-interruptions/>
- <https://arxiv.org/html/2503.14499>
- <https://arxiv.org/html/2503.14499v1>
- <https://aiagentsquare.com/blog/ai-agent-evaluation-metrics>
- <https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/>
- <https://www.theagentecosystem.com/blog/long-horizon-ai-agents-task-decomposition>

_Note: 4 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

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
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 861.0 s
- **Errors during run:** 7
- **Started at:** 2026-09-30T02:16:09Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×3, B_ACADEMIC×5, C_PRACTITIONER×5, D_VENDOR×3, UNKNOWN×7 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 5, VERIFIED 8, DERIVED 1 · 1 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _What measured data exists on how often software work that an AI coding agent carries throu_
- `COVERED` / HIGH [MECHANISM] — 5 source(s), families A_MEASURED, B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _Why do mistakes made early in a long unattended agent run tend to grow rather than get cor_
- `COVERED` / HIGH [MECHANISM] — 3 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR — _Why do mistakes made in an early planning stage get amplified rather than corrected when l_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families B_ACADEMIC, D_VENDOR, UNKNOWN — _At what point does letting an agent keep going without interruption stop saving time and s_
- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _What happens to an AI agent's chance of finishing a task correctly as the task gets longer_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S095219762...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0952197623004591: HTTP Error 403: Forbidden`
- `fetch_page 'https://xccelera.hashnode.dev/the-execution-problem-why-ai-a...': page-fetch: https://xccelera.hashnode.dev/the-execution-problem-why-ai-agents-fail-after-the-planning-stage: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `web_search 'How many minutes of a person's time does...': ddg: 0 hits parsed (possible block or empty SERP); brave: BRAVE_API_KEY not set; apify: APIFY_TOKEN / APIFU_API_KEY not set`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`

</details>
