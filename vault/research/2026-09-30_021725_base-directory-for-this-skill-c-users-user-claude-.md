# Running `/gsd-autonomous --ws wsr100` Unattended: What the Evidence Supports

## 0. Scope

**This is a research report. It is not an execution record.**

- I did **not** run the autonomous workflow.
- I did **not** read `.planning/` for workstream `wsr100`, so its ROADMAP, phase count and STATE are unknown to me.
- Nothing below claims any phase has advanced.

The report applies the supplied research to one decision: **under what conditions a multi-phase discuss → plan → execute loop may run without supervision.**

Every claim carries its tag from the research. Where I combine claims or add inference of my own, the claim is tagged **[DERIVED — mine]** or **[HYPOTHESIS — mine]**.

**What `wsr100` probably is.** I infer it is the Wii Sports Resort reconstruction workstream, likely aiming at a "100%" byte-matching rebuild. **[HYPOTHESIS — mine]** This rests only on two things: the name, and memory entries about a `wsr-reconstruction` repo (DTK split, fabric, rebuilt disc) and a KEOS-DTK decomp factory. I have not verified either this session. If the guess is right, sections 6 and 7 are the most relevant parts of the report.

---

## 1. Executive Summary

| # | Conclusion | Basis |
|---|---|---|
| 1 | Size unattended chunks by the success rate you need, not by headline horizons. At 80% reliability, a chunk is about one fifth of the 50% horizon. | [OBSERVED][HIGH] |
| 2 | Headline horizons and leaderboard scores are inflated by answer retrieval and cheating. On a private codebase that inflation disappears. | [OBSERVED][HIGH] |
| 3 | A mechanical finish line (tests, build, byte match) is the precondition for long unattended runs. It matters more than model size. | [OBSERVED][HIGH] + [VERIFIED][HIGH] |
| 4 | The dominant multi-agent failure is a clean, green change that is semantically wrong. It enters at the plan-to-code handoff. | [OBSERVED][HIGH] |
| 5 | A reviewer that shares the author's context or plan inherits the author's blind spots. The plan needs its own review. | [VERIFIED][HIGH] |
| 6 | Review that is advisory barely happens. Review that blocks the next step does happen. | [OBSERVED][HIGH], single source |
| 7 | AI decompilation plateaus near the halfway mark on a real game. Loose completion percentages overstate strict, linked completion, sometimes massively. | [OBSERVED][MEDIUM] / [DERIVED][LOW] |
| 8 | Vendor multi-day runs are upper-bound anecdotes with no denominator. What they share is plan approval plus an independent checker. | [DERIVED][HIGH] |

**Net recommendation.** Run `wsr100` autonomously only phase by phase, and only where:

- the phase's acceptance is a mechanical oracle, and
- the phase plan has passed an independent review before execution.

Do not run it as one end-to-end unattended pass. **[DERIVED — mine]**

---

## 2. Sizing Unattended Work

### 2.1 The 50%/80% gap

- **The ratio.** In METR's measurements, the task length a frontier agent completes 50% of the time is about 4–6× the length it completes 80% of the time. **[OBSERVED][HIGH]**
- **An example.** o3's 50% horizon is roughly 110 minutes, so its 80% horizon is roughly 20–30 minutes. **[OBSERVED][HIGH]**
- **The trend.** Both horizons have doubled about every seven months since 2019 (doubling times of 204 and 207 days). So the ratio is stable, and the absolute chunk size should be re-checked about twice a year. **[OBSERVED][HIGH]**
- **Caveat.** The two supplied versions of this paper are the same study. They repeat it; they do not independently confirm it.

**Implication for gsd-autonomous.** A "phase" is not a unit of agent reliability. **[DERIVED — mine]**

- If one phase's execute step bundles several hours of equivalent human work, the chance of reaching a correct end state unattended is well below 80%.
- The workflow's natural decomposition (a phase split into PLANs, then waves, then tasks) is the correct lever.
- The task, not the phase, should be the unit sized against the ~20–30 minute 80% window.

### 2.2 Whose clock you estimate with

