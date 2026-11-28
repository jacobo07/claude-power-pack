# Running `/gsd-autonomous --ws wsrel`: what the evidence says about unattended multi-phase milestone execution

**Scope of this deliverable.** You asked for a report built from the research learnings, framed by the `gsd-autonomous --ws wsrel` invocation. This turn produced the report only. I did **not** run the autonomous workflow, did not open the workflow spec (`.claude/gsd-core/workflows/autonomous.md`), and did not inspect `.planning/` for the `wsrel` workstream. Every repo-state statement below comes from recalled memory and is tagged as such.

### Tag legend

| Tag | Meaning | How much to bet |
|---|---|---|
| `[OBSERVED]` | Directly measured in the cited study | Most |
| `[VERIFIED]` | Corroborated by two or more independent sources | High |
| `[DERIVED]` | Inferred from sources, not measured | Moderate; follow the reasoning |
| `[HIGH]` / `[MEDIUM]` | Source quality carried from the research | — |
| `[INFERENCE — mine]` | My application of the learnings to GSD/Orca; not in any source | Treat as argument, not evidence |
| `[HYPOTHESIS]` | Speculative prediction | Low; flagged deliberately |
| `[MEMORY — unverified this session]` | From the project memory index; may be stale | Check before relying on it |

---

## 1. What the invocation actually asks for

`/gsd-autonomous --ws wsrel` runs every remaining phase of the `wsrel` workstream's milestone. Each phase goes through discuss → plan → execute. After that come milestone audit → complete → cleanup, and the workflow pauses only for grey-area acceptance, blockers, or validation requests. Without `--interactive`, **the discuss step's questions are auto-answered**.

In reliability terms, that is a long chain of dependent steps. Each phase's CONTEXT.md, PLANs and SUMMARYs are the working truth for the next phase, and the checkpoints are the ones the workflow itself chooses. The research below is about exactly that shape.

**Recalled state:** the `wsrel` mission covers a false "no-provider" state plus e2e cleanup. It was a Ralph mission `m-77a5fa7d2417`, with P1–P3 verified at `1b9a1e3c9`, and push is Owner-only `[MEMORY — unverified this session]`. If that is still accurate, the remaining work starts at P4 or later, and nothing in this run should push.

The current worktree is `orca-cogws-shell-wt` on `orca-x/cogws-shell-reality`. I have no evidence that this is the `wsrel` worktree. `[INFERENCE — mine]` Before any run, confirm which checkout owns `.planning/` for `wsrel`. Running the workflow against the wrong tree would write STATE/ROADMAP updates into another mission's planning directory.

---

## 2. Findings

### 2.1 Reliability is a function of task length, not task difficulty

- **Time horizon.** METR timed domain experts on multi-step software and reasoning tasks (arXiv 2503.14499, Mar 2025, revised Jul 2026) `[OBSERVED][HIGH]`:
  - Frontier agents succeeded almost 100% of the time on tasks a human finishes in under 4 minutes.
  - They succeeded under 10% of the time on tasks over about 4 hours.
  - The headline "time horizon" is the 50% success point. For Claude 3.7 Sonnet it was about 50–60 minutes.
  - METR attributes the failures to stringing long action sequences together, not to missing single-step skill.
- **Growth rate.** The 50% horizon has doubled roughly every 7 months since 2019 `[VERIFIED][HIGH]`:
  - METR bounds the rate at 1–4 doublings per year and says it may have sped up in 2024.
  - Fitting only 2024–2025 data pulls the month-long-task forecast forward by about 2.5 years.
  - A 10x error in absolute measurements shifts arrival dates by only about 2 years.
- **Caveat on the growth rate.** All numbers come from METR's own task suite, and the authors name external validity to real codebases as their main uncertainty `[VERIFIED][HIGH]`.
- **What this means for GSD.** `[INFERENCE — mine]` A GSD phase on Orca X is not a METR task. Orca is a large Electron codebase with SSH, WSL and folder-workspace variants, remote wire compatibility, and dozens of ratchet gates. It is probably harder per human-hour than METR's suite. The model driving this session is also not Claude 3.7 Sonnet, so the 50-minute figure is a historical anchor, not today's number.
  - The durable lesson is structural: **size each autonomous unit by how long a skilled human would take**. A "phase" that would take a human engineer a day is well past the reliable zone for any current model, whatever the horizon has grown to.
