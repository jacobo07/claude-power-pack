# The Plan-Then-Check Loop Under Evidence: A Research Report for `/gsd-plan-phase 7 --ws dws --auto`

## 0. What this report is, and what it is not

- **This is a research synthesis. It is not a phase plan.** I did not run the `plan-phase` workflow in this turn. No `RESEARCH.md`, `PLAN.md` or checker verdict for phase 7 of the `dws` workstream exists as a result of it. I also did not read the phase 7 roadmap entry, so nothing below is specific to what phase 7 contains.
- **The research answers a narrower, more useful question: how much the pieces of this workflow are actually worth.** The workflow runs research, then a planner, then a plan-checker loop until it passes or hits a maximum number of iterations. It leads with a tracer slice by default, puts human checkpoints on one-way-door decisions, and runs unattended under `--auto`. Each piece is a bet, and the learnings let us price some of them.
- **How to read the tags.** Every claim carries the tag its learning arrived with: `[EPISTEMIC][SOURCE-QUALITY]`. Where I add inference of my own, it is marked **[MY INFERENCE]**. Where I connect a finding to this repo using auto-memory, it is marked **[FROM MEMORY, UNVERIFIED THIS TURN]**, because memory reflects what was true when it was written.
- **The overall shape of the evidence.**
  - It is strongest on what surrounds planning: environment readiness, complexity debt after agent adoption, and how the DORA metrics now diverge.
  - It is weakest on planning itself. Nothing in the corpus measures a plan-then-independent-review step directly. That is the headline gap, and the rest of the report is built around it.

---

## 1. Evidence map

| # | Claim (compressed) | Tag | Relevance to plan-phase |
|---|---|---|---|
| 1 | Nothing measures plan→independent review. Span correlations: stewardship −39% review cycles/pt; prompt clarity −27.2% cost/pt | [OBSERVED][HIGH] | Whether the checker loop earns its cost |
| 2 | CMU matched study: agent-first repos +36% commits and +77% lines; warnings +18%, complexity +35–43%, and both persist | [OBSERVED][HIGH] | What a plan must budget for |
| 3 | Span: each readiness point → +88% merged AI lines per human turn (range ~5→17). METR RCT: −19% speed | [OBSERVED][HIGH] | Biggest measured lever |
| 4 | Intent drift is the costliest class, and no automated gate holds the requirement | [DERIVED][HIGH] | What PLAN.md must contain |
| 5 | A reviewer "satisfied" by evidence the planner produced (post-hoc power) is circular | [HYPOTHESIS][LOW] | Independence of the checker |
| 6 | Revision rounds: 1–3 is the norm; narrowing means close, expanding means reset | [DERIVED][LOW] | Loop stop rule |
| 7 | Reviewers advise and an editor decides; a reasoned refusal is legitimate | [DERIVED][LOW] | Who may overrule the checker |
| 8 | Revisions fail by rewording without changing substance; triage critiques four ways | [DERIVED][LOW] | Revision quality |
| 9 | Heavy upfront planning pays only when change is costly and scope is stable (>80% stable → predictive) | [VERIFIED][MEDIUM] | Tracer-first vs heavy plan |
| 10 | Small early versions expose wrong bets fast (3 months vs 2 sprints; $2M dashboard, month 2 vs month 14) | [OBSERVED][MEDIUM] (anecdotes) | Tracer-first payoff |
| 11 | No measured data here ties change size to failure rate; all sources are vendors; 8%→18% is hypothetical | [DERIVED][HIGH] | Batch-size claims |
| 12 | DORA 2024: medium tier CFR ~10% vs high ~20% (elite 5%) | [VERIFIED][HIGH] | Speed ≠ safety |

A note on the tags themselves: several are internally uneven.

- **#5** is tagged [HYPOTHESIS][LOW], yet its figures (0.82 power, d = 0.71) are observed in the source. What is hypothetical is the circularity argument, which comes from outside the source.
- **#12** is tagged [VERIFIED][HIGH] on the strength of two vendor write-ups of the same DORA report. That is corroboration of the reporting, not independent replication of the data.

I have kept the tags exactly as given and flag these nuances where they matter.

---

## 2. Does the planner → checker loop earn its cost?

### 2.1 What the evidence actually says

