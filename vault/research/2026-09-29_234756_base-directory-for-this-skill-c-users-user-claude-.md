# Wave-Parallel Phase Execution Under Evidence: Pre-Execution Report for `gsd-execute-phase 1 --ws decomp --no-transition`

**Date:** 2026-09-29 · **Worktree:** `wt_keosdtk_home` (branch `keosdtk-home`, clean at session start)

## Tag legend

| Tag | Meaning in this report |
|---|---|
| `[OBSERVED]` | A measured figure reported by a source. Measured by the source, not by me. |
| `[VERIFIED]` | Two or more independent sources report the same measured pattern. |
| `[DERIVED]` | A conclusion inferred by combining sources. It was not measured directly. |
| `[HYPOTHESIS]` | My projection onto this phase. It is untested. |
| `[CONTEXT-UNVERIFIED]` | A fact taken from this session's injected memory or hook context. I did not re-read it from disk this turn. |
| `[HIGH]` `[MEDIUM]` `[LOW]` | Source-quality grade, carried over unchanged from the research learnings. |

---

## 1. What this report is, and what it is not

- **The phase has not been executed.** I did not run the `execute-phase` workflow, `gsd-tools query init.execute-phase`, or any subagent. I did not read any plan file for Phase 1 of the `decomp` workstream. The wave grouping, plan count and dependency graph are therefore **unknown**, and nothing below should be read as a statement about them.
- **What this report does:** it takes the research learnings on multi-agent and parallel coding execution and judges the execution model this command would run: dependency waves, a lean orchestrator, one fresh subagent per plan, then a verification gate. It ends with go/no-go preconditions and options the command does not offer by default.
- **Why no execution:** the task framing asked for a final report built from research learnings. Running the phase would spawn subagents, mutate state and possibly consume a GEX44 slot. Those are separate decisions for you to make (see §9).

---

## 2. Parsing the invocation

Argument string: `1 --ws decomp --no-transition`

| Token | Status | Basis |
|---|---|---|
| `1` | Phase number | Stated in the prompt. `[OBSERVED]` |
| `--wave N` | **Inactive.** The literal token is absent. | The prompt's own flag rule. `[OBSERVED]` |
| `--gaps-only` | **Inactive.** The literal token is absent. | Same rule. `[OBSERVED]` |
| `--interactive` | **Inactive.** The literal token is absent. | Same rule. `[OBSERVED]` |
| `--ws decomp` | Present, but not among the three documented optional flags. Probably selects the workstream (`decomp`), so plan discovery resolves under that workstream's planning directory. | Inferred from naming. The workflow spec was not read. `[HYPOTHESIS]` |
| `--no-transition` | Present, and also not documented in the prompt. Probably suppresses the automatic advance to the next phase after verification. The prompt still says "Preserve all workflow gates … routing". | Inferred from naming. `[HYPOTHESIS]` |

**Effective mode:** a standard full-phase run, with every wave executed and then verification. There is no wave filter, no gap filter, and no inline or sequential mode. `[DERIVED]`

⚠ **Two undocumented flags are a documentation-executability gap.** If `--ws` and `--no-transition` are real, the prompt template should list them. If they are not, the run is silently ignoring intent. The workflow spec at `.claude/gsd-core/workflows/execute-phase.md` (project-local first, then global) decides which. `[HYPOTHESIS]`

---

## 3. Evidence base (all learnings, tags preserved)

