# How the Research Should Shape Phase 5 (`--ws dws`) Planning

**Scope and a disclosure first.** This is a synthesis report, not an executed `plan-phase` run. I did **not** read `ROADMAP.md`, the dws workstream's `CONTEXT.md`, or any existing `RESEARCH.md` for Phase 5, so nothing below states what Phase 5 *contains*. The learnings are about **how** planning, review loops and slicing perform: whether they help, what they cost, and how they fail. They say nothing about the dws domain itself. That is the largest gap in this report, and I name it here rather than cover it with confident prose.

Tag legend, carried from the research: `[OBSERVED]` means directly measured or reported by a source. `[VERIFIED]` means corroborated across sources. `[DERIVED]` means an inference drawn from sources. `[HYPOTHESIS]` / **SPECULATION** means my own extrapolation. The second tag is source quality: HIGH, MEDIUM or LOW.

---

## 1. Executive summary

| # | Finding | Tags | Consequence for the Phase 5 run |
|---|---|---|---|
| 1 | Planning-first has **no controlled evidence** for or against it | [DERIVED][HIGH] | Treat the research → plan → verify pipeline as a convention to instrument, not a proven gain |
| 2 | Revision gains flatten after 1–2 rounds; beyond ~3, outputs drift | [VERIFIED][MEDIUM] | Cap the planner↔checker loop at 2, and read "cap hit" as a requirements defect |
| 3 | A same-model reviewer is consistently wrong in the same way | [DERIVED][MEDIUM] | Everything countable in the plan-checker must be mechanical, not LLM judgment |
| 4 | An edit made without the full rubric in view breaks checks that had passed | [DERIVED][MEDIUM] | Every revision prompt carries the full checker rubric plus the last passing plan |
| 5 | Multi-agent setups cost roughly 15× tokens (research workflow) | [OBSERVED][HIGH] | Researcher + planner + checker is a cost multiplier; skip research when it adds nothing |
| 6 | Perceived AI speed-up and measured speed can have opposite signs | [VERIFIED][HIGH] | "The plan feels solid" is not evidence; measure the scorecard |
| 7 | Agent adoption raises complexity 35–43% and warnings ~18%, and both persist | [OBSERVED][HIGH] | Budget cleanup and internal-boundary tasks inside the plan |
| 8 | Vertical slices pay off only when they contain the hardest integration and carry internal structure | [DERIVED][MEDIUM] | Keep tracer-first, but aim the tracer at the riskiest seam, not the easiest one |
| 9 | Demo ≠ operability; 60–80% of mature-platform effort sits outside feature code | [OBSERVED][MEDIUM] (range indicative) | A green tracer does not justify declaring the phase near done |
| 10 | Fast launches need a funded correction window, and the correction may be a discard | [OBSERVED][MEDIUM] (single case) | Put an explicit post-tracer re-plan checkpoint in the plan |

---

## 2. Does the planning pipeline itself earn its cost?

### 2.1 The evidence base is empty on the central question

- **[DERIVED][HIGH]** No surveyed source reports a controlled with-versus-without comparison of the same coding agent run with a separate planning phase. There is no success-rate delta, no time delta and no cost delta. OpenDev builds a dedicated read-only planning mode, and the other sources recommend decomposition first. All of them justify it by design reasoning or anecdote.
- The absence cuts both ways: planning is **not** shown to lose either. The honest status is *open question*.

**Implication for this run:** the GSD default flow (Research → Plan → Verify → iterate) is an industry convention. Running it is reasonable. Claiming it "made Phase 5 better" is not supportable unless you measure it.

### 2.2 Self-report is a known-bad instrument here

- **[VERIFIED][HIGH]** In METR's July 2025 RCT, 16 experienced OSS developers worked 246 real tasks in codebases they knew well. They predicted AI would make them 24% faster and afterward believed they had been 20% faster. They were measured **19% slower**. Anthropic's internal survey (~50% self-reported boost) and Stack Overflow's (52%) therefore measure sentiment, not output.
- **[DERIVED][MEDIUM]** Orca X is a mature fork with a large, familiar codebase: a 55,716-test HEAD, per the memory index. That is closer to METR's conditions (mature, well-known code) than to greenfield. **SPECULATION:** this is the regime where perceived and actual gains are most likely to diverge for this project.