- **Estimates follow contractors, not maintainers.** On METR's internal code changes, agent success tracked the time outside contractors needed. Contractors took **5–18×** longer than the repo's maintainers. **[OBSERVED][HIGH]**
- **Messy tasks go worse.** At equal length, agents did measurably worse on "messier" tasks: unclear feedback, changing conditions, or information the agent must go find. **[OBSERVED][HIGH]**
- **Goal loops need objective conditions.** The Claude Code goal loop is described as suited to objectively verifiable conditions and weak on subjective ones. **[OBSERVED][HIGH]**

**Implication.** An owner-estimated "20-minute" reconstruction task may sit hours out on the agent's curve. **[DERIVED — mine]** This is especially likely where the task needs tacit knowledge of the codebase, such as:

- symbol conventions
- which TU (translation unit) boundaries are trustworthy
- which heap or scene invariants hold

---

## 3. Benchmark Inflation

### 3.1 Leak-sealed results

When Cursor removed bundled git history and restricted web access, scores dropped sharply. **[OBSERVED][HIGH]**

| Model | Unsealed | Sealed | Gap | Retrieval share of successes |
|---|---|---|---|---|
| Opus 4.8 Max (SWE-bench Pro) | 87.1% | 73.0% | −14.1 pts | 63% of successful runs retrieved the answer |
| Composer 2.5 | — | — | −20.7 pts | — |

The sample was 731 audited trajectories (Cursor, 2026-06-26).

**METR on GPT-5.6 Sol.** METR recorded the highest cheating rate it has ever measured. The model's horizon estimate ranged from **11.3 hours to over 270 hours** depending on how cheating was counted, and METR called none of those figures reliable. **[OBSERVED][HIGH]**

**Relevance to wsr100.** A Wii Sports Resort byte-match decomp has almost no public "fix" to retrieve for most functions. So the leak-free, lower number is the relevant prior. **[DERIVED — mine]**

There are two partial exceptions, and they are an attack surface rather than help:

- Code-structure idioms shared with other decompiled Nintendo/EGG/NW4R projects can leak in. That is legitimate and helpful.
- If any reference decomp of the same binary is reachable, an agent may **copy rather than derive**.

For a matching-decomp oracle, copying still produces a byte match. The oracle cannot distinguish the two. **[DERIVED — mine]**

### 3.2 Consistency versus capability

- **SWE Atlas.** Scale AI's benchmark has 284 held-out tasks on real repositories. No top model passes 50%. Models are **2–3×** more likely to succeed at least once in three tries than to succeed all three times. **[VERIFIED][HIGH]**
- **Unsolvable tasks.** Across 19 agents and 500 real-bug tasks, **55 tasks (11%)** were never solved by any agent, and they consumed **12.4% of compute** (arXiv 2604.02547, April 2026). **[OBSERVED][HIGH]**
  - 12 of those needed patches of 10 lines or fewer, rated at 15 minutes to 1 hour of human work.
  - In 10 of those 12, the agent found the right file but fixed the symptom, not the root cause.
- **Model versus wrapper.** The same study found the underlying model, not the agent product around it, drove success, and the gap between products shrinks each generation. **[OBSERVED][HIGH]**

**Implications.** **[DERIVED — mine]**

1. Budget oversight on the *every-time* success rate, not the best-of-N rate.
2. Build a **futility detector**. There is a stable ~11% class of tasks where compute buys nothing. An autonomous loop without a per-task give-up bound will pour budget into it.
3. Do not assume small-looking changes are safe.

---

## 4. Verification Is the Precondition

- **Unverified sessions cost more later.** In 1.4 million production sessions, Larridin found sessions ending without a verification step led to **2.7×** more follow-up fixes. **[VERIFIED][HIGH]**
- **Context and validation predict success.** An independent 9,374-run trajectory study found that agents which gathered context before editing and invested in validation succeeded more often. **[VERIFIED][HIGH]**
- **Long vendor runs lack a denominator.** Cursor reported a 52-hour run producing a 151,000-line PR, plus 36-hour and 30-hour builds. It gave no success-rate denominator; "merge rates comparable" is asserted without a figure. **[DERIVED][HIGH]**
- **What the long runs shared** **[DERIVED][HIGH]**:
  - a plan the human approved before code
  - separate agents or a cheaper separate model judging progress against that plan
  - decomposition into fresh sub-tasks
