# Phase 3 (`--ws decomp`) Planning Brief: What the Evidence Supports for an AI-Assisted Matching-Decomp Factory

## 0. What this document is, and what it is not

This is the research input for planning Phase 3 of the `decomp` workstream. **It is not the output of `/gsd-plan-phase 3 --ws decomp`.**

- **Not run this turn:**
  - I did not load `plan-phase.md`.
  - I did not resolve or validate the phase against `ROADMAP.md`.
  - I did not spawn `gsd-phase-researcher`, `gsd-planner` or `gsd-plan-checker`.
  - No `RESEARCH.md` or `PLAN.md` was written.
  - None of the workflow's gates (validation, research, planning, verification loop, routing) were exercised.
- **What would make it a plan:** the synthesis below is the material a `RESEARCH.md` for this phase should contain. Turning it into a plan needs the actual workflow run against the repo's `ROADMAP.md` and phase directory.

**How to read the tags.** Every claim carries `[EPISTEMIC][SOURCE-QUALITY]`:

| Tag | Meaning |
|---|---|
| `[OBSERVED]` | Directly reported as measured by a source |
| `[DERIVED]` | An inference from one or more sources that the sources do not themselves state |
| `[HYPOTHESIS]` | My speculation or domain inference, not backed by the collected sources |
| `[CONTEXT-MEMORY]` | Taken from this project's persistent memory or findings bus. Not re-verified this session |
| `HIGH / MEDIUM / LOW` | Source quality of the underlying evidence |

---

## 1. Executive summary

1. **Retries have a knee around attempt 3.** In the one benchmark available (Mizuchi, 60 functions, 2 projects):
   - 74% of functions matched `[OBSERVED][MEDIUM]`.
   - About half of those matches came on the first attempt `[OBSERVED][MEDIUM]`.
   - A function still unmatched after attempt 3 had roughly a 1-in-4 chance of matching by attempt 12 `[OBSERVED][MEDIUM]`.
   - 53 of 60 outcomes were identical across three runs `[OBSERVED][MEDIUM]`.
   - A stable core of 12 functions failed every time `[OBSERVED][MEDIUM]`.

   **Planning consequence:** set a hard per-function attempt cap and route the residue to a human queue or a non-LLM tool `[DERIVED][MEDIUM]`.

2. **"Percent decompiled" is not a finish line.** Decompiled-versus-linked gaps as large as 64.09% versus 0.01% appear on public boards `[OBSERVED][MEDIUM]`. The denominator itself can be uncertain `[OBSERVED][MEDIUM]`, and the late stage is where the easy functions run out `[OBSERVED][MEDIUM]`.

   **Planning consequence:** Phase 3 success criteria must name the metric and the denominator `[DERIVED][MEDIUM]`.

3. **Vendor throughput is a hidden production input.** A drop in model output speed from 57 to 11 tokens/s produced timeouts, compile failures and at least one flipped result, while the vendor status page stayed green `[DERIVED][MEDIUM]`.

   **Planning consequence:** log tokens/s in every run's evidence bundle, or run-to-run comparisons are confounded `[DERIVED][MEDIUM]`.

4. **Headline pipeline gains are usually unattributed.** UniTranslator's +14 points over SolMover cannot be separated from its model choice `[DERIVED][HIGH]`. This project's own memory records the same failure shape in its Phase 5 replay: "fabric C−B=0, gain over history is the model's" `[CONTEXT-MEMORY]`.

   **Planning consequence:** every pipeline-value claim in Phase 3 needs a fixed-model ablation arm `[DERIVED][HIGH]`.

5. **Exact match is the only admissible success signal.** "Success rate" from convergence loops, model-written tests or similarity scores can reflect a looser check or a larger retry budget `[DERIVED][HIGH]`. Matching decomp is unusual in that its verifier is objective: compiler plus byte-diff `[DERIVED][MEDIUM]`. Partial-progress metrics (matching prefix, first-mismatch offset) let you rank near-misses against stalls `[DERIVED][MEDIUM]`.

6. **AI-only output carries distribution and maintenance cost.** This rests on thin, community-level evidence `[DERIVED][LOW]`: an N64-recomp promotion policy against AI-heavy projects, the GoldenEye port's bugs, and a human-led DK64 fork. Keep humans as the style, legality and review authority `[DERIVED][MEDIUM]`.

---

## 2. Evidence ledger