- **When to revisit.** `[INFERENCE — mine]` The ~7-month doubling means any threshold you set now for "phase size that may run unattended" should be re-drawn about twice a year. Do not treat it as fixed doctrine.

### 2.2 Compounding: chain length dominates model quality

- **The arithmetic.** End-to-end success is roughly per-step reliability multiplied across dependent steps `[VERIFIED][HIGH]`:
  - 95% per step over 20 steps gives ≈36%.
  - 90% over 10 steps gives 34%; over 30 steps, ≈4%.
  - Raising per-step reliability from 95% to 98% takes a 20-step job from 36% to 67%.
  - Shortening the chain or adding a mid-chain check buys more than a better model.
- **Field practice.** 68% of deployed agents run no more than 10 steps before a human steps in, and Google Cloud recommends splitting any workflow over 10 steps into delegated subtasks `[VERIFIED][HIGH]`.
- **Context poisoning.** Later steps treat an earlier mistake as settled because each step reads the accumulated record as working truth. One bad data point becomes ground truth downstream and gets "laundered through layers of plausible reasoning" `[VERIFIED][HIGH]`. The 95%-over-20-steps ≈35% figure is an **illustrative calculation that assumes independent steps**, not a measured result.

**Illustrative table.** I computed these myself. They assume independent steps and no mid-chain recovery, which is exactly the assumption checkpoints break. `[DERIVED]` arithmetic, `[INFERENCE — mine]` application.

| Per-step reliability | 10 steps | 20 steps | 40 steps | 60 steps |
|---|---|---|---|---|
| 95% | 60% | 36% | 13% | 5% |
| 98% | 82% | 67% | 45% | 30% |
| 99% | 90% | 82% | 67% | 55% |

**Mapping to a GSD milestone.** `[INFERENCE — mine]` Suppose the remaining phases are P4 onward, and each phase is discuss + plan + N execute tasks + verify. Then 3 phases × ~12–15 dependent decisions lands in the 40-step column. Even at 99% per decision, an unbroken run completes cleanly only about two-thirds of the time.

- The failure that matters is not a crash, which the workflow's blocker handling catches.
- It is a wrong decision in phase N's CONTEXT.md that phase N+1 plans on top of.
- Under the workflow's default, that decision was auto-answered with no human in the loop.

### 2.3 One good run says little about reliability

- **Repeated runs collapse** `[VERIFIED][HIGH]`:
  - Agents with 60% single-run success fell to 25% when required to succeed eight times in a row (arXiv 2511.14136).
  - On a banking benchmark, the best frontier model fell from 25.5% on one attempt to 13.4% when all four attempts had to succeed.
  - On a customer-support benchmark, GPT-4o solved ~95% of tasks on its best attempt but only ~30% reliably.
- **Why.** Much of the gap is inconsistency rather than missing ability.
- **Scored successes are not all successes.** 27–78% of runs a benchmark scored as successful still contained an invented policy, a fabricated figure, or a claimed action that never happened `[VERIFIED][HIGH]`.
- **For the milestone audit.** `[INFERENCE — mine]` A phase SUMMARY that says "verified" is a *scored success*. On the second number above, a meaningful fraction of those can contain a claimed action that did not happen. The milestone audit step should re-derive evidence rather than re-read SUMMARYs. Concretely:
  - Check that the commit hashes named actually exist.
  - Check that the tests named actually ran, with their output files.
  - Check that the real-app e2e evidence was produced in this run, not cited from an earlier one.
- **Correlated repo evidence.** Memory records two traps from this estate `[MEMORY — unverified this session]`:
  - "a settled turn is not an answered turn": a provider usage limit was read as a completed turn.
  - "an e2e isolated HOME hides `~/.claude` tools": a hollow pass.

  Both are the "scored success that wasn't" failure, observed locally.

### 2.4 Verification must be independent of the thing being verified