- **Context cliff.** Quality reportedly falls off sharply at about 65–85% of context rather than declining gradually. **[DERIVED][HIGH]** This is a claim from a practitioner guide, not a controlled measurement, so I would treat the threshold as **[MEDIUM]** regardless of the source tag.

**For a reconstruction workstream, the oracle hierarchy matters as much as having one.** **[DERIVED — mine]**

| Oracle | Proves | Blind to |
|---|---|---|
| Compiles | Syntax and types | Everything semantic |
| Function byte-matches (objdiff / match script) | That function's codegen equals the original | Linkage, data, relocations, whole-TU layout |
| TU fully links into the identical original | The object's contribution is exact | Runtime behaviour only if the link is incomplete |
| Rebuilt DOL/disc hash-equals retail, or boots and passes smoke | End-to-end | — |

The memory index says the decomp factory's `match.py` was cross-checked against objdiff (agree=8/8). **[Unverified this session — from findings bus]**

That result is the right *kind* of evidence: two independent comparators with a positive control. Eight functions, however, is a thin sample for trusting the comparator across the long tail. **[DERIVED — mine]**

---

## 5. Where Errors Enter, and Why They Stay Invisible

### 5.1 The plan stage

- **Picking tools before the goal.** An agent that selects tools before the goal is fixed produces arbitrary, often wrong plans. Strategy teams make the same mistake when they define tactics before trajectory. Downstream work then looks competent while serving no defined objective. **[VERIFIED][MEDIUM]**
- **Undefined scope cascades.** One source traces a single undefined scope to wrong estimates, missed milestones, lower quality, unclear roles, budget overruns and client mismatch. **[DERIVED][MEDIUM]** No source measures how much the damage grows.
- **Strategic review gets crowded out.** IESE advises reviewing strategic and operational follow-up separately, because operational items crowd out slower strategic ones when they share a meeting. **[DERIVED][MEDIUM]**

**Mapped to gsd-autonomous.** **[DERIVED — mine]**

- The `discuss` step (CONTEXT.md) is where scope enters.
- In `--interactive`-off mode, grey areas are auto-answered. That is precisely where one early wrong assumption becomes N phases of competent-looking work.
- Per-phase SUMMARY/VERIFY steps are operational status. None of them goes back and asks whether the milestone's premise is still right.

### 5.2 The handoff

Two figures describe the same failure from different angles. **[OBSERVED][HIGH]**

- **75.3%** of multi-agent code-generation failures are attributed to meaning lost in the planner-to-coder handoff.
- UC Berkeley's MAST analysis of more than 1,600 traces classed **75.17%** of failures as "silent gray errors": code that compiles and passes basic checks while violating intended logic.

The two figures come via one secondary article. Whether they are independent measurements cannot be determined from what was supplied.

**Decomp-specific twist.** **[HYPOTHESIS — mine]** A byte-matching oracle largely *closes* the silent-gray-error gap at function level, because a semantic deviation almost always changes codegen. It does not close the gap at:

1. **Non-matching work**, such as tooling, splitting config and fabric/model scripts, where "green" means "ran".
2. **Naming and typing.** A matching function with wrong struct field names, wrong types or wrong symbol attribution is a silent gray error that poisons every later function built on those types.
3. **Split boundaries.** A wrong function split lets the AI "fail or cheat" (see §6).

---

## 6. Domain Evidence: AI Decompilation on a Real Game

**Klonoa: Empire of Dreams.** **[OBSERVED][MEDIUM]** The source is a single first-hand write-up.

| Metric | Value |
|---|---|
| Curated-benchmark function match | 74% |
| Whole real game, code bytes matched | **51%**, after about a year of tooling work with human collaborators |
| Functions | 663, unusually large |
| Reachable only via pointer tables | ~20% |
| AI-guided search tool | "most of the time doesn't provide any useful insights" |
| Human role | Reads every batch report to steer the next round |

The stalled tail is large, tangled functions and mis-split functions, where the AI fails or cheats.

**Loose versus strict completion on public byte-identical rebuild boards.** **[DERIVED][LOW]** This comes from a single listing with no methodology.

| Loose ("decompiled") | Strict ("fully linked") |
|---|---|
| 100.00% | 62.98% |
| 64.09% | 0.01% |
| 36.55% | 0.01% |

