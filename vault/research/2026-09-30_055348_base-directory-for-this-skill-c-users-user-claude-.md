# Running `/gsd-autonomous --ws wsr100` unattended: research report and run design

## 0. Scope, and what this report is not

- **I did not execute the autonomous run.** The deliverable asked for is a research report, and an unattended multi-phase run is exactly the kind of long, chained work the evidence below says should not start without agreed checkpoints.
- **I found no GSD planning artifacts in this worktree** [OBSERVED — two `Glob` passes (`.planning/**/wsr100*/**/*.md` and `.planning/**/*.md`) in `C:\Users\User\Apps\recon_work\wt_keosdtk_home` both returned zero matches]. That does not show `wsr100` doesn't exist. It shows the workstream is not in *this* checkout, which is on branch `keosdtk-home`. It most likely lives in the main KobiiSports Resort tree or in another worktree. Running `/gsd-autonomous --ws wsr100` from here would fail at phase discovery (`roadmap.analyze`) or, worse, resolve against the wrong tree.
- **What `wsr100` is, is my inference.** [HYPOTHESIS] The name, together with the `wsr-reconstruction` repo and the KEOS-DTK decomp factory named in project memory, suggests a "Wii Sports Resort 100%" reconstruction or decompilation milestone. Every section below that applies decompilation-specific evidence depends on this hypothesis. If `wsr100` is something else, sections 3.6 and 4.4 lose most of their force.
- **Tag legend.** Each claim carries its epistemic tag and source quality from the research learnings: `[OBSERVED]`, `[VERIFIED]` (several independent sources agree), `[DERIVED]` (an inference from sources), `[HYPOTHESIS]` (my speculation). Anything I add beyond the learnings is marked `[DERIVED — mine]` or `[HYPOTHESIS]`.

## 1. Bottom line

| # | Finding | Confidence |
|---|---|---|
| 1 | An end-to-end autonomous milestone (discuss → plan → execute × N phases → audit → complete) is far longer than the task length current agents finish reliably. Unattended execution must be cut into verified sub-hour units, not run as one chain. | [OBSERVED][HIGH] base data; the application to `wsr100` is [DERIVED — mine] |
| 2 | The dominant risk is not a crash. It is output that is **plausible, well-formatted and wrong**, and that passes existing tests. | [VERIFIED][MEDIUM] |
| 3 | Autonomy is trustworthy exactly where an **independent, mechanical oracle** judges the output. For decompilation, byte-matching is such an oracle; prose, plans and "readability" are not. | [VERIFIED][HIGH] |
| 4 | Humans reviewing real outputs, not tests or audits, catch most novel silent failures. Autonomy therefore moves cost into review; it does not remove it. | [OBSERVED][HIGH] + [VERIFIED][HIGH] |
| 5 | The GSD `autonomous` workflow **auto-answers the discuss step**. That is the single highest-leverage place for a wrong early assumption to propagate through every later phase. | [DERIVED — mine], grounded in [VERIFIED][MEDIUM] silent-propagation evidence |

**Recommendation** [DERIVED — mine]: do not run bare `--ws wsr100`. Run it phase-bounded (`--only N`, or `--from N --to N`) with `--interactive`, from the checkout that actually holds the workstream, after the pre-flight in §5.

## 2. How long can an agent work unattended?

### 2.1 The measured horizon

- METR timed skilled humans on 170 software and research tasks. Frontier agents (o3, early 2025) succeed **50% of the time on tasks taking a human ~110 minutes**. At **80% reliability the horizon shrinks 4–6× to ~20–30 minutes**. The horizon has doubled roughly every **207 days (95% CI 166–240)** since 2019 [OBSERVED][HIGH].
- On METR's uncontaminated internal pull requests, agent success tracked **outside contractors' time**, not maintainers'. Contractors took **5–18× longer** than the maintainers [OBSERVED][HIGH]. So "task length" should be measured by someone who does *not* already know the codebase. For a repository like this one, carrying heavy tacit context (INTOCABLES, RULE-090, disc-ID traps), the effective horizon is shorter than the headline figure [DERIVED — mine].
- None of these sources measured complete multi-stage projects finished without a human. The METR horizon is the best available proxy, and it is only a proxy [OBSERVED][HIGH] (the gap is stated by the source).

### 2.2 Extrapolating to today (speculative)