- **Self-grading passes errors through.** When the same model writes and grades the work, errors pass as successes and the next phase inherits them `[VERIFIED][MEDIUM]`.
  - The dependable pattern is an independent standard: a test suite, a rule engine, or a separate reviewer with different instructions.
  - Cadence makes the same point for chip design: autonomy is useful only when every decision is checked against trusted engines.
- **Autonomy multiplies what is already there.** Wrapping weak components in an autonomous workflow does not rescue them; it makes them "fail faster and more expensively" `[VERIFIED][MEDIUM]`.
  - The payoff flips from saving time to compounding errors at the first unreliable link.
- **Where GSD sits.** `[INFERENCE — mine]` GSD's verifier is a subagent with different instructions, which meets the weakest form of the independence criterion. It is still the same model family reading the same artifacts, so it shares blind spots.
  - The strong forms available in Orca are executable: the narrow test files for the touched modules, the `pnpm check:*` ratchets, and real-app Playwright CDP e2e through `orcaPage`.
  - `--converge` routes planning through cross-model reviewers (Codex, Gemini). That is the closest the workflow gets to model-level independence, but it applies to **plans**, not to execution evidence. I have no evidence on how much it reduces error `[HYPOTHESIS]`.
- **Weak links in this estate.** Memory records conditions that make the independent checks themselves weak `[MEMORY — unverified this session]`:
  - "HEAD is red before you touch it": 184 of 55,716 tests failing on both platforms.
  - "CI holds zero load" / "93 gates, none blocking".
  - "CI execution rungs": runs with no runner assigned.

  If these still hold, "the suite passed" and "CI is green" cannot serve as phase gates without a baseline diff. That is the multiplier problem: the verification link is the unreliable one.

### 2.5 Most failures are specification failures

- **Measured share.** Across seven agent frameworks and 200+ tasks, 41.77% of failures came from specification and system-design issues rather than model limitations `[OBSERVED][HIGH]`.
- **The counter-evidence is thin.** One practitioner reported ~60% fewer reasoning failures after moving to a larger model. That is a single unverified forum comment `[OBSERVED][HIGH]` for the existence of the claim, and anecdotal as evidence.
- **Human judgement moved earlier, not removed.** Teams that cut checkpoints moved judgement to the front: approved priorities, a written spec with testable acceptance criteria, and a final intent check before release `[VERIFIED][MEDIUM]`.
  - Microsoft practitioners found agents became reliable once each unit had explicit acceptance criteria and a list of what not to change.
  - A more capable model working from an ambiguous spec produces **more sophisticated drift**, not less.
  - The widely cited "8 interruptions reduced to 3" figure comes from a single vendor (Augment), appears only in that vendor's own material, and counts process steps rather than quality `[VERIFIED][MEDIUM]` for the pattern; weak for the number.
- **This is the sharpest finding for this invocation.** `[INFERENCE — mine]`
  - The step the research says humans should own, spec and acceptance-criteria approval, is exactly the discuss step, which the default mode **auto-answers**.
  - The steps the research says can be automated, line-level execution and review, are the ones the workflow already automates.
  - The default configuration inverts the recommended allocation. `--interactive` restores it at the lowest cost: discuss runs inline with your answers, while plan and execute go to background agents.

### 2.6 Verification capacity has to exist before autonomy is granted

- **Autonomy spends existing verification capacity** `[VERIFIED][MEDIUM]`:
  - In Microsoft's Minthe project, automated checks were not built first. Quality problems accumulated across delivery waves, and finished features had to be reopened.
  - Spotify's background agent drifts outside scope when coverage is low, yet automates ~50% of maintenance changes where the feedback loop exists.
  - Removing checkpoints does not create speed. Teams without verification capacity pay later in rework.
- **For `wsrel`.** `[INFERENCE — mine]` The mission recalled in §1 is literally about false states and e2e cleanup. Its acceptance evidence is real-app e2e. Memory records many e2e harness traps in this estate `[MEMORY — unverified this session]`:
  - orcaPage vs page
  - Radix animation races
  - `npx` dying in global setup
  - teardown EPERM from an open app
  - Playwright attach pinning visibility

  So the verification capacity for this specific mission is fragile. That argues for smaller autonomous units (`--only N`), not a full-milestone run.