- **No study in the corpus measures a "second agent reviews the plan" step.** [OBSERVED][HIGH]
- **The closest proxy is Span's scoring of real developer-agent sessions.** [OBSERVED][HIGH]
  - Each one-point rise in *quality stewardship* before the PR opened went with **39% fewer review cycles per 1,000 merged AI lines**, roughly 7 → 4–5. Stewardship here means handling conventions, failure cases, verification and rollout safety.
  - Each one-point rise in *prompt clarity* went with **27.2% lower cost per merged line**.
  - Span states these are "observational relationships, not proof of causality."
- **The arithmetic in the dollar example does not reconcile with a single point.** [MY INFERENCE]
  - $6.90 → $4.45 is a **35.5%** reduction. One 27.2% step from $6.90 gives about **$5.02**.
  - So either the worked example spans more than one point, or it uses a different baseline than the headline coefficient.
  - The 7 → 4–5 review-cycle example does reconcile: 7 × 0.61 ≈ 4.3.
  - Quote the coefficient, not the dollar example, until the source is re-read.
- **Any claim that plan review "reduces failed tasks by X%" goes beyond this evidence.** [OBSERVED][HIGH]

### 2.2 What that means for this workflow

- **The checker loop is justified by reasoning, not by measurement.** [MY INFERENCE]
  - The measured correlates are *upstream behaviours*: clarity of the task spec, and pre-review attention to failure cases, verification and rollout.
  - A plan-checker is useful to the extent it *forces those behaviours into the plan*. It is not useful merely because a second pass exists.
- **So what the checker checks for matters more than the fact that it exists.** A checker that asks "does each task name its failure cases, its verification command and its rollback?" operationalises Span's stewardship dimensions. A checker that asks "is this plan well-structured?" operationalises nothing that was measured. [MY INFERENCE]

---

## 3. When the loop should stop

### 3.1 The current rule

The workflow iterates "until pass or max iterations." Both exits are weak:

- **"Pass" means the checker is satisfied.** Section 4 shows why satisfaction is not evidence.
- **"Max iterations" is a count.** A count says nothing about whether the loop is converging.

### 3.2 What the evidence suggests instead

- **The norm in journal publishing is 1–3 revision rounds.** [DERIVED][LOW]
  - By round 3 the remaining work should be technical and formatting fixes.
  - Later rounds should cover a *smaller, already familiar* set of concerns.
  - A second source independently notes that round two usually covers a narrower, familiar set and is faster.
- **Warning signs of a directionless loop.** [DERIVED][LOW]
  - Expectations shift every round.
  - New major objections appear late.
  - The decider avoids committing.
  - More rounds of compliance do not fix this. Someone has to reset what "done" means.
- **The gap: nothing in the corpus measures whether quality falls past round 3.** The sources describe symptoms only. Treat "1–3" as a heuristic, not a threshold.

### 3.3 A proposed stop rule — [MY INFERENCE, SPECULATIVE]

After each checker round, compute two sets: the objections raised this round (**O_n**) and last round (**O_{n−1}**). Then:

| Signal | Condition | Action |
|---|---|---|
| **Converging** | \|O_n\| < \|O_{n−1}\| and O_n ⊆ categories already seen | Continue; expect a pass |
| **Stalled** | Same objections reappear after a revision that claimed to fix them | Stop. The revision reworded rather than changed substance (§5) |
| **Diverging** | A new *major* objection class appears at round ≥ 2 | Stop and escalate. The plan's framing or the phase goal is wrong |
| **Clean** | O_n = ∅ | Pass, subject to §4 |

- **This is cheap to implement.** The checker already emits structured findings; the rule is a set difference over their categories.
- **It turns "max iterations" from a ceiling into a diagnostic.** Hitting the ceiling while diverging is a different event from hitting it while converging, and should be reported differently.
- **This applies the repo's own doctrine to itself.** The concurrent-writers rule insists on bracketing by the *set* of paths rather than a count. The same logic applies to objections: a flat count can hide one objection leaving while another enters.

---

## 4. The shared-blind-spot problem: can the checker disagree with the planner?

### 4.1 The finding

- **The worked example.** [HYPOTHESIS][LOW]
  - A source presents, as a model "good" answer to a sample-size objection, a power figure of **0.82 at d = 0.71**, computed from the study's own observed effect. Both reviewer and author treat this as closing the concern.
  - Post-hoc power computed from the observed effect restates the result under question, so **it could not have come back failing**.
  - The source does not question this. The circularity argument comes from outside it.