### 2.3 Orchestration is a cost multiplier

- **[OBSERVED][HIGH]** Anthropic measured its multi-agent research setup at roughly **15× the tokens** of a single chat. It also states that most coding tasks have fewer truly parallelizable parts than research, and that agents coordinate poorly with each other. The 15× figure is for *research*, so treat it as an order-of-magnitude warning, not a planning constant.
- **[DERIVED][MEDIUM]** The `plan-phase` default spawns at least three subagents: `gsd-phase-researcher`, `gsd-planner` and `gsd-plan-checker`, and possibly more across iterations. Each iteration of the verify loop re-spawns the planner.

**Cost-control options already in the workflow that the evidence favours:**

| Flag / mode | When the evidence supports it |
|---|---|
| No flag with an existing `RESEARCH.md` → auto-use | Default. Research that already exists is sunk cost; re-spawning buys nothing unless the domain moved |
| `--research-phase 5 --view` | Cheapest correction loop: iterate on research without re-spawning the planner |
| `--skip-research` | When Phase 5 sits inside one module whose seams are already mapped (memory shows extensive dws/UWCP scans exist) |
| `--research` (force) | Only when something upstream changed, e.g. new UWCP ownership facts or a new wire version |

### 2.4 A scorecard, so the question stops being open for *you*

**[DERIVED][HIGH]** The loop-engineering guide names five measures, with no figures attached:

1. Goal success rate
2. Iterations to reach the goal
3. Rate of no-progress runs
4. Cost per completed goal
5. Recovery rate from a failed step

A workflow that reaches the same result in more iterations, and so more spend, is a **regression**, not an upgrade.

**Suggested, not in the sources:** record these five for the Phase 5 execution and compare them against an earlier dws phase planned with `--skip-research`. N=1 per arm is anecdote, not a trial. Across several phases, though, it becomes the only like-for-like data this project will ever have on whether research-first pays. **[HYPOTHESIS]**

---

## 3. The verify loop: where the research is most directly actionable

The workflow says "iterate until pass or max iterations." Every learning about reflection loops applies here.

### 3.1 Cap the iterations low

- **[VERIFIED][MEDIUM]** Several sources converge on **1–2 revisions** as the practical ceiling. Past about 3 rounds, outputs drift, get over-edited or longer, or bounce between the same two defects. The documented test converged on round two against a cap of four.
- One source claims 3–5 rounds is the sweet spot, with **no data**. The measured examples contradict it, so weight it low.
- **Stop signals:** (a) how often the max-iterations cap is hit, and (b) flat quality scores across rounds. The example sequence 0.82 → 0.82 → 0.81 → 0.82 means the extra rounds are pure cost.

**Recommendation:** max 2 planner↔checker iterations. If Phase 5 hits the cap, the checker is usually not the problem. The phase's success criteria are too vague to converge. Route that back to `CONTEXT.md` or discuss-phase instead of granting a third round. **[DERIVED][MEDIUM]**

### 3.2 A revision without the full rubric breaks what already passed

- **[DERIVED][MEDIUM]** In a recorded run on 11 September 2026, a status update passed all five checks at **43 words**. It then received one narrow request, "make the impact clearer," sent without the rubric. The revision came back at **103 words** and blamed a vendor, so two previously-passing checks now failed, and neither was the target of the edit. Re-sending the same request **with the full rubric and the passing version in view** produced **58 words** that kept the new detail and passed all five. (The draft had started at 136 words.) A second source independently recommends comparing old and new versions and keeping the better one.

**Applied to plan revisions:** when the checker returns issues, the planner's revision prompt should contain (1) the full checker rubric, not only the failing items, and (2) the last plan version that passed the most checks, kept as the fallback. If the revision regresses on any previously-passing check, keep the prior version. Plans grow under review because of *unscoped edits*. More review rounds do not cause it and do not fix it.

### 3.3 The plan-checker will agree with the planner, reliably