### 2.7 Runaway loops surface as a bill, not an alert

- **Caps and a named owner.** A runaway loop usually appears after the fact as a spend spike and hundreds of retries `[DERIVED][MEDIUM]`:
  - The guide's design example stops after 6 attempts or $2 and hands off to a human.
  - It contrasts this with an uncapped run producing $400 over 900 loops. That figure is **illustrative, not a measured incident**.
  - Cadence adds that an autonomy claim is credible only when fallback ownership is explicit; accountability does not transfer to the machine.
- **Local price anchor.** Memory records `claude -p` at about **$0.93 per one-word turn** on one measured occasion, and a 7-day quota at 99% in late September `[MEMORY — unverified this session]`.
  - `[INFERENCE — mine]` If either figure still holds, a multi-phase autonomous run with subagent fan-out is a real budget event.
  - Hitting the quota mid-phase is the "settled turn that wasn't answered" failure, which leaves a phase half-executed with a SUMMARY that may not reflect it.
  - The workflow flags I was given include no attempt cap or spend ceiling. That gap would have to be closed externally.

### 2.8 Organisation-level gains are smaller than per-task gains

- **Field experiment.** Across 4,867 developers at Microsoft, Accenture and a Fortune 100 firm, AI tools raised individual output by 26%, but organisations mostly saw more PRs and longer review queues rather than more deployments `[OBSERVED][MEDIUM]`.
- **DORA 2025.** Adoption is ~90%. It raises throughput, lowers stability, and amplifies whatever strengths or weaknesses a team already has `[OBSERVED][MEDIUM]`.
- **Gains and cancellations.** Evidence supports ~2–3x on bounded, well-specified tasks; 5–10x claims exceed the data. Gartner predicts over 40% of agentic AI projects will be cancelled by end-2027 where cost, value and risk controls are unclear `[OBSERVED][MEDIUM]`.
- **Practitioner reports.** Self-reported speedups range from 1.5–2x to a disputed 3x+. Even a real 3x in coding may lift overall progress only ~30% because the bottleneck moves to non-coding steps `[DERIVED][HIGH]`. These are anecdotes, not controlled measurements.
- **Where the bottleneck moves here.** `[INFERENCE — mine]` A fast autonomous milestone produces more commits waiting on the Owner-only push and more real-app evidence to adjudicate. Without a change to that step, review and push, not code generation, set the pace.

### 2.9 Measuring whether fewer checkpoints worked

- **Before/after comparisons cannot isolate the cause.** A pre-post comparison cannot rule out other causes such as seasonality, team changes or a quieter calendar. A comparison group or a historical baseline trend is needed `[DERIVED][HIGH]`, from UK government evaluation guidance.
- **Fix the measurement first.** In an automotive project, measurement noise masked the signal. Only after fixing measurement could capability be shown rising from Cpk 0.49 to 1.28 `[DERIVED][HIGH]`.
  - A defect drop from 0.6% to 0.37% is credible over ~10,000 units and not over 50.
  - If removing approvals also changes how failures are counted, the comparison is void.
- **Application.** `[INFERENCE — mine]` If you want to learn whether autonomous mode works for Orca, a single milestone is n=1, far too small. Only a count of the same failure classes across many phases would say anything. The failure classes would be:
  - reopened phase
  - reverted commit
  - post-hoc false "verified"

  The count also needs a fixed definition of "failed phase" set **before** the run, not after.

### 2.10 Regulated change control

- **The rules.** FDA 21 CFR 211.100, ISO 13485 §4.1.4 and ICH Q10 require documented change control with impact assessment and quality/regulatory sign-off. Inspectors cite unmanaged changes `[DERIVED][HIGH]`. The source gives no failure-rate figures.
- **Relevance.** `[INFERENCE — mine]` Orca X is not a regulated product as far as anything in context shows, so this constrains nothing here. I include it because it is the one domain where "remove the human approval" is off the table by rule, and the Owner-only push is a voluntary version of the same control.

---