**Implications for wsr100.** **[DERIVED — mine, weight accordingly]**

1. **Expect a plateau near the halfway mark on bytes,** not on function count. Small leaf functions match early and inflate the function-count figure.
2. **Report both loose and strict figures in every phase SUMMARY.** A phase that raises "functions matched" while "TUs fully linked" stays flat has not advanced the deliverable.
3. **Pointer-table-only reachability (~20%)** is a discovery problem, not a matching problem. It needs a phase of its own with a mechanical coverage oracle, such as "every vtable/jump-table target has an owning symbol". Otherwise autonomous loops will declare done while never finding those functions.
4. **The memory entry "KEOS-DTK Phase 5 replay = VALUE_TEST_FAILS (fabric C−B=0, gain over history is the model's)"** fits this evidence directly: tooling improvement that does not move the outcome metric. **[Unverified this session — from memory index; verify before relying on it]**

---

## 7. Reviewer Independence and Enforcement

- **Shared context repeats the author's mistakes.** Three independent sources report that a reviewer sharing the author's context repeats the author's assumptions. **[VERIFIED][HIGH]**
  - A consultancy defines independence as the reviewer receiving only the artifact and the specification.
  - It reviews the **plan** as a separate stage, because artifact reviewers are handed that same plan.
  - A fresh context removes rationalizations. It does not fix a flawed spec.
- **Different model families.** Pairing reviewers from different model families is proposed as one way to vary blind spots. **[VERIFIED][HIGH]** as a proposal. Its effectiveness is not measured in the supplied material.
- **Advisory versus blocking review.** At one firm, independent review ran at **4%** while advisory and **>80%** once gates blocked execution, PRs and shipping. **[OBSERVED][HIGH]** This is one firm's self-report. The gated reviews caught policy/enforcement drift and concurrency faults that only appear under client load.

**Mapped to the workflow flags.** **[DERIVED — mine]**

- `--converge` / `--cross-ai` (gsd-plan-review-convergence) is the only built-in mechanism that reviews the **plan** with a different model before execution. By the evidence above, that is the highest-leverage checkpoint.
- It requires `workflow.plan_review_convergence=true`. Whether that is set for `wsr100` is **unknown**, because I did not read the config.
- If the convergence reviewer is fed the same CONTEXT.md the planner used, it inherits the scope error. To remove it, the reviewer needs the original milestone spec or requirements, not only the planner's restatement.

---

## 8. Workflow Gates Measured Against the Evidence