| # | Claim | Figures | Tags |
|---|---|---|---|
| E1 | Native Agent Teams mode is faster, but quality is equal to or worse than one sequential agent. | LogRocket: 29m50s→16m05s, $7.71→~$1.99, but 18 passing tests vs 61. Co-Coder (arXiv 2606.00953): 536s vs 800s, pass rate 54.1% vs 56.8%. | `[VERIFIED][HIGH]` |
| E2 | The worst benchmark outcomes were coordination failures, not model failures. Interface agreement before the split looks decisive. | OpenAI Agents SDK handoff: 90s, $0.009, **0/5** suites (one agent never read a file expecting a different export shape). Claude-Flow: 10 workers requested, **1** ran, ~38 min. | `[DERIVED][HIGH]`. The causal link is inferred, not tested. |
| E3 | Separate code copies isolate writes, but agents still collide on shared runtime state: database, ports, background jobs, the "what is done" record, and handoff notes. | One incident: an agent acted confidently on another module's handoff. | `[VERIFIED][MEDIUM]` |
| E4 | AI code that works and passes tests still carries recurring anti-patterns. Capability drops on multi-file and legacy work. | Ox Security, 300 repos: 10 anti-patterns at 80–100% prevalence. 42% on multi-file refactors, 35% on legacy. No source measures collision frequency or rework hours. | `[OBSERVED][MEDIUM]` |
| E5 | An orientation/context layer beats more agents or a stronger model on an established codebase. | Meta: 50+ agents wrote 59 files of ~1k tokens covering 100% of modules. Tool calls −40%, investigations from ~2 days to ~30 min. Augment (Feb 2026): a weaker model with context beat a stronger one without it. | `[OBSERVED][MEDIUM]` |
| E6 | Agent PRs conflict more than human PRs, and cooperation lowers success. | AgenticFlict: 27.67% conflict rate over 142k+ PRs vs a typical 10–15% for humans. CooperBench (600 tasks): ~30% lower success cooperating, leading models ~25% cooperative success. A hierarchical coordinator beats peer negotiation and locks. Anthropic guidance: 3–5 agents. | `[DERIVED][LOW]` |
| E7 | Long divergence from mainline makes integration harder. Short branches, daily syncs and small increments help, but only with strong tests and CI. | Contrast not quantified. | `[DERIVED][LOW]` |
| E8 | Adding agents to sequential tasks degrades performance. It helps only on truly independent subtasks. | Google/MIT (arXiv 2512.08296), 180 configs: **−39% to −70%** on sequential tasks, **+80.9%** on independent ones. Rule of thumb: if a single agent already exceeds ~45% on a non-decomposable task, adding agents likely hurts. 87% architecture-prediction accuracy. | `[OBSERVED][HIGH]` |
| E9 | Start with 3–5 agents. Parallelism buys speed, not savings. | Teams starting at 20+ lost most of the speedup. 5 agents ≈ 5× tokens for a 3–4× wall-clock gain. Another source reports ~15× tokens. | `[OBSERVED][HIGH]`. The token figures disagree in magnitude and agree only in direction. |
| E10 | Uncoordinated parallelism amplifies errors. A central orchestrator and a review stage contain them. | Error amplification 17.2× with no coordinator vs 4.4× with one. Reviewer stage: +15–20% time, −30–40% defects. | `[OBSERVED][HIGH]` |
| E11 | Underperformance is usually a harness problem, not a model problem. | Completion 70–80% baseline, 75–82% with prompt iteration, 92–97% with traces, per-call output checks, checkpoints and escalation. Output checks: +10–20 points. Checkpointing: −40% token cost per task. | `[OBSERVED][HIGH]` (single practitioner source; not audited) |
| E12 | Agentic token exposure is two orders of magnitude above chat. | Chat 1k–10k tokens vs agentic 100k–1M. One runaway agent spent $800 over a weekend. Example ceiling: $5 per research task. | `[OBSERVED][HIGH]` |
| E13 | Most teams cannot tell whether multi-agent pays off. | LangChain 2026: 57% have agents in production, 48% run no offline evals, 63% no online monitoring. The strongest pro-multi-agent case comes from a vendor with uncited figures. No documented reversions. | `[DERIVED][HIGH]` |

**Evidence-quality caveats I cannot resolve from the learnings:**

- The E1 LogRocket comparison of 18 vs 61 passing tests counts **tests shipped**, not a pass rate over a fixed suite. The two runs may have written different test sets, so the 3.4× gap is weaker evidence than it looks. `[DERIVED]`
- The E1 Co-Coder gap of 54.1% vs 56.8% is 2.7 points, with no confidence interval in the learning. It supports "not better". It does not establish "worse". `[DERIVED]`
- The E8 thresholds come from one study reported through one source. The other two sources agree only qualitatively. `[OBSERVED][HIGH]`, single-study dependence.
- **No source measures the thing that matters most here:** how often concurrent agents in one repo break each other, and how many hours repair costs (stated explicitly in E4). **This gap is the central unknown.**

---

## 4. Synthesis: what the evidence says about wave-based execution

### 4.1 The GSD wave model is structurally on the right side of the evidence