- **This is the shared-blind-spot failure in miniature.** Reviewer and author converge because the evidence *cannot* disagree with the plan, not because the plan survived contact with anything external.

### 4.2 Why it matters more here than in peer review — [MY INFERENCE]

- **The planner and checker are likely the same model family, reading the same `RESEARCH.md` and `CONTEXT.md`.** Their priors are correlated. An objection closed by pointing back at material the planner produced is structurally circular: the power-analysis failure at pipeline scale.
- **This is also the estate's own instrument-before-claim doctrine: could this instrument have returned the other answer?** A checker whose closing evidence is planner-authored fails that test by construction.

### 4.3 Remedies that go beyond "add another reviewer" — [MY INFERENCE]

1. **External-evidence requirement.** A checker objection may be closed only by evidence the planner did not author. Examples: a file in the repo, a test that exists, a command's actual output, or a roadmap requirement ID. "The plan now says X" closes nothing.
2. **Executable plan claims.** Wherever the plan asserts something about the codebase ("`foo.ts` exports `bar`", "`pnpm check:x` covers this"), the checker should *run* or *grep* it, not read the assertion.
   - The estate already has the doctrine: *a documented capability must be executable.*
   - A PLAN.md is documentation written before the code, the most likely place for a phantom.
3. **A positive control for the checker.** Seed one deliberately flawed task into a copy of the plan and require the checker to flag it.
   - A checker that passes everything is indistinguishable from one that works.
   - The estate's "a gate that cannot fail" trap already names this.
4. **Model diversity as a cheap decorrelator (speculative).** Run the checker on a different model, or give it a sharply different brief ("find what the plan cannot verify" rather than "review this plan"). No evidence in the corpus measures this; it is a design hypothesis.

---

## 5. Revision quality: substance vs polish

- **The most common reason a promising revision fails the next round is that it answers the literal request with better wording while leaving the underlying concern unaddressed.** [DERIVED][LOW]
  - Evaluators check whether the *substance* changed.
  - "Treating a major revision like a minor one" is a named failure pattern.
  - The source gives no figures.
- **Four-way triage of each critique.** [DERIVED][LOW]

| Class | Handling |
|---|---|
| Needs real new work | New task, new evidence, or narrowed claim |
| Needs only clarification | Edit wording; must not be counted as a substantive fix |
| Raised by several reviewers | Answer once, as one issue |
| Genuinely contested | Answer with reasoning; may be declined (§6) |

- **Application.** [MY INFERENCE]
  - The planner's revision output should *label* which class each change belongs to.
  - A revision where every change is "clarification" but the objections were "real new work" is the stalled signal from §3.3, and it can be detected mechanically rather than by the checker's mood.
- **The triage also sizes the work.** It shows whether a revision will take weeks or months. [DERIVED][LOW] In agent terms, it tells you whether another loop iteration or a return to research is needed.

---

## 6. Who decides: the checker should advise, not rule

- **In peer review, reviewers advise and the editor decides.** [DERIVED][LOW]
  - Two reviewers can disagree and the editor can still reach a clear decision.
  - The editor's letter often signals which concerns matter most, and sometimes explicitly deprioritizes one.
  - A reasoned refusal is accepted. What damages the outcome is a comment left unanswered or dismissed without explanation.
- **Applied to internal plans, an endless revision loop usually means nobody holds the authority to say "this objection doesn't have to be met."** [DERIVED][LOW]
- **In this workflow the orchestrator is the natural editor.** [MY INFERENCE] Today, "iterate until pass" makes the checker the decider. Under `--auto` there is no human editor either. Proposal:
  - The orchestrator may **decline** a checker finding only with a written reason recorded in the plan's verification notes. An unexplained dismissal remains illegal.
  - Declined findings are **carried forward** into `VERIFICATION.md`. They then become checkable at execution time instead of evaporating.
  - This matches the estate's ratchet doctrine: an exception needs a reason a reader can disagree with.

---

## 7. What PLAN.md must carry: the intent-drift defence

### 7.1 The finding

- **The costliest AI coding mistake is *intent drift*: code that runs, passes type checks, linters and its own generated tests, but implements something adjacent to what was asked.** [DERIVED][HIGH]
  - Example: a discount applied to the post-tax total instead of the pre-tax subtotal.
  - Only a person who holds the requirement, or an acceptance example written before generation, catches it.
- **Supporting evidence.** [DERIVED][HIGH]
  - Tambon et al. catalogue 333 bugs in 10 patterns, including misinterpreted requirements.
  - A 34-practitioner poll ranks misunderstanding bugs as the hardest to fix.