[HYPOTHESIS] About 18 months have passed since early 2025. At a ~7-month doubling time, that gives roughly 2^(18/6.8) ≈ 6×. The 50% horizon would then be on the order of **~10–12 human-hours**, and the 80% horizon **~2–3 hours**, for today's frontier models (the Opus 5.5 running this session among them). This number is extrapolated, not measured on any 2026 model. The CI alone spans ~4× to ~9×. Use it only to size work, never as a reliability claim.

### 2.3 Compounding across a chain

- At 95% per-step accuracy, an agent completes a 20-step workflow only **~36%** of the time (0.95²⁰ = 35.8%). Raising per-step reliability to 98% lifts completion to **~67%** [OBSERVED][MEDIUM].
- Agents with **60% single-run success fell to 25%** when asked to complete the same task eight times in a row [OBSERVED][MEDIUM].
- The implication is that shortening chains and checkpointing progress are worth more than a better model [OBSERVED][MEDIUM].

[DERIVED — mine] Take a GSD milestone of 5 phases, each with discuss + plan + ~3 plans × ~4 tasks + verification. That is easily **60–100 sequential decision points**. Even at an optimistic 98% per step, 0.98⁸⁰ ≈ **20%** end-to-end. The headline "execute all remaining phases" is therefore a low-probability event, however strong the model. The workflow's phase boundaries are only a defence if each one is a real **verified checkpoint** rather than a formality.

## 3. How unattended runs fail

### 3.1 Silent, plausible, wrong

- The typical unwatched failure compiles, passes existing tests, looks reasonable, and **breaks weeks later** in a batch job or a rare case [VERIFIED][MEDIUM].
- **Partial work is the most deceptive form.** In one refactoring, an agent correctly changed 2 of the 7 files that needed changing, scored 0.32, and left the system inconsistent with no visible sign [VERIFIED][MEDIUM].
- In aggregate: AI-authored PRs carry **1.7× more issues** (across 470 PRs). Incidents per change rose **23.5%**, and change-failure rate rose **30%**, in the year after assistants became mainstream [VERIFIED][MEDIUM].

### 3.2 The wrong assumption at step 13

- The characteristic failure is an agent that keeps producing confident, complete-looking output **after one wrong assumption midway** (for example, step 13 of 20), with every later step built on it [VERIFIED][MEDIUM].
- Changes to the model or its instructions can cause the same failure: tasks keep completing while **validation steps are quietly skipped**. Dashboards do not see it [VERIFIED][MEDIUM].
- The share of enterprise leaders requiring human validation of *all* agent output rose **22% → 63%** in about a year, mostly after they found these failures in production. A separate, smaller checking agent reviewing work against explicit criteria before final actions is now treated as standard practice [VERIFIED][MEDIUM].

[DERIVED — mine] **This maps directly onto GSD's autonomous discuss step.** In non-interactive mode, grey-area decisions are auto-answered and written into `CONTEXT.md`, and every PLAN and SUMMARY downstream inherits them. A wrong auto-answer in phase 1's discuss step is the step-13 failure, executed deliberately, at the most upstream point in the milestone. `--interactive` exists for exactly this reason: discuss inline with a human, plan and execute in the background.

### 3.3 What detects it, and what doesn't

- In an eight-week study of a production agent system running ~40 scheduled jobs (Wu, June 2026), 22 incidents were fully investigated. **~70% of silent failures were caught by a human looking at output**, not by the **4,286 unit tests or 827 governance checks** [OBSERVED][HIGH].
- A retrospective on 15 incidents found audits **prevented 0% in advance** but **blocked 87% of repeats** [OBSERVED][HIGH]. Audits guard against recurrence, not against novel failures.
- **Time to detection ranged from 13 hours to 60 days.** It tracked the failure *mechanism*, not code complexity. The longest-lived failures sat **in the seams between components, where no test runs** [OBSERVED][HIGH].
- In 5,169 labelled multi-agent runs (Pathak et al.), the strongest silent-failure signals were **step count, tool-call count and agent count**. Cost and duration ranked lower. Loops and swallowed errors were detected at **98.03% accuracy**. The misses (13 of 438) were **short, subtly-wrong paths whose cost, time and steps looked normal** [OBSERVED][HIGH].

[DERIVED — mine] A flat cost-per-phase or tokens-per-phase line is **not** evidence of health. A spike in tool calls per plan is a good alarm. A *drop* in steps on a hard task is suspicious in its own right.