| GSD design element | Evidence it aligns with | Assessment |
|---|---|---|
| Dependency analysis groups plans into waves; only same-wave plans run in parallel. | E8: parallel gains exist only for independent subtasks; dependent chains lose 39–70%. | ✓ Correct shape, but only as good as the dependency analysis. A missed dependency puts a sequential pair in one wave, which is exactly the −39–70% regime. `[DERIVED]` |
| A lean orchestrator (~15% of context) coordinates, and subagents get fresh context. | E10: central coordination cuts error amplification from 17.2× to 4.4×. E6: a hierarchical coordinator beats peer negotiation. | ✓ Hierarchical, not peer-to-peer. `[DERIVED]` |
| A verification gate runs after the waves. | E10: a review stage gives −30–40% defects for +15–20% time. E11: output checks give +10–20 points. | ◆ Partial. Phase-level verification is one checkpoint at the end. E11's gain comes from checks **after every tool call**, which is a per-plan concern. `[DERIVED]` |
| A fresh 100% context per subagent. | E5: context quality beats model strength. | ⚠ Fresh context is also *empty* context. Unless `<required_reading>` carries an orientation layer, each subagent rediscovers the codebase, which is the cost Meta's 59 orientation files removed. `[HYPOTHESIS]` |

### 4.2 Where the model is exposed

1. **Shared state is where collisions happen, not the code.** `[VERIFIED][MEDIUM]` (E3). In a GSD phase the shared records are `STATE.md`, the roadmap, per-plan `SUMMARY.md` files that later plans read, and the build tree. If more than one subagent writes to any of them, a separate copy of the code does not help. The handoff-misread incident in E3 matches the GSD pattern of a later plan reading an earlier plan's summary. `[HYPOTHESIS]`
2. **Interface drift between same-wave plans.** E2's 0/5 failure came from one agent never reading a file that expected a different export shape. Plans in the same wave that touch one header, symbol map or config are that failure waiting to happen. `[DERIVED][HIGH]`
3. **"Faster" is the only claim parallelism reliably delivers.** E1 and E9 agree: waves shorten wall-clock time and cost more tokens. If the constraint on this phase is correctness or the matching rate rather than elapsed time, the wave-parallel default optimises the wrong variable. `[DERIVED]`
4. **The phase cannot score itself.** E13 says most teams lack the instrument that would show whether parallel execution paid off. A green verification gate proves the plans' own acceptance criteria. It is not a comparison against a sequential baseline. `[DERIVED]`

---

## 5. Applying this to the `decomp` workstream specifically

The rows below come from session-injected context, not from reading this worktree. Treat all of them as `[CONTEXT-UNVERIFIED]`.

| Context fact | Source | Relevance |
|---|---|---|
| Findings bus: "KEOS-DTK decomp factory W3: objdiff cross-check of match.py, OBJDIFF_XCHECK agree=8/8" | Hook context | A matcher/oracle exists and has been cross-checked, so per-plan output verification (E11) has a real instrument. |
| KEOS-DTK mission: Phases 1–4 closed 2026-09-28. **Phase 5 replay = VALUE_TEST_FAILS** ("fabric C−B=0, gain over history is the model's"). Never re-arm local Ralph `m-3e68e085a700`. | MEMORY.md | ⚠ This is a **local observation that runs against E5**: here the gain was attributed to the model, not the context "fabric". I do not know the fabric's design well enough to reconcile this. Do not assume E5 transfers. |
| Windows host rule: **cap of 2 parallel Agent spawns**, and Agent dispatch alone in its batch. | Global CLAUDE.md | Binding here. It **overrides** the 3–5 guidance in E6 and E9. Waves wider than 2 plans must be split into sub-waves. |
| Host starvation was measured before (146 MB free of 32 GB; 48 `claude` processes). The recovery banner reports missing panes this morning. | MEMORY.md / hook | E9's point that "coordination overhead wipes out speedup" gets worse on a starved host. The measured failure there was hook deadlines → a denied tool → the turn dies. **Measure free RAM before spawning.** |
| KEOS Autopilot runs unattended and **shares the GEX44 slot lease**. | MEMORY.md | If any Phase 1 plan dispatches GEX44 work, it contends with Autopilot for one slot. See `slot_ledger.py --status`. |

### Task-structure hypothesis for decompilation

`[HYPOTHESIS]` Function-level matching is close to the E8 "truly independent" regime: each function is matched against its own target bytes with an objective oracle (objdiff). That favours parallelism. The shared hubs are the exception: the symbol map, splits/config, section layout and the build script. A change there is a dependency edge for every function in the affected translation unit. The E2 lesson maps directly: **plans that touch hub files belong in their own earlier wave, or under one designated writer, never in parallel with the function-matching plans.**

`[HYPOTHESIS]` E8's 45% rule of thumb also applies at the plan level. If a single agent already matches most functions in a translation unit sequentially, fanning that unit out across agents is more likely to add merge and symbol conflicts than matches.