- **The gap: no source quantifies what share of rework a pre-code description would expose.** The benefit is well-reasoned but unquantified.

### 7.2 Implications — [MY INFERENCE]

- **Every task in a PLAN.md should carry concrete *expected results*: input → output examples, or observable states.** "Implement X" is not enough.
  - This is the one artifact that holds the requirement independently of the code that will later be generated.
  - It is exactly what the generated tests *cannot* hold, because they are written by the same process that drifts.
- **The acceptance examples should be traceable to the roadmap requirement, not invented by the planner.** Otherwise they inherit the shared blind spot from §4: the planner's reading of the requirement becomes both the plan and the test of the plan.
- **The tracer slice from §9 is the ideal place for these examples to first execute.** A tracer that goes green against planner-written expectations proves the pipe works. A tracer that goes green against *requirement-derived* expectations proves the pipe carries the right thing.

---

## 8. The biggest measured lever is not the plan: environment readiness

### 8.1 The finding

- **Each one-point increase in environment readiness was associated with 88% more merged AI code per human turn.** [OBSERVED][HIGH]
  - Readiness means the agent can build the repo, run reliable tests, interpret failures and check its own work.
  - Across the observed range, agents went from about 5 to about 17 merged lines per human interaction.
  - Consistency check [MY INFERENCE]: 1.88² ≈ 3.5×, and 5 → 17 is 3.4×, so the observed range spans roughly two readiness points. The figures cohere.
- **METR's randomized trial found AI-assisted developers took 19% longer.** [OBSERVED][HIGH], figure via a secondary article. The trial covered 16 experienced maintainers on 246 real tasks in million-line codebases. Tooling alone does not guarantee speed in mature code.

### 8.2 Why this is the most actionable finding for phase 7

- **It is the only lever in the corpus with a large, per-point, observed effect on agent throughput.** [OBSERVED][HIGH] Two of my memory records bear on it directly: **[FROM MEMORY, UNVERIFIED THIS TURN]**
  - **"Worktrees have no node_modules"** — the `orca-cogws` worktree note says to use a junction, never install. `C:\Users\User\Apps\orca-dws-wt` is a worktree. If it has no `node_modules`, an executor cannot build or test, and readiness is near its floor.
  - **"GSD specialist agents can't run pnpm/git on Windows"** — they lack a PowerShell tool, so the note says to execute via `general-purpose`. If the plan-checker or executor agents cannot run the repo's `pnpm check:*` gates, then the external-evidence remedies in §4.3 are unreachable from inside the loop. The checker would be reduced to reading prose, which is the circular case.
- **Recommendation: make "can the executing agent build, test and run the relevant `pnpm check:*` gates in this worktree?" a precondition task at the head of the phase.** [MY INFERENCE] It should precede the tracer, because a tracer that cannot be executed cannot be verified. This is cheap, and it is the one move backed by the strongest evidence in the set.
- **The repo's own memory records a further hazard: "The fork's HEAD is red before you touch it" (184 of 55,716 failing).** **[FROM MEMORY, UNVERIFIED THIS TURN]**
  - The plan's verification steps must name narrow oracles: specific test files and specific check commands.
  - They must not use "the suite passes", or a pre-existing red becomes indistinguishable from a regression.
  - This is the narrow-oracle doctrine applied at plan time.

---

## 9. Tracer-first, reversibility gates, and `--auto`

### 9.1 Evidence on upfront planning vs iteration

- **Heavy upfront planning pays only where a late change is expensive and scope is known.** [VERIFIED][MEDIUM]
  - Examples: construction, regulated compliance builds, hardware.
  - Where users cannot say what they want until they see something, and a wrong slice is cheap to throw away, a small working version plus fast feedback replaces most of the plan.
  - Rule of thumb from one source: if more than 80% of requirements are stable and documented, lean predictive.
  - Mixed programs can split the difference: fixed milestones for procurement and compliance, iterative delivery for the uncertain parts.
- **The payoff of small early versions is how fast they expose a wrong bet.** [OBSERVED][MEDIUM]
  - A fixed-scope patient portal lost three months to a regulatory change that an iterative team later absorbed in two sprints.
  - A bank spent **$2M** on a dashboard stakeholders refused to adopt. The author says a regular demo would have caught it in month 2 rather than month 14.
  - **These are uncorroborated vendor anecdotes from a single article, not a study.**