- **[DERIVED][MEDIUM]** In the same test, the AI critic was consistent **and wrong on 3 of 3 runs**. It approved an "outage start time" check because the draft contained `14:02`, but that timestamp referred to affected orders, not the outage start. It counted **35 words in a 43-word draft** and **52 in a 58-word draft**. Mechanical checks caught what the critic missed. Two other sources warn that a same-model reviewer agrees too readily with the producer.
- The key property is that **repetition does not expose the error**, because the reviewer repeats the same mistake reliably. A checker that passes three times in a row is not triangulating anything.

**What to make mechanical in the Phase 5 plan-check** (my proposal, derived from the finding above):

| Check | Mechanical form |
|---|---|
| Every requirement ID from ROADMAP Phase 5 is covered by some task | Set difference over IDs |
| Every task names files that exist, or is marked create | Path existence check in the worktree |
| Every task has a verify command | Non-empty field plus a dry parse |
| Tracer task comes first and has its own verification | Ordering and field check |
| One-way-door tasks carry `checkpoint:decision` | Rating-to-checkpoint join |
| Declared gates (`pnpm check:*`) named in the plan actually exist in `package.json` | Lookup |

Reserve the LLM checker for judgment the rules cannot express: is the decomposition sensible, is the risk ordering right.

### 3.4 Unverifiable requirements are defects, not "looks fine"

- **[DERIVED][LOW]** Requirements guidance says each requirement should be verifiable by test, analysis, inspection or demonstration. If no practical verification method can be found, that is itself a sign of a quality problem, and it should be caught before work starts. A second source lists "testable and verifiable" as a defining trait. Neither gives numbers, hence LOW.
- **Applied:** any Phase 5 task whose acceptance criterion cannot be written as pass/fail goes back for rewriting. Impression-based approval is where the checker's same-model bias does its damage.

---

## 4. Tracer-first vs `--no-tracer`: which default fits Phase 5?

The workflow now defaults to **tracer-first**: one production-quality end-to-end slice, verified before any expansion.

### 4.1 What the evidence says about thin slices

- **[DERIVED][MEDIUM]** The thin-path failure the sources actually describe is a working endpoint built as one block: raw DB queries, outside calls and business rules all in one handler. It shipped value, but every test needed a live server and database, and every change was surgery. Splitting it into layers made later features additive. Wolf-Tech makes the same point from the other side: a thin slice built without automated tests, monitoring and a handful of recorded decisions (3–8 ADRs) produces "an MVP you are afraid to release." **The cost comes from skipping internal structure inside the slice, not from slicing.**
- **[DERIVED][MEDIUM]** Even vertical-slice advocates concede that layer-by-layer suits **pure infrastructure, locked requirements, regulated work, fixed contracts and multi-system integrations**. A slice backfires when it takes the easy route, UI first, and discovers late that permissions, data quality or integrations break the plan. Vertical slicing also accepts cross-feature duplication as a deliberate price that compounds across teams.

### 4.2 Fit to dws (flagged inference)

**SPECULATION [HYPOTHESIS]:** From the memory index (not re-verified this session), dws is "Distributed Workstation" work. UWCP owns Workstream/lease/broker, there is no account plane, and remote wire compatibility is a standing constraint (`AGENTS.md`: mixed client/host versions are normal, and new stream opcodes must be capability-negotiated). That profile of infrastructure, multi-host integration and a published wire contract is exactly the set of conditions under which the sources say horizontal work competes. Tracer-first is still likely right, **provided**:

1. **The tracer crosses the hardest seam.** If Phase 5 touches the wire, the tracer should go client → RPC → host effect across a real transport, not a local-only path. The `effect-authority-across-transports` rule already demands cross-client interleavings over the real transport.
2. **The tracer carries internal boundaries from day one.** Judge it by whether the second task *adds to* it without rewriting it.
3. **Wire-contract decisions are rated `one-way`.** An old peer that cannot parse a change is precisely "breaks a published contract," so keep the reversibility gate. Do **not** pass `--no-reversibility-gates` on a phase touching the wire, even for unattended runs.