---

## 6. Go/no-go preconditions before running the phase

Checks the command does not perform by default, ordered by cost:

| # | Check | Why (evidence) | Pass condition |
|---|---|---|---|
| P1 | Host free RAM, and the count of live `claude` processes. | Memory: starvation → dead turns. E9 overhead. | Headroom well above the starvation incident. At most 2 concurrent subagents (Windows rule). |
| P2 | Read the workflow spec and confirm what `--ws` and `--no-transition` do. | §2 gap. | Both documented, or explicitly confirmed. Otherwise stop. |
| P3 | Enumerate each wave's plans and the **files each plan writes**. Any overlap within a wave means splitting that wave. | E2, E3, E6 (27.67% conflict rate). | Same-wave write-sets are disjoint, **including** `STATE.md` and the summary files. |
| P4 | Confirm a single writer for phase state: the orchestrator writes `STATE.md`/roadmap, and subagents write only their own `SUMMARY`. | E3 (a single designated writer in front of shared state). | Stated in the spec or enforced. |
| P5 | Confirm each plan's verification invokes the objdiff/`match.py` oracle per function, not only at phase end. | E11 (per-step checks, +10–20 pts). E10 (review stage). | Per-plan acceptance runs the oracle and fails closed. |
| P6 | Set a per-plan token/spend ceiling. | E12 ($800 runaway weekend; per-task envelope). | Written down before launch. |
| P7 | GEX44 slot state, if any plan dispatches remote work. | Memory (shared lease with Autopilot). | `slot_ledger.py --status` read, not assumed. |

---

## 7. Options the command does not offer, worth considering

1. **A "Wave 0" interface blueprint.** Before the function waves, one plan fixes the hub files (symbols, splits, section map) and commits them. Every later wave reads them and none writes them. This is Co-Coder's shared-blueprint-first design (E2) turned into a GSD plan. `[DERIVED]`
2. **A/A before A/B on execution mode.** Run one wave with `--interactive` (sequential, inline), then the next with default parallel, and compare the matched-function rate per token spent, not only elapsed time. This directly addresses E13's "no instrument" problem at the cost of one wave. `[HYPOTHESIS]`, but cheap.
3. **Pace with `--wave N` on purpose.** Combined with the cap of 2, running wave by wave gives a checkpoint where you can see whether parallel plans collided, before the next wave builds on them. E7's "short separation" argument applies to waves as much as to branches. `[DERIVED]`
4. **Log rework rate as a first-class metric.** For each plan, record how many functions had to be re-matched or reverted because of a sibling plan. No public source measures this (E4). Your own number is the only one that will decide whether parallel execution pays off in this repo. `[DERIVED]`
5. **An orientation file per translation unit, reused across plans.** A ~1k-token note per module in the Meta style (E5), referenced in every subagent's `<required_reading>`. Given the local Phase 5 result (model gain, fabric C−B=0), **run this as a measured experiment with and without the note, not as an assumed win.** `[HYPOTHESIS]`
6. **Treat `--no-transition` as the right default for this workstream.** A human or oracle check between phases matches the E10 review-stage economics (+15–20% time for −30–40% defects). If the flag does what its name suggests, keep it. `[HYPOTHESIS]`

---

## 8. Where the evidence is thin

- **Collision frequency and repair cost for concurrent agents in one repo:** not measured by any source (E4). This is the most decision-relevant unknown.
- **Token multiplier:** 5× vs 15× (E9). The true figure for this phase could fall anywhere in that range or outside it.
- **Transfer to decompilation:** none of the benchmarks (LogRocket, Co-Coder, CooperBench, Google/MIT) tests matching-decompilation work, where an objective byte-level oracle exists. An exact oracle probably makes parallel work *safer* than in the benchmarks, because errors are caught deterministically. That is `[HYPOTHESIS]` only.
- **The E5 context-layer claim vs the local Phase 5 VALUE_TEST_FAILS:** unreconciled. One local observation is not enough to reject a two-source finding, and it is enough to stop treating that finding as settled here.
- **The Phase 1 plans themselves:** not read. Every structural judgement in §4–§5 is conditional on them.

---

## 9. Bottom line