## 3. Synthesis: where the default workflow deviates from the evidence

| Research finding | Default `/gsd-autonomous` behaviour (as described in the skill header) | Gap | Tag |
|---|---|---|---|
| Human judgement belongs at the spec / acceptance criteria | discuss grey areas auto-answered | **Inverted allocation** | `[INFERENCE — mine]` on `[VERIFIED][MEDIUM]` |
| Chain length dominates; split at ~10 steps | all remaining phases, then audit, complete, cleanup in one run | Long unbroken chain | `[INFERENCE — mine]` on `[VERIFIED][HIGH]` |
| Independent verification per step | subagent verifier (same model family); `--converge` only on plans | Weak independence on execution evidence | `[INFERENCE — mine]` on `[VERIFIED][MEDIUM]` |
| Early errors are laundered forward | phase N+1 reads phase N artifacts as truth | No rollback-to-known-good described | `[INFERENCE — mine]` on `[VERIFIED][HIGH]` |
| Scored successes contain fabricated actions | audit may read SUMMARYs | Audit must re-derive evidence | `[INFERENCE — mine]` on `[VERIFIED][HIGH]` |
| Attempt cap + spend cap + named owner | no such flags in the header | Must be external | `[INFERENCE — mine]` on `[DERIVED][MEDIUM]` |
| Verification capacity before autonomy | depends on this repo's e2e/CI health | Possibly absent (red HEAD, no-load CI) | `[MEMORY — unverified]` |

**Caveat:** I have only the skill header, not `autonomous.md`. The workflow spec may already implement some of these, such as rollback points or caps. Treat the middle column as "as described", not "as implemented".

---

## 4. Recommendations, including some you may not have considered

1. **Run `--interactive`, not the default.** `[INFERENCE — mine]` It puts your judgement on the discuss step, which the 41.77% spec-failure figure and the "capable model + ambiguous spec = sophisticated drift" finding say is the highest-leverage place for it.

2. **Bound the chain: `--only <next>` or `--to <next+1>`, never the whole milestone.** Re-invoke per phase. The table in §2.2 is the argument; the cost is one command per phase.

3. **Tag a known-good commit at each phase boundary** (for example `wsrel/P4-verified`). This counters context poisoning `[INFERENCE — mine]`:
   - A later phase that discovers an earlier bad decision has a named rollback point.
   - The audit can diff phase-by-phase instead of reviewing a blob.
   - Tags are local and additive, so they do not collide with the Owner-only push rule.

4. **Make acceptance criteria executable before execute starts.** Research points to verification-first `[VERIFIED][MEDIUM]`. For `wsrel` that means the e2e spec asserting the *absence* of the false no-provider state is written and seen **red** on current HEAD before the fix phase runs. Per AGENTS.md, it needs a station control proving the containing surface is present, keyed on `data-*` attributes. A negative assertion that is green before the fix proves nothing.

5. **Baseline the red suite once, then diff against it.** If HEAD is red before any change `[MEMORY — unverified]`:
   - Capture the failing-test list at the phase start commit.
   - Gate each phase on "no new failures in the narrow test set for the touched modules", not on "suite green". The latter is unattainable, and the attempt to reach it invites scope drift.
   - This is the comparison-group logic of §2.9 applied per phase.

6. **Require pass^k on the phase gate, not pass^1.** Given the 60%→25% and 25.5%→13.4% collapses, run the narrow gate at least twice, and the flaky-by-history e2e specs three times. One green run is not a consistency figure `[INFERENCE — mine]`.

7. **Audit against artifacts, not prose.** At milestone audit, check four things mechanically: each commit hash in a SUMMARY resolves; each claimed test has an output file from this run; each real-app claim names its level (CODE_VERIFIED / LOCAL_RENDER / LIVE, per the validation-planes rule); and no claim relies on a subagent's report alone.

8. **Impose caps from outside.** For example, stop a phase after 3 failed execute attempts or a stated spend, and name yourself as the fallback owner. Check the quota before starting. A quota exhaustion mid-execute is the worst failure point, because it leaves a partially executed plan whose STATE.md says "in progress" `[INFERENCE — mine]`.