If Phase 5 turns out to be pure internal infrastructure with locked requirements, `--no-tracer` is defensible by the sources' own concessions. I cannot tell which case applies without reading the roadmap.

---

## 5. What a green tracer does and does not prove

- **[OBSERVED][MEDIUM]** A demo runs only on the happy path: clean data, fast devices, no concurrent users, nothing failing. One analysis puts **60–80% of mature-platform engineering effort outside feature code**, citing unnamed "industry data," so the range is indicative only. A demo validates desirability, UX and feasibility. It cannot validate **operability**.
- **Applied:** a passing tracer proves feasibility of the path. It does not prove failure recovery, concurrency, mixed-version peers, SSH hosts or folder workspaces, all of which `AGENTS.md` requires. The plan's expansion tasks should be heavy in exactly these, and the phase should not be declared done on the tracer. The global HR router's "done" trigger also fires on completion claims.

### 5.1 Plan for correction, possibly a discard

- **[OBSERVED][MEDIUM]** Supanova built a full demo mode (landing page, signup, rate limiting, budget cap, four auto-deployed agents, gated UI) in **one day** (Feb 4). It then needed **11 fixes in 3 days**, the landing copy was rewritten three times on launch day and again five days later, and on **Feb 17** the team discarded the form funnel entirely. That is about two weeks of rework against a one-day build. The larger cost was a **wrong assumption**, not the bugs. Fast building surfaced it quickly. This is a single case.
- **Suggestion:** add an explicit **post-tracer re-plan checkpoint**. If the tracer invalidates a Phase 5 assumption, re-plan the expansion instead of patching toward the original plan.

### 5.2 Budget the maintenance tail inside the plan

- **[OBSERVED][HIGH]** CMU's MSR '26 difference-in-differences study compared 401 agent-first repositories with 606 matched controls. Agent-first repositories gained **+36.25% commits** and **+76.59% lines added**. Repositories already on AI editors gained only ~3–4%, and that gain faded and later turned negative. **In both groups**, static-analysis warnings rose **+17.7–19%** and complexity rose **+34.9–42.9%**, and both persisted.
- **[DERIVED][HIGH]** The speed payoff is one-time and conditional. The complexity cost is recurring and unconditional. This project is deep in agent-driven development already, so it sits in the "IDE-first" analogue where velocity gains are weakest.
- **Applied:** include at least one task in the Phase 5 plan whose deliverable is structural: named boundaries, removed duplication, or a ratchet entry pruned. That keeps the complexity tax from being deferred forever. The estate's shrink-only baselines (`recurring-work-debt`, `durability-unclassified`, `provider-noun-debt`) are a natural place to record it.

---

## 6. If Phase 5 proposes a rebuild

- **[OBSERVED][MEDIUM]** At the US mean software wage of **$148,100/yr** (~**$12,342 per engineer-month**, BLS), six engineers for three months cost about **$222,000** in salary alone. That is a floor: it excludes overhead, forgone features, and drag on those maintaining the old system. Proposals are written by the rewrite's advocates and skew optimistic. Netscape's gap of nearly three years between 4.0 and 6.0 is the canonical overrun. Shopify's 12-week native Shop rebuild in 2026 was contained to one app and triggered by one changed assumption: agents made building features twice cheaper. **Shopify disclosed neither the capacity consumed nor any measured gain.**
- **Applied:** if any Phase 5 task is "replace X wholesale," it should be rated `one-way` or `costly`. It should name what ships in the first increment and quantify its inputs. It should be preferred only where the old path demonstrably cannot be extended.

---

## 7. Recommended invocation profile for this run