- **The wave model fits the evidence better than peer "agent team" modes do.** It is hierarchical, dependency-grouped and verified. Its failure modes are specific and checkable: same-wave write overlap, shared-state writers, and hub-file edits running in parallel with consumers. `[DERIVED]`
- **On this host, the binding constraints are the cap of 2 agents and memory headroom, not the 3–5 guidance.** `[CONTEXT-UNVERIFIED]` plus `[DERIVED]`.
- **Parallelism will almost certainly save wall-clock time. Whether it saves or costs correctness in `decomp` Phase 1 is unmeasured.** The cheapest way to find out is one sequential wave against one parallel wave, scored by the objdiff oracle. `[DERIVED]`

Do you want me to proceed with the actual execution? I would start by running preconditions P1–P3: host memory, reading the workflow spec for `--ws`/`--no-transition`, and enumerating the Phase 1 waves with their write-sets. Then I would report the wave plan to you before spawning any subagent.

## Contradicciones detectadas (2)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: In the LogRocket single-task benchmark, Claude Code's Agent Teams mode was both faster and cheaper than a solo agent, cutting cost from $7.71 to about $1.99. · Fuente [8] afirma: Running agents in parallel raises cost with each added agent (about 5x the tokens for five agents, or about 15x in another source), so parallelism buys speed but not savings.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: The sources do not settle this, because [0] is one measured dollar figure on a single task and [8] gives generic token multiples across setups (and [11] also asserts that coordination multiplies cost exposure); treat 'parallel is cheaper' as unproven until you measure your own per-task spend against a single-agent baseline.

**CONTRADICCIÓN** — Fuente [3] afirma: None of the supplied sources measures how often concurrent agents break each other's work, so any claimed net time saving on an existing codebase is unaudited. · Fuente [5] afirma: AgenticFlict measured that agent-written PRs conflicted with concurrent work 27.67% of the time across more than 142,000 PRs, compared with a typical 10–15% for human PRs.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: [3] probably means only its own source subset (the codebase-intelligence survey), so the absence it asserts does not hold for the full research set: a collision-frequency figure does exist in [5], while the repair-hours cost remains unmeasured in every source.

## Sources

- <https://blog.logrocket.com/splitting-across-ai-agents/>
- <https://arxiv.org/pdf/2606.00953>
- <https://arxiv.org/html/2606.00953v1>
- <https://www.devgab.com/a/cross-project-auditing-with-parallel-ai-agents/>
- <https://amux.io/guides/splitting-work-across-ai-agents/>
- <https://arxiv.org/abs/2608.03392>
- <https://zylos.ai/research/2026-04-19-codebase-intelligence-repository-understanding-ai-agents/>
- <https://www.linkedin.com/pulse/one-codebase-multiple-ai-agents-working-same-time-herdr-carrender-zrkef>
- <https://overstandlabs.com/blogs/coding-agents-existing-codebases>
- <https://www.linkedin.com/pulse/how-i-keep-several-ai-coding-agents-from-colliding-one-israel-heskiel-lpvoc>
- <https://codex.danielvaughan.com/2026/06/06/multi-agent-coordination-problem-concurrent-agents-semantic-conflicts-codex-cli/>
- <https://alook.ai/blog/multiple-ai-agents-edit-same-repository>
- <https://docs.bswen.com/blog/2026-03-12-prevent-file-conflicts-ai-agents/>
- <https://blink.new/blog/multi-agent-coding-workflow>
- <https://community.atlassian.com/forums/discussion/2476971/advanced-git-merge-conflict-resolution-techniques>
- <https://gitkraken.com/answers/the-complete-guide-to-git-merge-conflict-resolution>
- <https://pages.nist.gov/git-novice-MSE/09-conflict/>
- <https://www.geeksforgeeks.org/git/git-merge-and-merge-conflict/>
- <https://www.geeksforgeeks.org/git/merge-conflicts-and-how-to-handle-them/>
- <https://agentmarketcap.ai/blog/2026/04/25/google-mit-multi-agent-scaling-laws-sequential-parallel-task-topology>
- <https://tianpan.co/blog/2026/04/20/sequential-tool-call-waterfalls-agent-latency>
- <https://agentmarketcap.ai/blog/2026/04/14/agent-team-architecture-pattern-2026-parallel-multi-agent-worker-pools>
- <https://www.mindstudio.ai/blog/parallel-agent-execution-vs-sequential-agents>
- <https://usekyros.ai/blog/multi-agent-vs-single-agent-ai-engineering>
- <https://harness-engineering.ai/blog/ai-agents-just-went-from-chatbots-to-coworkers-what-engineering-teams-must-build-now/>
- <https://niteagent.com/blog/2026-05-22-agent-engineering-new-discipline/>
- <https://futurepicker.com/en/ai-agents-autonomous-software-development-collaboration-2026-en/>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-execute-phase