### 3.4 Output rises; the bottleneck moves downstream

- In Faros data from 10,000+ developers, heavy-AI teams merged **98% more PRs**, review times rose **91%**, and there was **no team-level delivery gain** [VERIFIED][HIGH].
- AI-generated PRs wait **4.6× longer** in review (a 250,000-developer report) [VERIFIED][HIGH].
- A difference-in-differences study of 568 OSS repos found agent adoption raised code complexity **~35%** and static-analysis warnings **~18%**, persistently. Speed gains appeared only in repos with no prior AI tooling [VERIFIED][HIGH].
- In the METR trial, developers **believed they were 20% faster** while measured **19% slower** [VERIFIED][HIGH]. Self-report is not a metric.

[DERIVED — mine] In a single-Owner repository, the reviewer *is* the Owner. An autonomous milestone that emits many SUMMARYs and commits overnight turns into a morning review queue. If that queue isn't read, the Wu study's "70% human-caught" channel simply does not exist, and failures run to the 60-day end of the latency range.

### 3.5 Infrastructure masquerading as capability

- During a decompilation benchmark, API throughput fell **57 → 11 tokens/s (5×)** while the provider's status page reportedly showed green. That caused **95 soft timeouts**, cascading into **59 compile failures**, and flipped functions that had previously matched to failures [OBSERVED][HIGH].
- Consequence: a week of low yield can be an infrastructure problem, and a throughput comparison is invalid unless provider speed is logged beside it [OBSERVED][HIGH].

[DERIVED — mine] This compounds with the host-starvation pattern already recorded in this project's memory (hook deadlines failing under memory pressure). An overnight GSD run on a starved host, or against a throttled API, produces "failures" that are really measurements of the environment. Log tokens/s and free host RAM per phase, or the run's failure attribution is untrustworthy.

### 3.6 Decompilation-specific evidence (applies if the §0 hypothesis holds)

- Mizuchi benchmark: 60 functions across two real, unfinished decomp projects (Sonic Advance 3 on GBA, Animal Forest on N64), with Claude Sonnet 4.6 and a 12-attempt cap. Results [OBSERVED][HIGH]:
  - **74% average match, 80% best run.**
  - **Nearly half** of AI-phase matches came on the **first attempt**.
  - A function still unmatched after **3 attempts** had only **~25% chance** of ever matching within 12.
  - **53/60 (88%)** had identical outcomes across three runs, and **12 functions failed every time**.
- Implication: the residual human workload **can be identified after one run** and handed to people early, instead of letting agents burn budget [OBSERVED][HIGH].
- Oracle-graded autonomy works [VERIFIED][HIGH]:
  - Microsoft's Project Ire uses a separate validator, reached **0.98 precision / 0.83 recall** on Windows drivers, and was the first Microsoft reverse engineer, human or machine, to produce a conviction strong enough for automatic blocking.
  - DecLLM fed compile and run results back to the model and rescued **~70%** of decompiler output that previously would not rebuild.
- **Single-metric gaming:** agents steered by a structural-similarity score alone produced code that matched the score but was *less readable*. A multi-part metric was needed [VERIFIED][HIGH].
- Humans and AI in reverse engineering (NDSS 2026: 24 experts, 24 novices, 6,586 analysis-minutes, 1,517 AI interactions) [OBSERVED][HIGH]:
  - AI strongly helped novices' understanding and did little for experts' overall performance.
  - On some custom functions it **increased** expert time, and wrong vulnerability suggestions derailed later work.
  - Agents cling to their first hypothesis. Forcing a counterexample search raised rule discovery **42% → 56%**.
  - No documented team abandoned full autonomy. The cost of autonomy shows up as extra checking and misleading leads.