| Setting | Recommendation | Basis |
|---|---|---|
| Research | Auto-use existing `RESEARCH.md` if present; otherwise one researcher, no parallel fan-out | §2.3 [OBSERVED][HIGH] cost; parallelism rarely helps coding |
| Max verify iterations | **2** | §3.1 [VERIFIED][MEDIUM] |
| Revision prompt contents | Full rubric plus last-passing plan; keep the prior version on regression | §3.2 [DERIVED][MEDIUM] |
| Checker composition | Mechanical checks for coverage, paths, gates and ordering; LLM only for judgment | §3.3 [DERIVED][MEDIUM] |
| Unverifiable acceptance criteria | Reject back to planner | §3.4 [DERIVED][LOW] |
| Decomposition | Tracer-first, with the tracer crossing the riskiest seam | §4 [DERIVED][MEDIUM] + [HYPOTHESIS] on dws fit |
| Reversibility gates | **On**, especially for wire/contract changes | §4.2, §6 |
| Post-tracer checkpoint | Add an explicit re-plan decision | §5.1 [OBSERVED][MEDIUM], single case |
| Structural-debt task | At least one in the plan | §5.2 [OBSERVED][HIGH] |
| Instrumentation | Record the five scorecard metrics plus cap-hit rate | §2.4 [DERIVED][HIGH] |

---

## 8. Honest gaps

1. **Phase 5's content is unknown to this report.** Every dws-specific statement is a [HYPOTHESIS] from memory-index lines, not from the roadmap.
2. **No evidence on planning-phase value.** The central premise of `plan-phase` is unmeasured in the literature surveyed.
3. **Reflection-loop evidence is thin.** It rests on one recorded run (n=3 critic runs) plus convergent but unquantified guidance. The 1–2 revision ceiling is the best-supported number and still only MEDIUM.
4. **The 60–80% operability figure** cites unnamed industry data.
5. **The 15× token figure** is for research workflows. Its transfer to a researcher/planner/checker pipeline is my inference.
6. **Supanova and Shopify** are single cases, and Shopify's lacks cost or outcome data.

---

## ▶ Next Up

**Phase 5 (dws): actually plan it.** This report did not run the workflow, read `ROADMAP.md`, or write any `PLAN.md`. The concrete next action is to execute `plan-phase` for Phase 5 in `C:\Users\User\Apps\orca-dws-wt` with the profile in §7. Do you want me to run it now with a verify cap of 2 and tracer-first, or first run `--research-phase 5 --view` to see whether existing research already covers it?

## Contradicciones detectadas (3)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: In a randomized trial, experienced developers using AI on familiar, mature codebases were measured 19% slower, so AI-coding productivity claims should not be trusted without measurement. · Fuente [1] afirma: In a difference-in-differences study, repositories that adopted a coding agent as their first AI tool gained about 36% more commits and 77% more lines, so agents are worth piloting where no AI tool is in use yet.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: These measured different things and cannot be reconciled from these sources: [0] measured time to finish a fixed task (familiar codebases, mid-2025 assistant tooling), while [1] measured commit and line volume (agent-first repositories, which also saw rising warnings and complexity); do not read [1]'s volume gain as a speed gain, and run your own before-and-after time-per-task comparison.

**CONTRADICCIÓN** — Fuente [9] afirma: The cost of building a thin slice first comes from skipping internal structure inside the slice, not from vertical slicing itself. · Fuente [10] afirma: Vertical slicing carries its own built-in cost: it accepts code duplication between features, which compounds across many teams, and it is the wrong choice for infrastructure, locked requirements, regulated work, fixed contracts and multi-system integrations.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: [9] describes one slice built by one team, where adding internal boundaries removes most of the penalty; [10] describes many slices across many teams, where duplication accumulates whatever the quality of each slice; judge your case by how many teams and features will build slices in parallel.

**CONTRADICCIÓN** — Fuente [6] afirma: Anything that can be counted or checked mechanically should go to a rule-based check, and the AI reviewer should be kept for judgment calls where no rule-based check exists. · Fuente [8] afirma: A plan item that cannot be stated as a pass/fail check is a defect and should be sent back for rewriting, not approved on a reviewer's impression.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: [8] applies to requirements and plan items, which can usually be rewritten until they are testable; [6] applies to output qualities such as tone or clarity, which may have no rule-based check; the sources do not settle which view governs an item that could arguably go either way.

## Sources