<objective>
Execute all plans in a phase using wave-based parallel execution.

Orchestrator stays lean: discover plans, analyze dependencies, group into waves, spawn subagents, collect results. Each subagent loads the full execute-plan context and handles its own plan.

Optional wave filter:
- `--wave N` executes only Wave `N` for pacing, quota management, or staged rollout
- phase verification/completion still only happens when no incomplete plans remain after the selected wave finishes

Flag handling rule:
- The optional flags documented below are available behaviors, not implied active behaviors
- A flag is active only when its literal token appears in `1 --ws decomp --no-transition`
- If a documented flag is absent from `1 --ws decomp --no-transition`, treat it as inactive

Context budget: ~15% orchestrator, 100% fresh per subagent.
</objective>

<execution_context>
To load this command's workflow spec: check for `.claude/gsd-core/workflows/execute-phase.md` relative to the current working directory first (project-local); if it is not there, fall back to `~/.claude/gsd-core/workflows/execute-phase.md` (the global install). If neither file exists, stop — a workflow spec is required and none was found.
@~/.claude/gsd-core/references/ui-brand.md
</execution_context>



<context>
Phase: 1 --ws decomp --no-transition

**Available optional flags (documentation only — not automatically active):**
- `--wave N` — Execute only Wave `N` in the phase. Use when you want to pace execution or stay inside usage limits.
- `--gaps-only` — Execute only gap closure plans (plans with `gap_closure: true` in frontmatter). Use after verify-work creates fix plans.
- `--interactive` — Execute plans sequentially inline (no subagents) with user checkpoints between tasks. Lower token usage, pair-programming style. Best for small phases, bug fixes, and verification gaps.

**Active flags must be derived from `1 --ws decomp --no-transition`:**
- `--wave N` is active only if the literal `--wave` token is present in `1 --ws decomp --no-transition`
- `--gaps-only` is active only if the literal `--gaps-only` token is present in `1 --ws decomp --no-transition`
- `--interactive` is active only if the literal `--interactive` token is present in `1 --ws decomp --no-transition`
- If none of these tokens appear, run the standard full-phase execution flow with no flag-specific filtering
- Do not infer that a flag is active just because it is documented in this prompt

Context files are resolved inside the workflow via `gsd-tools query init.execute-phase` and per-subagent `<required_reading>` blocks.
</context>

<process>
Execute end-to-end.
Preserve all workflow gates (wave execution, checkpoint handling, verification, state updates, routing).
</process>

- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1315.9 s
- **Errors during run:** 9
- **Started at:** 2026-09-29T21:47:56Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 4 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, TRANSFERABILITY)  — SHORTFALL: only 1 axis/axes covered (TRANSFERABILITY) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, COUNTEREXAMPLE; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×3, B_ACADEMIC×3, C_PRACTITIONER×4, UNKNOWN×18 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 7, VERIFIED 2, DERIVED 4 · 4 label(s) demoted by the evidence gates
- **E4 contradictions:** 2 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, B_ACADEMIC, UNKNOWN — _What measured evidence exists on whether splitting a coding project's plan across several _
- `THIN` / MEDIUM [TRANSFERABILITY] — 5 source(s), families B_ACADEMIC, UNKNOWN — _When several coding agents change an existing codebase at the same time, rather than build_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families UNKNOWN — _What happens when several agents edit the same codebase at the same time from plans that w_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 5 source(s), families UNKNOWN — _When two changes combine without any textual conflict and each passed its own checks, how _
- `COVERED` / HIGH [COUNTEREXAMPLE] — 4 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _Which teams tried running agent plans in parallel and went back to sequential or single-ag_
- `COVERED` / HIGH [COUNTEREXAMPLE] — 4 source(s), families A_MEASURED, C_PRACTITIONER — _Which engineering teams went back from several cooperating AI agents to a single agent in _

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (TRANSFERABILITY) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, COUNTEREXAMPLE`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://www.buildmvpfast.com/blog/parallel-sequential-agent-...': page-fetch: https://www.buildmvpfast.com/blog/parallel-sequential-agent-architecture-saas-design-2026: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://www.salesforce.com/news/stories/how-engineering-beca...': page-fetch: https://www.salesforce.com/news/stories/how-engineering-became-agentic/: HTTP Error 403: Forbidden`

</details>