| # | Claim | Tag | Source basis | Sample / limitation |
|---|---|---|---|---|
| E1 | 74% average match rate. ~½ of matches on attempt 1. ~¼ eventual success after attempt 3 (cap 12). 53/60 identical across 3 runs. 12 always-fail | `[OBSERVED][MEDIUM]` | Mizuchi benchmark post | n=60, 2 projects (Sonic Advance 3 / GBA; Animal Forest / N64), one pipeline, 3 runs |
| E2 | Decompiled vs linked diverge sharply (64.09% / 0.01%; 100% / 62.98%) | `[OBSERVED][MEDIUM]` | Public progress-report listing | Board snapshot; no time series |
| E3 | Denominator uncertainty: Spider-Man estimated 12–16% on ~3,000–4,000 functions | `[OBSERVED][MEDIUM]` | Solo-project checkpoint | Single project |
| E4 | Late-stage depletion: SK2 dropped from the benchmark for having too few easy functions left | `[OBSERVED][MEDIUM]` | Mizuchi post | Author's selection decision, not a measurement |
| E5 | 57→11 tok/s drop → 95 soft timeouts → 59 compile failures → `sub_8085618` flipped; status page green | `[DERIVED][MEDIUM]` | Mizuchi post (the numbers are observed; the causal chain is the author's attribution) | One incident |
| E6 | AI-heavy recomp/port projects lose promotion and contributors and accumulate debt | `[DERIVED][LOW]` | SK2 practitioner + press quoting DK64 Recompiled / ReXGlue devs | Anecdotal, community-reported, secondary press |
| E7 | UniTranslator 61.6% vs SolMover 47.5% on 734 tasks. No fixed-model ablation | `[DERIVED][HIGH]` | Paper contents (the gap is inferred from an absence) | Solidity→Move, not decomp |
| E8 | Loop stops on convergence or attempt cap. Acceptance via compiler + model-generated tests. Self-described as preliminary. MT metrics don't capture quality | `[DERIVED][HIGH]` | Paper + general MT article | Implication for decomp is inferred |
| E9 | Verifier-guided harness: matching-prefix and first-mismatch metrics, commit only on measured improvement, human supervision | `[DERIVED][MEDIUM]` | 2026 harness abstract; arXiv 2609.18706 "Echo" body unreadable | Abstract-level only |
| E10 | This project's KEOS-DTK Phase 5 replay = `VALUE_TEST_FAILS` (fabric C−B=0) | `[CONTEXT-MEMORY]` | `MEMORY.md` index line | Not re-read this session |
| E11 | KEOS-DTK W3: objdiff cross-check of `match.py`, `agree=8/8` | `[CONTEXT-MEMORY]` | Findings bus | 8 subjects. Tells you the two matchers agree, not that either is right on hard cases |

---

## 3. Findings in detail

### 3.1 Attempt economics: the knee at attempt 3

**What was measured.** In E1:
- The pipeline matched 74% of 60 functions on average `[OBSERVED][MEDIUM]`.
- Nearly half of those matches came on the first attempt `[OBSERVED][MEDIUM]`.
- Among functions still unmatched after attempt 3, only about a quarter ever matched within the 12-attempt limit `[OBSERVED][MEDIUM]`.

**Arithmetic on the reported figures** `[DERIVED][MEDIUM]` (rounded, and conditional on the post's "nearly half" and "about one-in-four"):

| Quantity | Approximate value |
|---|---|
| Matches on attempt 1 | ~0.5 × 74% ≈ 35–37% of all functions |
| Cost per match on attempt 1 | ~1 attempt per match within that slice |
| Expected cost per match from the post-attempt-3 pool | up to 9 extra attempts per function ÷ 0.25 success ≈ **~36 attempts per additional match**, and more wall-clock under timeouts |
| Marginal cost ratio, late vs early | roughly one order of magnitude worse |

**Why determinism matters here.**
- 53/60 identical outcomes across three runs `[OBSERVED][MEDIUM]` means re-running the whole pipeline is not a strategy. You mostly buy the same answer again.
- The 12 always-fail functions are a *stable* hard core `[OBSERVED][MEDIUM]`. That is precisely the property that makes them worth labelling and routing, rather than re-sampling.

**Transfer risk to this project** `[HYPOTHESIS]`:
- E1's projects use GBA `agbcc` and N64 IDO. RZTP01 is a Wii title, built by Metrowerks CodeWarrior (MWCC).
- MWCC matching is widely experienced as dominated by register-allocation and scheduling permutations. Those are the failures LLM retries are worst at and `decomp-permuter`-style search is best at.
- So the knee may sit **earlier** on this target, and the hard core may be **larger**. This is unmeasured. Phase 3 should measure its own knee rather than import 3.

### 3.2 Metric integrity: which percentage, and over what

**What was observed.**
- Boards show "decompiled" and "linked" diverging by up to ~64 points `[OBSERVED][MEDIUM]`.
- A project could only bound its denominator to ±~15% `[OBSERVED][MEDIUM]`.
- A benchmark author abandoned a late-stage project for a shortage of easy functions `[OBSERVED][MEDIUM]`.

**Consequences.**
- A high "decompiled" figure can hide most of the remaining cost `[DERIVED][MEDIUM]`.
- Progress rate is non-stationary: early velocity overpredicts late velocity, because the queue is implicitly sorted easiest-first `[DERIVED][MEDIUM]`.

**For a DTK/objdiff pipeline** `[HYPOTHESIS]`:
- The natural metric pair is:
  - (a) *code bytes matched*, per objdiff;
  - (b) *units fully linked* (the object replaces the original in the link and the DOL hash still verifies).
- The denominator should be pinned from the split configuration, as a hashed artifact, not recomputed ad hoc.
- A phase goal written as "N% decompiled" is un-auditable under the project's own "a claim names the plane that observed it" doctrine.

### 3.3 Vendor throughput as an uncontrolled variable

**What was reported.**
- Output speed fell fivefold (57→11 tok/s) with the vendor status page green.
- The pipeline then logged 95 soft timeouts and 59 failed compiles, and one function (`sub_8085618`) flipped from matched to unmatched.
- The dataset and environment were unchanged.
- All of this is `[DERIVED][MEDIUM]`: the counts are reported, and the causal chain is the author's attribution.

**Consequences** `[DERIVED][MEDIUM]`:
- Any throughput or productivity comparison of AI-assisted runs is confounded unless vendor speed is recorded beside it.
- A soft timeout silently converts "the vendor was slow" into "the function did not match". That is an unmeasured outcome reported as a negative one. It is the "absent is not zero" defect class, applied to attempts.

**This project already has an analogue** `[CONTEXT-MEMORY]`: memory says KEOS runs local-first on Qwen3-Coder-30B on GEX44. Local inference removes vendor-side throttling but adds host-side contention. The GEX44 slot is shared with KEOS-Autopilot.

The confound therefore persists and changes owner. Record tokens/s, and GPU/slot occupancy, per attempt `[HYPOTHESIS]`.

### 3.4 Attribution: pipeline value vs model value

**The UniTranslator case.**
- It reports 61.6% vs 47.5% on 734 tasks `[DERIVED][HIGH]`.
- It tested a pool of more than a dozen models `[DERIVED][HIGH]`.
- It publishes no fixed-model with/without-pipeline comparison `[DERIVED][HIGH]`.
- The +14 points could therefore be entirely model selection `[DERIVED][HIGH]`.

**The same shape in this project.** Memory records KEOS-DTK Phase 5 as `VALUE_TEST_FAILS` with "fabric C−B=0, gain over history is the model's" `[CONTEXT-MEMORY]`.

If that record is accurate, the project has already measured, on its own subject, the exact failure the UniTranslator gap only suggests: the orchestration layer ("fabric") added nothing over the model alone `[DERIVED][MEDIUM]`.

**This is the most planning-relevant finding in the brief.** Any Phase 3 plan that proposes building further on the fabric has to answer that result first, not route around it.

**Design implication** `[DERIVED][HIGH]`: every Phase 3 claim of the form "component X improves match rate" needs three arms, predeclared in a committed file before the first counted run:

| Arm | Model | Pipeline component | Purpose |
|---|---|---|---|
| A | fixed | absent | Baseline |
| B | fixed | present | Isolates the component |
| C | varied | present | Isolates the model |

### 3.5 Acceptance-check integrity

**How the loop decides success.** UniTranslator's loop ends on convergence or an attempt cap. It accepts outputs via compiler feedback and model-generated tests. It self-reports hallucination and language-dependent variance `[DERIVED][HIGH]`. The MT literature adds that no automatic similarity score captures quality `[DERIVED][HIGH]`.

**Consequence.** A reported gain can reflect a looser acceptance check or a larger retry budget rather than more correct output `[DERIVED][HIGH]`. For matching decomp the only proof is an exact match against the original binary `[DERIVED][HIGH]`.

**Existing coverage in this project** `[CONTEXT-MEMORY]`: W3's objdiff cross-check of `match.py` (`agree=8/8`) is the right *kind* of instrument, with two independent matchers compared. But:

- **Eight subjects is small.** An agreement check is a positive control only if the set contains cases where one matcher *should* disagree: a known one-instruction diff, a relocation-only diff, a data-section diff. Otherwise 8/8 is equally consistent with "both matchers are blind to the same class" `[HYPOTHESIS]`.
- **Recommended.** Before Phase 3 counts any match, extend the cross-check with deliberately perturbed objects that must come back `MISMATCH` `[HYPOTHESIS]`.

### 3.6 Verifier-guided partial progress

**The approach.** A 2026 harness design records the matching prefix length and the first-mismatch location. It gates commits on measured verifier improvement, and keeps humans enforcing style, legality and review `[DERIVED][MEDIUM]`. The "Echo" paper (arXiv 2609.18706) signals active learning-based matching research, but its body was unreadable, so nothing substantive is drawn from it `[DERIVED][MEDIUM]`.

**Why it helps.**
- It turns a binary matched/unmatched board into a gradient `[DERIVED][MEDIUM]`.
- A function at 97% prefix match with its first mismatch in the epilogue is a different investment from one at 40% with its first mismatch at instruction 3 `[DERIVED][MEDIUM]`.

**One caveat** `[HYPOTHESIS]`: prefix-match is a noisy proxy under MWCC. A single register-allocation change early in a function can shift every later instruction while the function is "nearly right". The first-mismatch metric should be paired with an alignment-aware diff score (objdiff already computes one), or the priority queue will misrank register-swap near-misses as stalls.

### 3.7 AI-only output as a liability

**The evidence** `[DERIVED][LOW]`:
- An SK2 practitioner says agent-only "vibe coding" is "a long way" from viable for matching decomp.
- Press reporting quotes DK64 Recompiled and ReXGlue developers.
- The N64 recomp community reportedly declined to promote AI-heavy projects.
- The GoldenEye port reportedly shipped near-unplayable.
- A human-led DK64 fork was started over expected unmaintainability.

**Why it is thin.** This is secondary, community-reported and anecdotal. Treat it as a directional signal, not a measurement.

**Relevance to RZTP01** `[HYPOTHESIS]`:
- A matching decomp is self-verifying at the byte level, which a behavioural port is not. The *correctness* risk is therefore much lower than for GoldenEye-style recompilation.
- The *maintainability* and *style* risk is not reduced by byte-matching: matched code can still be unreadable.
- Memory also notes the `wsr-reconstruction` repo is private and the parent repo is unpublished `[CONTEXT-MEMORY]`. The community-promotion cost is therefore currently moot. It becomes live only if publication is ever intended.

---

## 4. Implications for the Phase 3 plan

Everything in this section is a recommendation, not a verified design.

### 4.1 Success criteria to write into the phase

Each criterion is `[DERIVED][MEDIUM]` unless marked otherwise.

1. **Metric named and denominator pinned.** Report "code bytes matched (objdiff)" and "units linked (DOL hash verified)" separately. Take the denominator from a hashed split-config artifact.
2. **Exact match is the only success signal.** No model-judged or test-judged success counts toward progress `[DERIVED][HIGH]`.
3. **Every run's evidence bundle carries its conditions.** Model id and version, tokens/s, timeout count, slot/GPU occupancy and attempt cap. A run missing any field is `UNJUDGED`.
4. **Any "component adds value" claim is ablated.** It runs the fixed-model A/B arms from §3.4, with thresholds predeclared before the first counted run `[DERIVED][HIGH]`.

### 4.2 Recommended decomposition (tracer-first, per the skill's default)

| Order | Slice | Why here | Exit gate |
|---|---|---|---|
| T0 (tracer) | One function, end to end: select → LLM attempt → objdiff verdict → cross-check with `match.py` → evidence bundle → board update | Proves the whole chain before scaling | Bundle currency gate passes on a known-good match **and** refuses a perturbed one |
| 1 | Measure *this target's* attempt knee: ~30–60 functions, cap 12, record the per-attempt success curve | E1's knee of 3 is from GBA/N64, not MWCC `[HYPOTHESIS]` | Curve plotted with a confidence band. Knee chosen from data, predeclared rule |
| 2 | Fixed-model ablation of the fabric vs bare model | Directly answers the Phase 5 `VALUE_TEST_FAILS` `[CONTEXT-MEMORY]` | Predeclared decision table. If C−B≈0 again, **retire the fabric from the hot loop** |
| 3 | Residue router: functions past the knee go to a `decomp-permuter` queue (register/scheduling near-misses) or a human queue (structural misses), ranked by partial-progress score | Converts the stable hard core into labelled work `[DERIVED][MEDIUM]` | Every unmatched function carries a route and a score. None is "just unmatched" |
| 4 | Board: decompiled vs linked vs partial-progress histogram | Prevents headline-percentage misreads `[DERIVED][MEDIUM]` | Board renders both metrics. Late-stage velocity forecast labelled as a projection |

**One-way-door check.** Only slice 2's possible outcome, retiring the fabric, is plausibly `costly` or `one-way`: it may strand prior investment and change what the KEOS autopilot dispatches. It should earn a `checkpoint:decision` unless the run uses `--no-reversibility-gates` `[HYPOTHESIS]`.

### 4.3 Ideas outside the default path

- **Put the permuter before the LLM for near-misses** `[HYPOTHESIS]`. For MWCC register-swap diffs, randomized source permutation searches exactly the space where LLM retries are ineffective. Use the first-mismatch classifier to route: register/scheduling diff → permuter; control-flow or type diff → LLM or human.
- **Pay in attempts, not calls** `[DERIVED][MEDIUM]`. Budget per function as attempts × tokens, with the knee as the cap. That turns the E1 curve directly into a spend ceiling and a human-hours forecast.
- **Treat the hard core as the evaluation corpus** `[HYPOTHESIS]`. The always-fail set is stable, so it is a natural held-out benchmark for any future pipeline change. That only works if it is partitioned and frozen *before* any model is prompted with, or fine-tuned on, those functions' eventual human solutions. Per the project's evaluation-corpus doctrine, this ordering cannot be fixed after the fact.
- **Forecast late-stage velocity from the partial-progress distribution, not from the historical rate** `[HYPOTHESIS]`. The easy-first depletion effect (E4) makes linear extrapolation systematically optimistic.

---

## 5. Where the evidence is thin

| Gap | Why it matters | How Phase 3 could close it |
|---|---|---|
| Only one benchmark (n=60, 2 projects, non-Wii compilers) underlies every attempt-economics number | The knee, the ¼ tail and the determinism figure may not transfer to MWCC | Slice 1 measures them on RZTP01 |
| The "Echo" paper was unreadable; the harness evidence is abstract-level | Partial-progress metric design is under-specified by sources | Rely on objdiff's own scoring; validate against a hand-labelled near-miss set |
| AI-liability evidence is anecdotal/secondary `[LOW]` | Could overstate the risk | Low priority while the repo is private |
| Phase 5 `VALUE_TEST_FAILS` and W3 `agree=8/8` are memory/bus entries, not re-read this turn | The strongest local finding rests on an unverified pointer | Read the Phase 5 verdict artifact and W3 receipt before the planner runs |
| No source addresses LLM matching on PowerPC/MWCC specifically | The central transfer assumption is unsupported | Only local measurement closes it |

---

## 6. Next concrete actions

1. **Run the actual workflow** so this becomes a `RESEARCH.md` and `PLAN.md` with its gates exercised: `/gsd-plan-phase 3 --ws decomp`. That resolves the phase against `ROADMAP.md`, runs the researcher, planner and checker, and applies the verification loop.
2. **Verify the two memory-sourced anchors first.** Read the Phase 5 `VALUE_TEST_FAILS` artifact and the W3 objdiff cross-check receipt. If the Phase 5 result holds, slice 2 above is not optional.
3. **Predeclare the slice-1 and slice-2 decision tables** in a committed file before the first counted run.

Should Phase 3 be scoped to *decide the fabric's fate* (slices T0–2), or do you already consider the Phase 5 verdict final and want Phase 3 planned around a bare-model plus permuter plus human-queue factory?

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [0] afirma: An AI-assisted matching-decompilation pipeline matched 74% of 60 benchmark functions, with highly repeatable outcomes, so AI should do the bulk of matching under a per-function spend cap and humans should take the stable hard core. · Fuente [3] afirma: A Snowboard Kids 2 practitioner says purely agent-driven work is still 'a long way' from viable for matching decompilation, and heavily AI-reliant decompilation or port code should be treated as a maintenance and distribution liability rather than a shortcut.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: The two most likely differ on three things, and the operator should check each before choosing a posture. First, [0] measured a compiler-verified, retry-capped pipeline on a curated 60-function sample. Second, that sample deliberately excluded the late-stage SK2 project for having too few easy functions left, as [1] notes. Third, [3]'s strongest evidence (GoldenEye, DK64 Recompiled) concerns ports and recompilations, not byte-matched functions. If the operator's situation is exact-match, verifier-gated function work on a project that still has easy functions, [0] applies; if it is late-stage decompilation, or AI-authored code without an exact-match check, [3] applies; these sources cannot say which applies to a whole project end to end.

## Sources

- <https://gambiconf.substack.com/p/can-llms-really-do-matching-decompilation>
- <https://decomp.dev/projects>
- <https://decomp.space/>
- <https://readonlymemo.com/decompilation-projects-and-n64-recompiled-list/>
- <https://krystalgamer.github.io/spidey-decomp-status-july/>
- <https://blog.chrislewis.au/using-coding-agents-to-decompile-nintendo-64-games/>
- <https://elyanlabs.ai/ai-on-vintage-computers.html>
- <https://www.focusgalaxy.com/en/ai-vs-human-coded-battleground-in-retro-game-porting>
- <https://arxiv.org/html/2503.11237>
- <https://www2.eecs.berkeley.edu/Pubs/TechRpts/2025/Archive/EECS-2025-174.pdf>
- <https://www.geeksforgeeks.org/nlp/machine-translation-of-languages-in-artificial-intelligence/>
- <https://arxiv.org/pdf/2609.18706>
- <https://decomp-academy.dev/courses/n64-c/lesson/foundations-what-is-matching>
- <https://decomp-academy.dev/courses/gba/lesson/gba-foundations-what-is-matching>
- <https://icml.cc/virtual/2026/82758>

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
Phase number: 3 --ws decomp (optional — when omitted, the orchestrating workflow reads ROADMAP.md and selects the next unplanned phase; `gsd-tools.cjs` itself has no auto-detect feature and requires an explicit phase number)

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
  - markdown: bs4-strip, readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 901.0 s
- **Errors during run:** 11
- **Started at:** 2026-09-30T04:23:50Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 9 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, EVIDENCE, MECHANISM, TRANSFERABILITY)  — SHORTFALL: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (TRANSFERABILITY) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, COUNTEREXAMPLE; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** B_ACADEMIC×4, C_PRACTITIONER×1, UNKNOWN×19 · 0 question(s) refused as vendor-only · 0 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 2, DERIVED 5 · 2 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families B_ACADEMIC, UNKNOWN — _What match rates and per-function throughput have public projects actually reported when r_
- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _Do game decompilation projects publish a week-by-week or per-contributor history of how ma_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _Why do some functions refuse to compile back into identical bytes even when their logic ha_
- `UNCLASSIFIED` / LOW [TRANSFERABILITY] — 3 source(s), families UNKNOWN — _Do the difficulty patterns seen when AI tools or people match functions on older compilers_
- `THIN` / HIGH [BOUNDARY] — 3 source(s), families B_ACADEMIC, UNKNOWN — _When does automated or model-assisted translation of machine code back into source stop ad_
- `THIN` / MEDIUM [MECHANISM] — 4 source(s), families B_ACADEMIC, UNKNOWN — _Why do some functions in a matching decompilation project stay unmatched no matter how man_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `fetch_page 'https://stackoverflow.com/questions/8927558/why-is-the-binar...': page-fetch: https://stackoverflow.com/questions/8927558/why-is-the-binary-output-not-equal-when-compiling-again: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (TRANSFERABILITY) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, COUNTEREXAMPLE`
- `fetch_page 'https://www.weaving.news/news/019c6835-45a8-7d14-ac61-8cd648...': page-fetch: https://www.weaving.news/news/019c6835-45a8-7d14-ac61-8cd6488e75ee: HTTP Error 429: Too Many Requests`
- `fetch_page 'https://itnext.io/reverse-engineering-a-gameboy-advance-game...': page-fetch: https://itnext.io/reverse-engineering-a-gameboy-advance-game-complete-guide-c2fca11f9e59: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S095058492...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0950584925001247: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S0167739X2...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0167739X26002335: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://deepwiki.com/zeldaret/oot3d/6.2-progress-tracking-an...': page-fetch: https://deepwiki.com/zeldaret/oot3d/6.2-progress-tracking-and-assembly-diffing: HTTP Error 429: Too Many Requests`

</details>