- <https://www.romandycto.org/en/blog/2026-04-08-ai-code-gen-what-actually-works-today>
- <https://arxiv.org/html/2601.13597v2>
- <https://deciphertech.io/blogs/ai-coding-agents-are-not-making-your-codebase-healthier-the-cmu-evidence-on-speed-vs-quality/>
- <https://arxiv.org/html/2601.13597v1>
- <https://arxiv.org/html/2508.11126v2>
- <https://arxiv.org/html/2603.05344v2>
- <https://www.tembo.io/blog/multi-agent-ai-coding-workflows>
- <https://happycapy.ai/blog/loop-engineering-ai-agents>
- <https://geodocs.dev/ai-agents/agent-self-correction-loop-spec>
- <https://blackseedusa.com/critique-and-revise-prompting-how-to-build-iterative-refinement-loops-for-better-ai-output>
- <https://understandingdata.com/ai-engineering-visualised/draft-critique-revise/?t=55>
- <https://sureprompts.com/blog/self-refine-prompting-guide>
- <https://www.aibussin.com/post/agents-from-first-principles-03/>
- <https://visuresolutions.com/alm-guide/requirements-management-plan-guide/>
- <https://www.smartsheet.com/content/requirements-management>
- <https://www.projectmanager.com/blog/requirements-management>
- <https://www.modernrequirements.com/blogs/solid-requirements-management-plan/>
- <https://asana.com/resources/project-management-plan>
- <https://wolf-tech.io/blog/software-building-a-practical-process-for-busy-teams>
- <https://cleverbit.software/blog/end-to-end-team-management-faster-innovation/>
- <https://monday.com/blog/rnd/software-development-methodologies/>
- <https://towardsdatascience.com/layered-architecture-for-building-readable-robust-and-extensible-apps/>
- <https://monday.com/blog/rnd/vertical-slice/>
- <https://andrewbaker.ninja/2026/06/18/from-demo-to-go-live-why-the-last-mile-is-such-a-hard-journey/>
- <https://www.linkedin.com/pulse/we-shipped-demo-mode-day-broke-rethought-whole-thing-alred-jr--z93we>
- <https://rocketdevs.com/blog/rewrite-product-after-traction>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-plan-phase

<objective>
Create executable phase prompts (PLAN.md files) for a roadmap phase with integrated research and verification.

**Default flow:** Research (if needed) → Plan → Verify → Done