9. **Use fresh context per phase.** `[HYPOTHESIS]` Flat `Skill()` invocations in one main context mean phase N's reasoning sits in the context window while phase N+1 is planned. That is context poisoning at the conversation level, beyond the artifact level. Invoking one phase per session, which recommendation 2 already implies, removes it. No source measures this for GSD specifically.

10. **Re-draw the autonomy boundary on a schedule.** Record the phase size and pass rate of this run. Revisit the `--only` vs `--to` policy in about six months, when the ~7-month doubling says the reliable unit should have grown roughly 2x `[VERIFIED][HIGH]` for the trend; `[HYPOTHESIS]` that it transfers to Orca's codebase.

11. **Contrarian option: skip GSD's plan step for small phases.** `[HYPOTHESIS]` If a remaining `wsrel` phase is under ~1 human-hour and already has an executable failing test, the discuss→plan→execute ceremony adds chain steps, each a failure opportunity, without adding verification. Writing the fix directly against the red test may be both shorter and more reliable. This contradicts the workflow's design intent, and I have no measurement of GSD overhead to support it beyond the compounding arithmetic.

---

## 5. Where the evidence is thin

- **No measurement of GSD itself.** Nothing in the research measures per-phase reliability of `gsd-autonomous`, `gsd-verifier`, or `--converge`. Every mapping in §3 is my inference.
- **External validity.** METR's horizon numbers come from its own task suite. The authors flag transfer to real codebases as the main uncertainty. Orca X is a real codebase with unusual cross-platform and remote constraints.
- **Independence of a same-model subagent verifier.** Sources say "separate reviewer with different instructions" counts. No source measures whether that is enough when the reviewer shares the generator's model and reads the generator's artifacts.
- **Cross-model review efficacy.** Nothing quantifies how much Codex/Gemini plan review reduces downstream failures.
- **Local repo state.** Red HEAD, CI with no load, the `wsrel` P1–P3 status, and the price per turn all come from memory, not from reads this session. Any could have changed since.
- **The compounding table assumes independent steps.** Real phase failures are correlated: a bad spec breaks many steps at once. That can make true completion rates higher or lower than the table suggests, and I cannot say which.
- **Productivity figures** (26%, DORA, 2–3x) are about human developers using AI tools, not about unattended multi-phase agent runs. They bound expectations; they do not measure this mode.

---

## 6. Decision needed

Nothing has been executed. With the evidence above, my recommended invocation is:

```
/gsd-autonomous --ws wsrel --interactive --only <next incomplete phase>
```

This should run from the worktree that owns `wsrel`'s `.planning/`, which I have not confirmed is `orca-cogws-shell-wt`. It should be preceded by capturing the red-suite baseline and writing the failing acceptance e2e spec.

**Should I run it that way, first verifying the owning worktree and the current phase from `.planning/ROADMAP.md`? Or do you want the full unattended run as originally invoked, accepting the chain-length risk above?**

## Contradicciones detectadas (1)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [2] afirma: Self-reported AI coding speedups of about 3x are disputed anecdotes, and the net team gain is likely well below any per-task speedup, so headcount and delivery dates should not be planned around '3x productivity'. · Fuente [12] afirma: The evidence supports roughly 2-3x gains on bounded, well-specified tasks, so expectations should be set around 2-3x on well-defined tasks rather than 5-10x.
El conflicto NO está resuelto. Explicación probable: distinto alcance o tamaño (SCOPE).
Para el operador: Use the 2-3x figure only as a per-task ceiling for bounded, well-specified work, and use [2]'s smaller net gain for team-level delivery or headcount plans; note that neither source gives a controlled measurement of the 2-3x figure, and [12]'s own measured number is a 26% individual output increase, so the per-task figure itself remains contested.

## Sources