- **Funding work in short cycles with stop-or-continue checkpoints keeps each decision reversible.** [OBSERVED][MEDIUM]

### 9.2 Implications for the workflow's defaults — [MY INFERENCE]

- **Tracer-first as the default is well-aligned with the evidence**, conditional on the phase being uncertain in scope. For a distributed-workstation phase with remote wire compatibility constraints (AGENTS.md: "mixed versions are the normal state"), some decisions are *not* cheap to reverse. That is exactly the mixed-program case: iterate on the uncertain internals, and freeze the wire contract under a gate.
- **Do not pass `--no-reversibility-gates` with `--auto` on this phase.**
  - The flag exists for unattended runs, and `--auto` is unattended. The combination is tempting.
  - But AGENTS.md classifies a new stream opcode or a changed host publication as reaching old clients even with no wire change. That is the definition of `one-way`: it breaks a published contract.
  - A `checkpoint:decision` stopping an auto run there is the design working, not friction.
  - **Proactive suggestion:** let `--auto` proceed through `two-way` and `costly` tasks, and halt only at `one-way`. That appears to be the current default already, so the recommendation is simply not to override it.
- **Rate a decision one-way by consulting the repo, not the planner's judgement.** The estate already has mechanical authorities for several one-way classes, and a task touching any of them is one-way by construction:
  - `docs/reference/remote-wire-compatibility.md`
  - `config/durability-contracts.jsonc`
  - the daemon protocol version (memory: "Daemon protocol ≠ remote wire — two authorities")

  This is another instance of §4: the reversibility rating should come from something the planner did not author.

---

## 10. Post-execution realities the plan must budget for

### 10.1 Complexity debt

- **Carnegie Mellon's matched-control causal study.** [OBSERVED][HIGH]
  - It compared 401 agent-first repos with 606 controls, plus 117–167 repos with prior AI-IDE use depending on paper version.
  - Agent-first repos gained **+36.25% commits and +76.59% lines added**.
  - IDE-first repos gained near zero, or a brief positive before turning negative.
  - **Both groups** saw static-analysis warnings rise **~17.7–19%** and code complexity rise **~34.9–42.9%**, and both stayed elevated.
  - The IDE-first complexity figure changed between versions, so treat it as a range. The two versions are one study, not two independent ones.
- **Consequence: speed fades while complexity debt compounds.** [OBSERVED][HIGH]
- **Implication.** [MY INFERENCE] This fork is not agent-first; it has extensive prior AI tooling. The CMU result predicts the *smaller* speed gain and the *same* complexity rise. A phase plan should therefore:
  - Carry a complexity or warnings budget. For example, a task that adds a module should name the existing module it simplifies or the debt it retires.
  - Respect the repo's existing ratchets, which are already this defence in mechanical form. They are listed in AGENTS.md: recurring-work, durability, provider-noun debt, IPC floor. Plans should name which ratchets each task touches.

### 10.2 Review capacity is the real bottleneck

- **Faros AI data on 22,000 developers, via a secondary report: 31% more pull requests were merged without review.** [OBSERVED][HIGH], secondary. This suggests review capacity, not agent output, becomes the constraint.
- **Implication.** [MY INFERENCE] An `--auto` run that produces many plans produces many executions and many diffs. Plan size should be capped by how much the Owner can actually review, not by what the planner can produce. The evaluation-corpus rule makes the same point in a different domain: size by evaluator throughput, not convention.
- **My memory notes say "push is Owner-only" across several missions.** **[FROM MEMORY, UNVERIFIED THIS TURN]** If that holds for `dws`, the Owner is the review bottleneck by design, and plan granularity should respect it.

---

## 11. Metrics claims to avoid building on

- **Batch size.** [DERIVED][HIGH]
  - None of the five sources supplies measured data tying change size to failure or rollback rates.
  - All five are published by companies selling delivery or metrics tooling: BuildPulse, OpsTrails, Sourcegraph, Axify, Digital.ai.
  - The only size-linked figure, 8% → 18% during a cross-service migration, is an illustrative scenario ("Consider a platform team"), not an observation.
  - "Small changes fail less" is **unsupported here, not refuted**. Do not justify plan granularity with it.