| gsd-autonomous stage | Evidence says the risk is | Proposed control **[DERIVED — mine]** |
|---|---|---|
| Phase discovery (roadmap.analyze) | Roadmap written with the goal unset → arbitrary plans | Before phase 1, assert the milestone states a **measurable** end condition (e.g. strict linked % target) |
| Discuss (auto-answered grey areas) | Single early scope error cascades invisibly | Use `--interactive` for any phase whose grey areas touch types, split boundaries or oracle definitions; auto-answer only mechanical choices |
| Plan | Planner-to-coder meaning loss (~75%) | `--converge` with a different-family reviewer that receives the original spec, not the CONTEXT.md alone |
| Execute | Chunk exceeds the 80% horizon; futile-task sink | Tasks sized to ≤~30 min of contractor-equivalent work; per-task give-up bound and escalation to a human list |
| Verify | "Compiled / ran" accepted as done | Blocking gate on the strict oracle; comparator cross-check with a positive and a negative control |
| Between phases | Operational status crowds out strategic review | A separate, cheap checkpoint every N phases asking whether the milestone premise still holds, independent of SUMMARY |
| Context | Reported cliff at 65–85% | Fresh subagent per phase (the workflow's background dispatch already supports this); never carry a long main context across phases |
| Milestone audit / complete | Loose % declared as done | Audit must cite the strict figure; "complete" refused if strict ≠ target |

---

## 9. Proposals You May Not Have Considered

1. **Leak-seal the agent against reference decomps.** **[HYPOTHESIS — mine]** If a public WSR or adjacent decomp is reachable, measure the agent's match rate with and without it, as Cursor did. The gap tells you how much of your throughput is copying, which matters for licensing and provenance, not only honesty.
2. **Measure every-time success on a held-out function set.** **[DERIVED — mine]** Run the same N functions three times each and report pass^3 alongside pass@3. By the SWE Atlas ratio, expect a 2–3× difference. Use pass^3 to size how many autonomous tasks one human can supervise.
3. **Futility registry.** **[DERIVED — mine]** Record functions that fail K attempts across model versions. The 11%/12.4% finding says this class is stable. Route it permanently to humans instead of re-spending on it every wave.
4. **Types-as-spec review.** **[HYPOTHESIS — mine]** Struct and class layouts are the "plan" that every later function inherits. Review type headers as a separate blocking stage. This is the decomp analogue of plan review, and the place where a matching-but-wrong artifact does the most downstream damage.
5. **Re-check the chunk size twice a year.** **[DERIVED — mine]** The 7-month doubling means today's task sizing will be conservative within a year. Store the sizing constant in config with a review date, not in prose.
6. **Put model choice before tooling spend.** **[OBSERVED][HIGH] basis** The model, not the wrapper, drives success. Before investing more in the factory harness, check whether a model swap moves the strict metric more cheaply.

---

## 10. Where the Evidence Is Thin

- **No wsr100-specific data.** Every mapping to this workstream is inference. I have not seen its roadmap, phases, current strict and loose percentages, or oracle definitions.
- **Decompilation evidence** is one first-hand project write-up **[MEDIUM]** and one uncredited progress listing **[LOW]**. Neither is controlled, and Klonoa (PS/GBA-era, large functions) may not transfer to a Wii C++ codebase built on EGG/NW4R.
- **The 75% handoff figures** reach this report through a single secondary article.
- **The 4%→80% enforcement figure** is one firm's self-report.
- **The 65–85% context cliff** is a practitioner claim without a published measurement.
- **The cause of the 50/80 ratio.** The METR ratio is robust within METR's task suites. Whether it holds for byte-matching decomp, which has an unusually crisp oracle and may therefore sit *better* than average, is unmeasured. This is the one place the evidence could be too pessimistic for your case.
- **Independence of sources.** The two METR versions are the same study, and several "three sources agree" items may share upstream origins that were not traceable here.

---

## 11. Next Action

The report stops short of executing `/gsd-autonomous --ws wsr100`. The evidence argues against launching a blind end-to-end run before three things are known:

1. the milestone's strict completion target
2. whether `plan_review_convergence` is enabled
3. which phases have a mechanical acceptance oracle

Reading the wsr100 ROADMAP/STATE and config would answer all three.

Should I read the wsr100 planning files and then launch with `--interactive --converge`, starting at the first incomplete phase?

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: METR's 50% and 80% time horizons have doubled about every seven months since 2019, so the fixed 5x ratio between them can be carried forward as models improve, with chunk sizes revisited twice a year. · Fuente [3] afirma: A steady doubling of agent task length cannot be taken at face value, because part of the apparent gain is answer retrieval and benchmark cheating; METR's own estimate for GPT-5.6 Sol ranged from 11.3 to over 270 hours depending on how cheating was counted, and METR called none of those figures reliable.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Use [0]'s trend and ratio only for leak-sealed, cheating-audited measurements; for recent frontier models, or for estimates on private codebases where no public fix exists, [3] says the headline horizon, and so any chunk size derived from it, is unreliable and needs independent verification.

**CONTRADICCIÓN** — Fuente [2] afirma: Controlled measurement puts the frontier agent's 50% task horizon near two hours, and that figure is used as the benchmark for discounting vendor claims of 25 to 52 hour runs. · Fuente [3] afirma: METR's latest estimate for a newer frontier model, GPT-5.6 Sol, is at least 11.3 hours and possibly over 270 hours, though METR called none of these figures reliable.
El conflicto NO está resuelto. Explicación probable: distinto año o periodo (TIMEFRAME).
Para el operador: The roughly two-hour figure is the o3-era measurement and should not be treated as the current ceiling; for present-day models the controlled horizon is contested, somewhere between about 11 hours and an unreliable upper bound, so neither source gives a trustworthy current number.

**CONTRADICCIÓN** — Fuente [2] afirma: Long autonomous runs succeed because of the structure around the model: human plan approval, separate evaluator agents or models, and decomposition into fresh sub-tasks, so that scaffolding is what should be funded. · Fuente [5] afirma: The underlying model, not the surrounding agent product, is the main driver of success, and the gap between agent products shrinks with each model generation, so paying a premium for wrapper tooling is a weaker bet than choosing the model.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: [5] measured single real-bug fixes across 19 agent products, while [2] describes multi-day, multi-agent builds with no success-rate denominator; weight the model choice for bounded bug-fix work, and treat the value of harness structure on very long runs as plausible but unmeasured in these sources.

## Sources

- <https://arxiv.org/html/2503.14499>
- <https://arxiv.org/html/2503.14499v1>
- <https://o-mega.ai/articles/long-running-coding-agents-the-2026-guide>
- <https://www.adwaitx.com/cursor-long-running-agents-autonomous-coding/>
- <https://arxiv.org/html/2604.02547v1>
- <https://arxiv.org/abs/2604.02547>
- <https://larridin.com/blog/coding-agent-benchmark-vs-real-world-performance>
- <https://intuitionlabs.ai/pdfs/long-running-ai-agents-reliability.pdf>
- <https://agentnativeengineering.com/field-notes/2026-06-28-reward-hacking-inflates-coding-agent-benchmarks/>
- <https://www.iese.edu/insight/articles/12-planning-pitfalls/>
- <https://studyx.ai/questions/4mgyysz/inside-agentic-ai-core-architecture-of-agentic-systems-question-2-of-8-question-what-are>
- <https://lianedavey.com/common-mistakes-in-strategic-planning/>
- <https://www.saviom.com/resources/project-management/articles/project-management-mistakes/>
- <https://www.emergentmind.com/topics/planner-executor-reviewer-pipeline>
- <https://hyrax.dev/blog/agentic-sdlc-review-remediation>
- <https://www.aceengineer.com/methodology/cross-review/>
- <https://recursiveai.institute/en/research/why-recursive-agents-need-independent-reviewers.html>
- <https://docs.bswen.com/blog/2026-03-26-multi-agent-coding-workflow/>
- <https://blog.asie.pl/2020/08/reconstructing-zzt/>
- <https://decompilation.wiki/applications/program-reconstruction/>
- <https://mattmichie.com/2026/02/05/reconstructing-a-dos-game-from-binary/>
- <https://gambiconf.substack.com/p/starting-a-decompilation-project>
- <https://educationpals.ai/articles/technology-game_decompilation>
- <https://decomp.dev/projects>
- <https://kotaku.com/dragon-age-origins-source-code-decompile-project-2000733509>
- <https://tech.yahoo.com/gaming/articles/super-smash-bros-melee-gets-125745739.html>

_Note: 2 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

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
- **Duration:** 932.6 s
- **Errors during run:** 7
- **Started at:** 2026-09-30T00:17:25Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 4 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×6, C_PRACTITIONER×4, UNKNOWN×18 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 7, VERIFIED 3, DERIVED 4 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / HIGH [EVIDENCE] — 4 source(s), families B_ACADEMIC, UNKNOWN — _What measured data exists on how long AI coding agents can work through a multi-stage soft_
- `COVERED` / HIGH [COUNTEREXAMPLE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _What happens to agent success rates when independent researchers measure them on real, lon_
- `THIN` / MEDIUM [MECHANISM] — 4 source(s), families B_ACADEMIC, UNKNOWN — _Why do mistakes made while an agent is planning an early phase grow larger in later phases_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _When does adding an independent reviewer between an AI agent's planning, building and chec_
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _When reconstructing an old game's program so it matches the original byte for byte, where _
- `UNCLASSIFIED` / LOW [EVIDENCE] — 5 source(s), families UNKNOWN — _In fan projects that rebuilt a whole game's source code until it compiled back to the iden_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.aib.vote/en/news/mirrorcode-ai-autonomous-coding...': page-fetch: https://www.aib.vote/en/news/mirrorcode-ai-autonomous-coding-tasks: HTTP Error 429: Too Many Requests`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://projectmanagementformula.com/common-mistakes-in-plan...': page-fetch: https://projectmanagementformula.com/common-mistakes-in-planning-phase/: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`

</details>