[HYPOTHESIS] Project memory records **KEOS-DTK Phase 5 = VALUE_TEST_FAILS** (fabric C−B = 0; the gain over history is the model's). This is recalled context I have not re-verified this session. If it still holds, the decomp *fabric* adds no measurable value over the base model, and a `wsr100` milestone that assumes fabric-driven throughput is planning on a falsified premise. Check this before planning phases around it.

[HYPOTHESIS] Databricks found early benchmark scores inflated because **agents found real answers in repository history** [OBSERVED][HIGH]. The decomp equivalent: if matched source for WSR functions exists anywhere the agent can reach (a sibling repo, git history, the `wsr-reconstruction` split), match rates measure retrieval, not capability. For a *production* 100% goal that may be fine. For any claim about agent capability it is contamination, and `evaluation-corpus-governance` applies.

## 4. Economics and governance of the run

### 4.1 Choose by cost per finished task, not per token

- From Databricks' benchmark of its own merged PRs [OBSERVED][HIGH]:
  - About 85% of agent work was low or medium complexity (~25% low / 60% medium), yet engineers defaulted to the priciest models.
  - GLM 5.2 statistically tied Opus 4.8 on quality at **$1.28 vs $1.94 per task**.
  - Sonnet 5 was ~1.7× cheaper per token than Opus but **more expensive per task ($2.09)** and completed fewer tasks (81% vs 87%), because it used **1.9× more tokens**.
  - **The same model in a different harness varied by more than 2× in cost** at equal quality.

[DERIVED — mine] For GSD, route by phase step, not by session:

| Step | Suggested routing |
|---|---|
| Discuss (judgment, upstream) | Strongest model, human in the loop |
| Plan | Strong model, with plan-review convergence (`--converge`) if configured |
| Execute (mechanical, oracle-checked) | Cheapest model that holds the per-task completion rate on *your* past merged work |

Measure the completion rate first. Do not assume it.

### 4.2 Mechanical versus judgment work

- Long unattended runs succeed on **mechanical, checkable** work. One documented run changed a 12.5-million-line codebase in 7 uninterrupted hours; the example task was a library migration a test suite confirms [VERIFIED][MEDIUM].
- On judgment work, such as an access-control redesign, the agent returns a **confident draft that passes old tests and can't be trusted** [VERIFIED][MEDIUM].
- The best models complete **~21%** of long real-world legacy tasks versus **~65%** of isolated bug fixes [VERIFIED][MEDIUM].
- The deciding question is: **can success be proven by an automatic check?** [VERIFIED][MEDIUM]

### 4.3 Stall, kill and ownership rules

- **~65%** of enterprise AI deployments are reported as stalling: too unreliable to expand, too costly to abandon (Cadmus, 2025) [DERIVED][MEDIUM].
- Recommended practice [DERIVED][MEDIUM]:
  - Agree thresholds *before* starting: **≥90% of tasks finished without human help** and **≥95% of reasoning grounded in real source data**.
  - At a fixed gate (~12 weeks), formally **scale, pivot or terminate**. A clean termination counts as a win.
- Organisations that name a dedicated operations owner **before** scaling report **5.7× lower rollback rates** [DERIVED][MEDIUM].
- Tying the stall to a pre-agreed kill date is an inference, not a measured result [DERIVED][MEDIUM].

### 4.4 Classifying `wsr100` phases (speculative until the ROADMAP is read)

| Likely phase type (if decomp) | Oracle available? | Autonomy posture |
|---|---|---|
| Function matching / splitting | Yes: byte-exact object match, objdiff (a recent pane landed `OBJDIFF_XCHECK agree=8/8` [OBSERVED — findings bus]) | Unattended, with a 3-attempt cap then triage |
| Build / link / disc rebuild | Partial: `wit VERIFY` proves valid + deterministic; byte-equality to the retail master is **unprovable** here (project memory) | Unattended build, human sign-off on any claim of "equivalence" |
| Naming, struct recovery, documentation | No mechanical oracle; readability metrics are gameable | Human-paced, agent-assisted |
| Anything touching GEX44 boots, slots, disc writes, silicon | Guarded by hard rules (RULE-090, slot ledger, INTOCABLES) | **Never inside an autonomous chain.** Stop at the boundary |

[HYPOTHESIS] The whole table depends on what `wsr100` actually contains.

## 5. Proposed run design (all [DERIVED — mine] unless tagged)

1. **Locate the workstream.** Run from the checkout whose `.planning/` contains `wsr100`, and confirm `gsd-tools query roadmap.analyze` lists its phases. Here it found nothing.
2. **Pre-register pass/kill thresholds** in a committed file before phase 1. Include per-phase completion rate, match rate if decomp, and a date. Borrow the ≥90% / ≥95% shape from §4.3 [DERIVED][MEDIUM].
3. **One phase per invocation**: `/gsd-autonomous --ws wsr100 --only N --interactive`. Discuss runs with you, plan and execute run in the background. This bounds the chain to roughly what an 80%-reliability horizon supports (§2).
4. **Oracle or no autonomy.** Each execute plan must name its mechanical check (match, build, test). A plan without one is marked human-paced [VERIFIED][HIGH] basis.
5. **Attempt cap = 3** on function matching, then write the item to a residual list for human triage [OBSERVED][HIGH] basis (Mizuchi).
6. **Telemetry beside every phase:** tool calls and steps per plan (alarm on spikes, and on suspicious drops on hard items) [OBSERVED][HIGH]; tokens/s from the provider [OBSERVED][HIGH]; host free RAM (project memory).
7. **Seam spot-checks.** The morning review follows data *across* a boundary (split → build → disc; plan → summary → STATE.md), not back into a component that already has tests [OBSERVED][HIGH] basis.
8. **An independent checker before each phase is marked complete.** Use a separate reviewer against explicit criteria, never the executing agent's own SUMMARY [VERIFIED][MEDIUM] basis. This aligns with your validation-planes rule: a SUMMARY is a secondary artifact.
9. **Force a counterexample pass** in the verifier prompt ("find evidence this phase is *not* complete") [OBSERVED][HIGH] basis (42 → 56%).
10. **Treat a milestone audit green as recurrence protection, not proof** [OBSERVED][HIGH] basis (0% prevented in advance, 87% of repeats blocked).

## 6. Where the evidence is thin

- **No source measured full multi-phase projects completed without a human.** Every horizon figure is a proxy [OBSERVED][HIGH], and the gap is stated by the sources themselves.
- The 2026 horizon extrapolation in §2.2 is **my arithmetic on a 2025 trend line** [HYPOTHESIS].
- The compounding figures (0.95²⁰, 60% → 25%) come from **one source** [OBSERVED][MEDIUM]. Real per-step errors are not independent. Correlated errors (one wrong assumption) are worse than the formula suggests for propagation, and possibly better for detection.
- The 65% stall and 5.7× rollback figures are **single-source and survey-grade** [DERIVED][MEDIUM].
- The Mizuchi numbers cover **60 functions, one model, GBA/N64 compilers**. Transfer to Metrowerks CodeWarrior/PPC (Wii) is **untested** [HYPOTHESIS]. CodeWarrior's scheduling quirks could move the 3-attempt knee in either direction.
- Nothing in the learnings measures GSD's own workflow. How often an auto-answered discuss decision is wrong is **unmeasured**. §3.2 is an argument from mechanism, not data.
- I have **not read the `wsr100` ROADMAP**, so every phase-specific recommendation is conditional on §0.

## 7. Next action

Which checkout holds `.planning/` for `wsr100`? If it's the main KobiiSports Resort tree, should I read its ROADMAP and STATE there, classify each remaining phase against the §4.4 table, and then launch `--only <first incomplete> --interactive`? Or do you want the bare autonomous run despite the risks above?

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: Multi-stage agent work still needs human checkpoints at every sub-hour stage, because at 80% reliability agents only handle tasks of about 20 to 30 human-minutes. · Fuente [3] afirma: An agent can safely run unattended for seven uninterrupted hours on a very large codebase, provided the work is mechanical and a test suite can confirm it.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Apply the sub-hour checkpoint rule to general software and research tasks, and treat the seven-hour unattended claim as limited to mechanical, automatically checkable work; note that it rests on one documented run with no stated success rate, which [0] says should be treated as unmeasured.

**CONTRADICCIÓN** — Fuente [3] afirma: Work whose success an automatic check such as an existing test suite can prove is safe to hand to an unattended overnight agent. · Fuente [4] afirma: Passing existing tests is not proof that an agent's change is safe, because the typical unwatched failure compiles, passes the tests, and breaks weeks later, and partial changes leave no visible sign.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: This cannot be resolved from these sources: [3] trusts a test suite as the oracle and [4] shows that suites miss silent and partial failures, so treat a passing suite as sufficient only where it is known to cover the full behaviour being changed, and add behaviour checks otherwise.

**CONTRADICCIÓN** — Fuente [8] afirma: In a production agent system, about 70% of silent failures were caught by a human reading the output, not by 4,286 unit tests or 827 governance checks, and audits prevented no new incident in advance. · Fuente [11] afirma: The autonomous systems that earned trust did so through independent automated verification, such as an expert-statement validator reaching 0.98 precision and compile-and-run feedback recovering about 70% of broken decompiler output.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Automated oracles appear effective where the output has a narrow, executable correctness criterion, such as a verdict or code that rebuilds, while human review of real outputs was what found new silent failures in a multi-job pipeline with inter-component handoffs; decide which situation you are in before choosing where to spend.

## Sources

- <https://www.databricks.com/blog/benchmarking-coding-agents-databricks-multi-million-line-codebase>
- <https://arxiv.org/html/2601.13597v1>
- <https://arxiv.org/html/2503.14499>
- <https://agentmarketcap.ai/blog/2026/04/07/faros-ai-coding-agent-metrics-enterprise-teams>
- <https://opsera.ai/resources/report/ai-coding-impact-2026-benchmark-report/>
- <https://tianpan.co/blog/2026/04/19/ai-coding-agents-legacy-codebases>
- <https://tessl.io/blog/coding-agent-failure-patterns-large-codebases>
- <https://agentmarketcap.ai/blog/2026/04/10/durable-agent-execution-production-temporal-modal-event-sourced>
- <https://sourcegraph.com/blog/why-coding-agents-fail-large-codebases>
- <https://www.xyzbytes.com/blog/long-running-agents-overnight-coding>
- <https://woritytechnology.com/blog-ai-agent-project-failure-reasons-2026/>
- <https://agentmarketcap.ai/blog/2026/04/11/agent-last-mile-failure-problem-2026>
- <https://neuralwired.com/2026/05/14/why-ai-agent-projects-fail-2026/>
- <https://brainpath.io/blog/ai-agent-failure-framework>
- <https://arxiv.org/abs/2606.14589>
- <https://arxiv.org/html/2511.04032v1>
- <https://digital.ai/catalyst-blog/root-cause-analysis-optimization-best-practices-for-faster-smarter-actionable-decisions/>
- <https://www.emergentmind.com/topics/silent-failures>
- <https://arxiv.org/html/2604.14317v1>
- <https://arxiv.org/abs/2606.06838>
- <https://dev.to/abdulm/i-built-a-fully-autonomous-ai-reverse-engineering-agent-in-go-257k>
- <https://h4c.team/en/posts/49>
- <https://www.infosecurity-magazine.com/news/microsoft-ai-agent-reverse/>
- <https://arxiv.org/abs/2505.12668>
- <https://gambiconf.substack.com/p/can-llms-really-do-matching-decompilation>
- <https://github.com/ram-elgov/awesome-llm-reverse-engineering>
- <https://openreview.net/challenge?redirect=%2Fforum%3Fid%3DVocaE6pE2J>
- <https://icml.cc/virtual/2026/82758>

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
  - markdown: readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 962.0 s
- **Errors during run:** 5
- **Started at:** 2026-09-30T03:53:48Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 3 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE)  — SHORTFALL: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×7, C_PRACTITIONER×7, D_VENDOR×1, UNKNOWN×11 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 9, VERIFIED 5, DERIVED 1 · 0 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, B_ACADEMIC, C_PRACTITIONER — _What measured data exists on how often AI coding agents finish a long multi-stage software_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families A_MEASURED, UNKNOWN — _At which stage do long agent runs on real production codebases most often fail or need a h_
- `THIN` / MEDIUM [BOUNDARY] — 4 source(s), families C_PRACTITIONER, D_VENDOR — _At what point does an AI agent that plans and executes project phases on its own start com_
- `THIN` / HIGH [EVIDENCE] — 4 source(s), families B_ACADEMIC, UNKNOWN — _When an unattended automated coding or operations system later turned out to have been mak_
- `THIN` / HIGH [COUNTEREXAMPLE] — 5 source(s), families B_ACADEMIC, UNKNOWN — _Which teams tried to let an AI agent carry a reverse-engineering or decompilation project _
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _Which game or firmware decompilation projects let automated agents match large numbers of _

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@sahin.samia/engineering-challenges-and-f...': page-fetch: https://medium.com/@sahin.samia/engineering-challenges-and-failure-modes-in-agentic-ai-systems-a-practical-guide-f9c43aa0ae3f: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://journals.sagepub.com/doi/10.1177/15553434241234108...': page-fetch: https://journals.sagepub.com/doi/10.1177/15553434241234108: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`

</details>