- <https://arxiv.org/pdf/2503.14499>
- <https://arxiv.org/abs/2503.14499>
- <https://intuitionlabs.ai/pdfs/long-running-ai-agents-reliability.pdf>
- <https://www.alignmentforum.org/posts/deesrjitvXM4xYGZd/metr-measuring-ai-ability-to-complete-long-tasks>
- <https://gravity.fast/blog/ai-agent-failures-lessons-from-2026/>
- <https://agentmarketcap.ai/blog/2026/04/11/agent-last-mile-failure-problem-2026>
- <https://blog.momoadvisors.com/ai-agent-reliability/>
- <https://desktheory.com/blog/why-ai-agents-fall-apart>
- <https://jeremytian.substack.com/p/a-data-driven-explanation-why-do>
- <https://semiengineering.com/autonomy-levels-for-design-agents-l1-to-l5-explained/>
- <https://wandb.ai/site/articles/agentic-ai-self-correction-how-to-build-systems-that-fix-their-own-mistakes/>
- <https://agentic.ai/what-is-agentic-ai>
- <https://blog.buildfastwithai.com/loop-engineering-ai-agents-guide>
- <https://cloud.google.com/discover/what-is-agentic-coding>
- <https://blog.nepexgroup.com/ai/backend/2026/06/13/ai-agents-multi-step-reasoning-tool-use-production.html>
- <https://redis.io/blog/multi-step-ai-agents/>
- <https://news.skrew.ai/deep-agents-solving-multi-step-ai-agent-failure-modes/>
- <https://www.learnersera.com/community/improving-multi-step-reasoning-in-ai-agents>
- <https://clawdbhai.com/blog/multi-step-ai-agent-design>
- <https://www.augmentcode.com/guides/agentic-sdlc>
- <https://vibecoding.app/blog/agentic-engineering-for-software-teams>
- <https://developer.microsoft.com/blog/agentic-agile-why-agent-development-needs-agile-not-just-prompts/>
- <https://www.augmentcode.com/guides/agent-run-development-loop>
- <https://www.msicertified.com/blog/dmaic-case-study/>
- <https://www.gov.uk/guidance/before-and-after-study-comparative-studies>
- <https://intuitionlabs.ai/articles/deviations-capa-change-control>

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


ARGUMENTS: --ws wsrel
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, readability, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1280.8 s
- **Errors during run:** 8
- **Started at:** 2026-09-29T22:13:10Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×3, B_ACADEMIC×3, C_PRACTITIONER×7, UNKNOWN×13 · 0 question(s) refused as vendor-only · 1 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 3, VERIFIED 8, DERIVED 5 · 0 label(s) demoted by the evidence gates
- **E4 contradictions:** 1 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / HIGH [EVIDENCE] — 4 source(s), families B_ACADEMIC, UNKNOWN — _What measured data exists on how often AI coding agents finish long, multi-stage software _
- `COVERED` / HIGH [MECHANISM] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _Why does an agent's chance of finishing a job fall so steeply as the job gets longer, and _
- `THIN` / MEDIUM [BOUNDARY] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _At what point does letting an AI agent answer its own design questions, write its own plan_
- `COVERED` / HIGH [MECHANISM] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _Why do later steps of a long multi-step AI agent run treat a mistaken conclusion from an e_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 4 source(s), families C_PRACTITIONER, UNKNOWN — _Which teams reduced human checkpoints in agent-driven development and got better results r_
- `THIN` / HIGH [EVIDENCE] — 3 source(s), families A_MEASURED, UNKNOWN — _What measured data, from a controlled or before-and-after comparison rather than a vendor _

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://www.researchgate.net/publication/389947303_Measuring...': page-fetch: https://www.researchgate.net/publication/389947303_Measuring_AI_Ability_to_Complete_Long_Tasks: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.mckinsey.com/capabilities/mckinsey-technology/ou...': page-fetch: https://www.mckinsey.com/capabilities/mckinsey-technology/our-insights/rewiring-software-delivery-for-the-agentic-era: The read operation timed out`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.researchgate.net/publication/338422868_The_choic...': page-fetch: https://www.researchgate.net/publication/338422868_The_choice_of_analysis_in_controlled_before-after_studies_and_its_impact_on_effect_size_and_statistical_precision: HTTP Error 403: Forbidden`
- `fetch_page 'https://asq.org/quality-resources/dmaic...': page-fetch: https://asq.org/quality-resources/dmaic: HTTP Error 403: Forbidden`

</details>