- **Speed ≠ safety.** [VERIFIED][HIGH]
  - In the 2024 DORA State of DevOps survey, the medium-performance cluster had a lower change failure rate than the high-performance cluster: about **10% vs 20%**, with elite at **5%**.
  - This broke the earlier pattern in which all four delivery measures moved together.
  - As noted in §1, this rests on two vendor write-ups of one report; the underlying data was not re-examined.
- **Implication.** [MY INFERENCE]
  - Plan-phase success should not be scored by how many plans pass the checker or how fast the phase completes.
  - Those are throughput measures, and DORA 2024 shows throughput can move independently of breakage.
  - Measure the checker's value by what happens *downstream*: execution-time failures traced to plan defects, and verification-time gaps.

---

## 12. Honest gaps

| Gap | Why it matters | What would close it |
|---|---|---|
| No measurement of plan→independent review | The checker loop's core justification is reasoning only | A/B on this estate: phases planned with vs without the checker, scored on execution-time plan-defect rework |
| No evidence quality degrades past round 3 | The "1–3 rounds" stop rule is a heuristic | Log objection sets per round (§3.3) and correlate with downstream failures |
| No quantification of intent-drift catch rate | Acceptance examples are well-reasoned but unpriced | Tag execution-time defects as "intent drift", then check whether a PLAN.md expected result would have caught each one |
| Span is correlational, from a vendor | The stewardship and clarity levers may be confounded with team skill | Nothing in the corpus closes this |
| Tracer and iteration evidence is anecdotal | The $2M and 3-month figures are single-article vendor stories | The mechanism is plausible; the magnitude is unknown |
| Batch size | Entirely vendor content, no data | Measure on own teams before reorganising around it |
| Phase 7 specifics | I did not read `ROADMAP.md` or the phase 7 entry | Running the actual workflow |

---

## 13. Recommendations, ranked by strength of evidence

1. **Readiness precondition first.** [OBSERVED][HIGH] Before the tracer, verify that the executing agent can build, test and run the targeted `pnpm check:*` gates in `orca-dws-wt`. The node_modules and agent-tool memories are **[FROM MEMORY, UNVERIFIED THIS TURN]** and should be checked, not assumed.
2. **Narrow, named verification oracles in every task.** [MY INFERENCE, grounded in the red-HEAD memory] Name specific test files and check commands, never "suite passes."
3. **Requirement-derived acceptance examples per task.** [DERIVED][HIGH]
4. **Keep reversibility gates on under `--auto`.** [MY INFERENCE] Rate one-way from the repo's wire, durability and protocol authorities.
5. **The checker checks stewardship dimensions and closes objections only on external evidence.** [OBSERVED][HIGH] for the dimensions; [HYPOTHESIS][LOW] for the circularity mechanism.
6. **Convergence-based stop rule, and an orchestrator allowed to decline findings with reasons.** [DERIVED][LOW] and speculative. Cheap to try, and should be instrumented so it can be evaluated.
7. **Complexity budget and named ratchets per task.** [OBSERVED][HIGH] for the debt; [MY INFERENCE] for the remedy.

---

The plan-phase workflow itself has not been run. Do you want me to run `/gsd-plan-phase 7 --ws dws --auto` now, with these recommendations applied, starting with the readiness precondition check on `orca-dws-wt`?

## Contradicciones detectadas (2)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [1] afirma: Adopting an autonomous coding agent caused a large productivity gain in open-source repositories where it was the first AI tool, with commits up 36% and lines added up 77%. · Fuente [2] afirma: In a randomized trial of 16 experienced maintainers on 246 real tasks in million-line codebases, AI assistance made developers 19% slower, so AI tooling does not guarantee speed in mature code.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: These measure different things and populations: [1] counts output volume (commits, lines) in matched open-source repos, largely agent-first projects, while [2]'s METR figure measures time to finish a task for expert maintainers in large mature codebases; use METR as the closer analogue for experienced teams on established code, and treat [1] as evidence about output volume rather than task speed. Neither source settles net productivity, and [1]'s own finding that IDE-first repos saw near-zero or negative gains leans toward METR's result for teams that already use AI tools.

**CONTRADICCIÓN** — Fuente [8] afirma: Heavy upfront planning pays off in regulated compliance builds, because scope is known and late change is expensive there. · Fuente [9] afirma: A fixed-scope patient portal, which is a regulated healthcare build, lost three months to a regulatory change that an iterative team absorbed in two sprints, so iteration handled regulatory change better than upfront planning.
El conflicto NO está resuelto. Explicación probable: distinto contexto (CONTEXT).
Para el operador: Apply [8] when the regulatory requirements are stable and documented (its own threshold is more than 80% stable), and [9] when the regulation itself is likely to change mid-build. Note that [9] is a single uncorroborated vendor anecdote, while [8] draws on three independent sources, so these sources cannot settle which approach generally wins for regulated work whose rules are volatile.