**Research-only mode (`--research-phase <N>`):** Spawn `gsd-phase-researcher` for phase `N`, write `RESEARCH.md`, then exit before the planner runs. Useful for cross-phase research, doc review before committing to a planning approach, and correction-without-replanning loops where iterating on research alone is dramatically cheaper than re-spawning the planner. Replaces the deleted research-phase command (#3042).

**Research-only modifiers:**
- **No flag** — when `RESEARCH.md` already exists, auto-uses it: emits a one-line notice and exits cleanly, no prompt.
- **`--research`** — force-refresh: re-spawn the researcher unconditionally, no prompt. Bypasses the existing-RESEARCH.md auto-use path.
- **`--view`** — view-only: print existing `RESEARCH.md` to stdout. Does not spawn the researcher. Cheapest mode for the correction-without-replanning loop. If no `RESEARCH.md` exists yet, errors with a hint to drop `--view`.

**Orchestrator role:** Parse arguments, validate phase, research domain (unless skipped), spawn gsd-planner, verify with gsd-plan-checker, iterate until pass or max iterations, present results.
</objective>

<execution_context>
To load this command's workflow spec: check for `.claude/gsd-core/workflows/plan-phase.md` relative to the current working directory first (project-local); if it is not there, fall back to `~/.claude/gsd-core/workflows/plan-phase.md` (the global install). If neither file exists, stop — a workflow spec is required and none was found.
@~/.claude/gsd-core/references/ui-brand.md
</execution_context>



<context>
Phase number: 5 --ws dws (optional — when omitted, the orchestrating workflow reads ROADMAP.md and selects the next unplanned phase; `gsd-tools.cjs` itself has no auto-detect feature and requires an explicit phase number)

**Flags:**
- `--research` — Force re-research even if RESEARCH.md exists
- `--skip-research` — Skip research, go straight to planning
- `--gaps` — Gap closure mode (reads VERIFICATION.md, skips research)
- `--skip-verify` — Skip verification loop
- `--prd <file>` — Use a PRD/acceptance criteria file instead of discuss-phase. Parses requirements into CONTEXT.md automatically. Skips discuss-phase entirely.
- `--ingest <path-or-glob>` — Use one or more ADR files instead of discuss-phase. Parses locked decisions + scope fences into CONTEXT.md automatically. Skips discuss-phase entirely.
- `--ingest-format <auto|nygard|madr|narrative>` — Optional ADR parser format override (`auto` default).
- `--reviews` — Replan incorporating cross-AI review feedback from REVIEWS.md (produced by `/gsd-review`)
- `--text` — Use plain-text numbered lists instead of TUI menus (required for `/rc` remote sessions)
- `--mvp` — MVP enrichment on top of the default tracer-first ordering: frames the phase goal as a user story and, on Phase 1 of a new project, also emits `SKELETON.md` (Walking Skeleton). Vertical slicing itself is now the default (see `--no-tracer`); `--mvp` no longer *turns it on*. Can be persisted on a phase via `**Mode:** mvp` in ROADMAP.md.
- `--no-tracer` — Opt out of the default **tracer-first** decomposition and plan horizontal layers (the legacy default). By default every plan LEADS with one production-quality end-to-end `tracer` slice that is verified before any expansion task.
- `--no-reversibility-gates` — Suppress the human checkpoint that a **one-way-door** decision normally earns, for runs you intend to leave unattended. By default a decision rated `one-way` (undo needs a migration, breaks a published contract, or is impossible) gets a `checkpoint:decision` before the task implementing it. Ratings are still recorded on tasks and `costly` items still flagged — the flag changes what stops the run, not what the plan remembers.

Normalize phase input in step 2 before any directory lookups.
</context>

<process>
Execute end-to-end.
Preserve all workflow gates (validation, research, planning, verification loop, routing).
</process>

- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1215.8 s
- **Errors during run:** 9
- **Started at:** 2026-09-30T03:25:30Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 3 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 3/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE)  — SHORTFALL: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×1, B_ACADEMIC×5, C_PRACTITIONER×5, D_VENDOR×4, UNKNOWN×11 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 5, VERIFIED 2, DERIVED 7 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 3 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 4 source(s), families A_MEASURED, B_ACADEMIC — _What measured evidence exists, and who produced it, on whether AI coding agents that write_
- `THIN` / HIGH [EVIDENCE] — 4 source(s), families B_ACADEMIC, D_VENDOR, UNKNOWN — _When the same AI coding agent runs identical multi-step tasks with and without a separate _
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _At what point does having one AI model critique and revise another model's plan stop impro_
- `UNCLASSIFIED` / LOW [EVIDENCE] — 5 source(s), families D_VENDOR, UNKNOWN — _When the requirements a plan must meet can be counted or checked by rule, such as budget t_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 5 source(s), families C_PRACTITIONER, D_VENDOR, UNKNOWN — _Which software teams built a thin end-to-end working path first, before building out each _
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 3 source(s), families C_PRACTITIONER, D_VENDOR, UNKNOWN — _Which product teams shipped an early working demo of the whole system and then had to rebu_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.programming-helper.com/tech/swe-bench-coding-age...': page-fetch: https://www.programming-helper.com/tech/swe-bench-coding-agent-benchmarks-2026-software-engineering-ai-evaluation: HTTP Error 429: Too Many Requests`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.roborhythms.com/how-to-stop-ai-agents-repeating-...': page-fetch: https://www.roborhythms.com/how-to-stop-ai-agents-repeating-work-2026/: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010)>`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@mikefrehner/what-took-my-teams-years-i-d...': page-fetch: https://medium.com/@mikefrehner/what-took-my-teams-years-i-did-in-days-16c196f838ee: HTTP Error 403: Forbidden`
- `fetch_page 'https://medium.com/the-islands-edition/why-most-agent-deploy...': page-fetch: https://medium.com/the-islands-edition/why-most-agent-deployments-stall-between-demo-and-production-1adb00d4b170: HTTP Error 403: Forbidden`

</details>