## Sources

- <https://www.span.app/research/agent-effectiveness-july2026>
- <https://arxiv.org/html/2601.13597v1>
- <https://arxiv.org/html/2601.13597>
- <https://deciphertech.io/blogs/ai-coding-agents-are-not-making-your-codebase-healthier-the-cmu-evidence-on-speed-vs-quality/>
- <https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report>
- <https://arxiv.org/pdf/2508.21634>
- <https://arxiv.org/html/2512.05239v1>
- <https://www.testmuai.com/blog/ai-generated-code-bugs/>
- <https://tripleminds.co/blogs/technology/common-bugs-in-ai-generated-code/>
- <https://casrai.org/guides/reviewer-comments-to-author-examples>
- <https://thesislikho.com/blogs/journal-revisions-reviewer-comments-response-guide>
- <https://link.springer.com/article/10.1007/s13193-024-02123-5>
- <https://link.springer.com/article/10.1007/s40828-022-00167-0>
- <https://www.proof-reading-service.com/blogs/academic-publishing/what-happens-after-peer-review-a-guide-for-academic-authors>
- <https://paperedit.org/journal-revision-process/>
- <https://casrai.org/guides/major-revision-decision-how-to-respond>
- <https://www.pmpjourney.com/agile-methodology/>
- <https://ones.com/blog/project-planning-approaches-explained-agile-waterfall-hybrid/>
- <https://www.larksuite.com/en_us/blog/agile-project-management>
- <https://ones.com/blog/traditional-project-management-vs-agile-7-key-differences-explained/>
- <https://www.atlassian.com/agile/teams/release-ready-teams>
- <https://buildpulse.io/blog/change-failure-rate-metric-guide>
- <https://www.opstrails.dev/insights/change-failure-rate-dora-metric>
- <https://sourcegraph.com/blog/change-failure-rate>
- <https://axify.io/blog/change-failure-rate-explained>
- <https://digital.ai/glossary/change-failure-rate/>

_Note: 5 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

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
Phase number: 7 --ws dws --auto (optional — when omitted, the orchestrating workflow reads ROADMAP.md and selects the next unplanned phase; `gsd-tools.cjs` itself has no auto-detect feature and requires an explicit phase number)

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
  - markdown: readability, regex-fallback, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1212.4 s
- **Errors during run:** 10
- **Started at:** 2026-09-30T05:41:51Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 4 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×6, C_PRACTITIONER×4, D_VENDOR×3, UNKNOWN×12 · 0 question(s) refused as vendor-only · 2 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 4, VERIFIED 2, DERIVED 5, HYPOTHESIS 1 · 3 label(s) demoted by the evidence gates
- **E4 contradictions:** 2 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 4 source(s), families A_MEASURED, B_ACADEMIC — _What measured evidence exists that having an AI coding agent research and write a detailed_
- `THIN` / HIGH [MECHANISM] — 5 source(s), families B_ACADEMIC, D_VENDOR, UNKNOWN — _What kinds of mistakes in AI-generated code actually cause later rework, reverts or produc_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 4 source(s), families UNKNOWN — _At what point does repeatedly revising a plan against a reviewer stop improving the result_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 4 source(s), families UNKNOWN — _After how many rounds of critique and revision does a written plan stop getting better, an_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 5 source(s), families C_PRACTITIONER, UNKNOWN — _Which teams or projects shipped reliably by keeping upfront planning minimal and letting a_
- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR — _What measured data links the size of a single change to how often it fails in production o_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `fetch_page 'https://openai.com/index/research-acceleration-view-inside-o...': page-fetch: https://openai.com/index/research-acceleration-view-inside-openai/: HTTP Error 403: Forbidden`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `learning dropped (landscape gate): `
- `fetch_page 'https://www.researchgate.net/publication/383088097_Key_Guide...': page-fetch: https://www.researchgate.net/publication/383088097_Key_Guidelines_for_Responding_to_Reviewers: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (BOUNDARY) — minimum 3; missing: EVIDENCE, MECHANISM, COUNTEREXAMPLE, TRANSFERABILITY`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`

</details>
