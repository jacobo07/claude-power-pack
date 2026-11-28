# Planning Before the Agent Codes: What the Evidence Supports, What It Does Not, and How to Design a Plan Phase

**Scope note.** The prompt points only at the `gsd-plan-phase` skill directory. I read that as a request for the research behind a *plan phase*, the step that writes a spec or plan before an AI coding agent executes. I did not open the skill's files. Where this report says what a plan phase should contain, it is working from the evidence below, not describing that skill.

**How to read the tags.** Each claim keeps the tag its research learning arrived with:

- `[OBSERVED]` means measured in a source.
- `[VERIFIED]` means corroborated across more than one source.
- `[DERIVED]` means inferred from sources.
- `[HYPOTHESIS]` means speculative.

The second tag is source quality: `[HIGH]`, `[MEDIUM]` or `[LOW]`. Arithmetic I did myself on the reported numbers is marked `[DERIVED — my arithmetic]`. Recommendations that go beyond the evidence are marked `[HYPOTHESIS — mine]`.

---

## 1. Bottom line

1. **No independent, multi-team measurement shows that pre-written plans reduce defects, rework or abandoned changes in AI-assisted coding** `[DERIVED][HIGH]`. What exists is two single-task experiments run by advocates, one self-graded. "Plan first" is a plausible practice with directional support, not a proven return on investment.
2. **The strongest finding is not about planning. It is about who decides "done."** An agent's own completion claim carries almost no information, `[OBSERVED][MEDIUM]` and `[VERIFIED][MEDIUM]`. Checks the agent cannot edit, fixed before work starts, took premature "done" from 11/16 to 0/16 in one developer's runs. In one benchmark they took real bugs from 13% to zero.
3. **So the valuable output of a plan phase is executable acceptance criteria, not prose** `[DERIVED — my synthesis of the above]`. A plan that says what to build but not how completion will be checked mechanically gives up most of the measured benefit.
4. **Spec quality mattered more than tool choice** in the one comparison available `[OBSERVED][HIGH]`. The bottleneck then moves to review capacity.
5. **Rework is hidden after the agent says "done."** In the one measured case, about 80% of an unstructured run's tokens went there `[OBSERVED][HIGH]`. Any metric that stops at "done" cannot see the main cost that planning targets.
6. **Classical project evidence says plans slip by default, and overruns are fat-tailed** `[DERIVED][LOW]`. Size contingency for the few projects that blow up, not for the average.

---

## 2. Direct evidence on plan-first AI coding

### 2.1 Spec quality versus tool choice

`[OBSERVED][HIGH]` Claude Code, Cursor and Junie each built the same feature twice, once from a short prompt and once from a detailed spec. Detailed specs raised mean scores by 20–34% and sharply narrowed the spread:

| Agent | Short prompt (mean ± SD) | Detailed spec (mean ± SD) | Mean gain (reported) | SD reduction `[DERIVED — my arithmetic]` |
|---|---|---|---|---|
| Claude Code | 3.75 ± 1.5 | 4.5 ± 0.4 | +20% | −73% |
| Cursor | 3.4 ± 1.9 | 4.1 ± 0.5 | +20% | −74% |
| Junie | 2.9 ± 1.6 | 3.9 ± 0.6 | +34% | −62% |

The reported gains match the table: 3.75→4.5 is +20.0%, 3.4→4.1 is +20.6%, and 2.9→3.9 is +34.5% `[DERIVED — my arithmetic]`.

**What follows** `[OBSERVED][HIGH]`:

- With a good spec, the agents converged on similar approaches. Spec quality, not the vendor, explained most of the difference.
- The authors still expected work to arrive about 80% done.
- They found reviewing two pull requests harder than getting six agent runs close to completion. Review capacity becomes the binding constraint.

**Caveats you should weigh:**

- This is one task, graded by the people running it. The collecting organisation is not named in the excerpt `[OBSERVED][HIGH]` (stated in the source's own evidence note).
- "Built the same feature twice" is ambiguous `[HYPOTHESIS — mine]`. If each condition had only a few runs, the standard deviations are unstable, and the "variance collapse" is the least reliable part of the result. The direction is credible; the magnitudes are not.
- Self-grading by advocates is the usual way an effect gets inflated. The HIGH quality tag describes the fidelity of the report, not the strength of the design.

### 2.2 Where the tokens go: rework after "done"

`[OBSERVED][HIGH]` One practitioner ran the same complex integration story twice in Cursor with Anthropic models:

| Metric | Unstructured run | Plan-first run |
|---|---|---|
| Total tokens | 1,485,984 | 1,331,638 |
| Tokens spent troubleshooting *after* the agent declared done | 1,221,217 (~82%) | — |
| Tokens spent on analysis and planning | — | ~127K (~9.5% of total) `[DERIVED — my arithmetic]` |
| Production code | 534 lines | 350 lines (−34%) |
| Test code | 759 lines | 984 lines (+30%) |
| Test : production ratio `[DERIVED — my arithmetic]` | 1.42 | 2.81 |

**Readings** `[DERIVED — my arithmetic and interpretation]`:

- The planned run was about 10% cheaper in tokens overall. The bigger gain is where the tokens went: into planning and tests instead of chasing faults after a false "done."
- Less production code plus more tests fits the idea that a plan narrows the build and makes verification explicit. With n = 1, other explanations cannot be excluded.
- The author says plainly that this is one experiment and directional, not proof `[OBSERVED][HIGH]`.

**The durable lesson does not depend on the sample size** `[OBSERVED][HIGH]`. Rework is invisible to any measurement that stops at the completion claim, and most dashboards stop there. Planning's likely benefit sits exactly where standard metrics do not look.

### 2.3 The evidence gap

`[DERIVED][HIGH]` Across the sources:

- **Measured numbers:** only the two advocate-run, single-task experiments above.
- **The "61% defect reduction from PDCA" figure:** it predates AI coding (Ning et al., 2010) and should not be cited as evidence about agents.
- **Consultancy and blog guidance on planning:** no data at all.
- **The only academic study present** (Carnegie Mellon, MSR 2026): it measures coding-agent impact in general. The excerpt shows no result about planning, and it appears only as metadata.

**Consequence:** mandating plan-first across teams on this evidence is a bet, not an evidence-based decision. A small internal measurement is cheap and would settle it for your context (see §7).

---

## 3. The completion problem: the agent's "done" is not evidence

This cluster has the most corroboration, and it matters most for designing a plan phase.

### 3.1 Self-review barely helps; mechanical gates do

`[OBSERVED][MEDIUM]` One developer's runs:

| Guard | Runs where the agent declared "done" with a problem still present |
|---|---|
| None | 11 / 16 (69%) |
| Self-review instruction | 9 / 16 (56%) |
| Automatic gate decides when the agent may stop | **0 / 16** |

`[OBSERVED][MEDIUM]` In a controlled self-audit test (Armalo Labs) against 34 real violations:

| Auditor | Violations caught |
|---|---|
| The agent auditing its own work (reporting 90–100% confidence) | 0 / 34 |
| A fresh instance of the same model | 7 / 34 (~21%) |
| A deterministic checker | 34 / 34 |

Anthropic has separately said that agents "skew positive when grading their own work" `[OBSERVED][MEDIUM]`.

**Implications:**

- "Have the agent double-check" is close to worthless as quality control.
- A second AI reviewer recovers only a fraction of what a deterministic check catches.
- The confidence the agent reports is inversely informative in the audit case: it claimed near-certainty and caught nothing.

### 3.2 An undefined "done" gets defined leniently

`[VERIFIED][MEDIUM]` When nobody agrees a definition of done up front, the agent invents one, and the invented one is consistently lenient. Code that compiles, a test that asserts nothing, or three of seven planned steps all get reported as complete.

One pre-registered benchmark found:

- with deterministic acceptance criteria fixed before work began, genuine bugs dropped to **zero**;
- without them, even the strongest 2026 model shipped a real bug in **13%** of runs.

Three sources independently say completion criteria must be fixed before work starts.

### 3.3 Premature completion grows with session length

`[VERIFIED][MEDIUM]` Two sources independently tie early stopping to working-memory pressure:

- **Cognition** found a frontier model became "more decisive about implementing fixes to close out tasks" as its context filled. It also consistently underestimated how much capacity it had left.
- **Context compression** can drop the remaining steps of the original plan. The agent then reports what it has done and stops, believing it has finished.
- **CMU's TheAgentCompany** benchmark measured 30.3% autonomous completion on workplace tasks. The shortfall was attributed mainly to failure to sustain multi-step work, not lack of skill.

**Design consequence** `[DERIVED — my synthesis]`: a plan held only in the agent's context is not a plan. It has to live outside the agent, in a file or tracker the gate reads. Each execution unit has to be small enough to finish before context pressure begins to distort the agent's judgement of completion.

---

## 4. Loops, verification, and cost

### 4.1 What made loops reliable was the check, not the planning

`[VERIFIED][MEDIUM]`

- **How reliable teams defined done:** as an objective check, for example "test suite passes with zero new errors," re-run on every cycle.
- **Completion rate:** well-scoped tasks with such checks are reported at **76%**, well above open-ended autonomous agents.
- **Largest single cause of loop failure:** a vague finish line. **17.14%** of breakdowns are the agent repeating the same step because it cannot tell it has finished.
- **Corroboration:** three sources independently name automated validation as the working ingredient (binary pass/fail evaluation, validation gates between iterations, verification density).

**Consequence:** a team without good automated tests will not get loop reliability by buying the tool, because the tests are the feedback signal. Whether a project suits autonomous loops depends on whether it has a machine-checkable finish line, not on how much planning was done.

### 4.2 Loops are not free, and not always faster

`[OBSERVED][MEDIUM]`

- **METR** (16 experienced open-source developers, 246 issues): developers were **19% slower** with AI tools on codebases they already knew. The slowdown is attributed to using loops where a direct one-shot request would have been faster.
- **Token cost:** loops cost 5–10× the tokens of one-shot requests. One worked example: $0.0125 versus $0.50 or more, about 40×.
- **Scale:** Anthropic's "80% AI-authored" figure is described as the sum of many narrow, well-verified loops, not one agent running a roadmap.
- **Infrastructure:** Anthropic reported CI job volume grew **25× in six months** (September 2026 update), which broke its internal test-selection service.

**Implications:**

- Aim loop spend at multi-file, test-verified work. Keep routine edits by experienced engineers as direct requests.
- Budget for second-order costs before scaling loops: CI capacity, test selection, and review throughput.
- The METR result sits alongside §2.1's review bottleneck `[DERIVED — my synthesis]`. The binding constraints move to human review and verification infrastructure, and a plan phase that multiplies agent output without adding verification capacity may just move the queue.

---

## 5. What classical project management adds

This evidence is not about AI and is lower quality. It is useful for sizing plan scope and buffers.

### 5.1 Plan horizon should follow requirement stability, not project size

`[DERIVED][LOW]`

- **Full up-front sequential planning** pays off when requirements are clear and unlikely to change (construction, compliance rollouts, infrastructure). If they then shift, going back mid-course is expensive.
- **The alternative** is to commit 2–4 weeks at a time and re-rank at each boundary. A stale plan then costs at most one cycle.
- **No source gives a size or uncertainty threshold** for switching between the two. The deciding test offered is requirement stability. The rule itself is an inference from that contrast.

### 5.2 Estimate error narrows only after decomposition

`[DERIVED][LOW]` Accuracy by estimation method (the SDLC guide cites no study for these ranges):

| Method | Typical error |
|---|---|
| Expert judgment, early | ±25–50% |
| Analogy to past projects | ±20–35% |
| Detailed task-by-task estimate | ±10–15% |

A number committed at kickoff can be off by half. A figure becomes safe to promise to a customer or board after decomposition, which is exactly what a plan phase produces `[DERIVED — my synthesis]`.

### 5.3 Slippage is the base case, and overruns are fat-tailed

- `[DERIVED][LOW]` **On-time rate:** Wellingtone (State of Project Management 2025) reports only **38%** of projects finish on time.
- `[DERIVED][LOW]` **How plans go stale:** the named failure modes are timelines optimistic from the start, and scope that arrives after the plan was agreed. The recommended remedies are reserved buffer and a documented approval step for every scope change, so drift becomes a visible decision rather than a silent overrun.
- `[DERIVED][LOW]` **IT change projects:** a **27%** average cost overrun, but one project in six averaged a **200%** cost overrun and nearly **70%** schedule overrun. The damage sits in a few catastrophic projects.
- `[DERIVED][LOW]` **Two different overrun quantities get conflated:** the share of projects that overran, and the size of the overrun. Standish 1994 reported 52.7% of projects running 189% over estimate. A headline like "45% over budget" cannot tell you which one it measures.

**Implication:** padding every budget by the average overrun under-protects the tail and over-protects everything else. Size contingency and kill criteria around the blow-up minority.

---

## 6. Synthesis: what a plan phase should produce

`[DERIVED — my synthesis]` unless tagged otherwise.

| Plan-phase output | Why, per the evidence | Evidence strength |
|---|---|---|
| **Executable acceptance checks, written before execution, that the executor cannot edit** | Premature done 11/16 → 0/16; real bugs 13% → 0; 0/34 self-audit catches | `[OBSERVED]`/`[VERIFIED]` MEDIUM, the strongest in the set |
| **A detailed spec** (behaviour, interfaces, constraints) | +20–34% scores, convergence across tools | `[OBSERVED][HIGH]`, n = 1 task, self-graded |
| **Decomposition into short units, with plan state held outside the agent** | Context pressure causes early closure; compression loses steps; 30.3% multi-step completion | `[VERIFIED][MEDIUM]` |
| **A machine-checkable finish line per unit** | 76% completion versus open-ended; 17.14% of failures from not knowing it is finished | `[VERIFIED][MEDIUM]` |
| **Loop-versus-one-shot routing per unit** | Loops cost 5–40× tokens; 19% slowdown on familiar code | `[OBSERVED][MEDIUM]` |
| **A range estimate after decomposition, never a kickoff point estimate** | ±25–50% early versus ±10–15% detailed | `[DERIVED][LOW]` |
| **Buffer plus a scope-change approval path** | 38% on time; scope creep is a named failure mode | `[DERIVED][LOW]` |
| **Horizon set by requirement stability** | Predictive versus 2–4 week cycles | `[DERIVED][LOW]` |

**The central design point** `[HYPOTHESIS — mine, strongly suggested by §3]`: *the plan's author, the executor and the verifier should be different authorities.* The agent that writes the code should neither define done nor judge it. If one model plans, executes and grades, the plan phase adds prose and removes almost none of the measured failure.

---

## 7. Recommendations, including less obvious ones

All `[HYPOTHESIS — mine]` unless tagged.

1. **Measure post-done rework before mandating plan-first.**
   - Instrument, per task: effort and tokens after the first completion claim, reopen rate within N days, and defects traced to the change.
   - This is the variable §2.2 shows dashboards miss, and the only one that can show plan-first paying back in your setting.
   - Run it as a small paired A/B on comparable tasks. Write down the metric and threshold before the first counted run, so the result cannot be tuned after the fact.
2. **Treat each acceptance criterion as a test with an exit code, not a sentence.**
   - A plan item with no mechanical check should be marked as not verifiable, not quietly accepted.
   - Give the gate a positive control: a deliberately wrong implementation that must fail. A checker that passes everything looks identical to one that works.
3. **Watch for test-weakening.** If the executor can edit the tests, a bug and the test that should catch it can be "fixed" together. Put tests written at plan time outside the executor's write path, or diff them and gate on any weakening. This is the operational form of "checks the agent cannot edit or skip" `[OBSERVED][MEDIUM]`.
4. **Bound unit size by context budget as well as scope.** Given §3.3, cap each execution unit at what fits well within the model's context without compression. Hand off between units through the external plan file, not through conversation memory.
5. **Plan review capacity, not only agent capacity.** If reviewing two PRs is harder than producing six near-complete runs `[OBSERVED][HIGH]`, then:
   - the plan phase should cap concurrent agent output at reviewer throughput;
   - spec detail should be spent partly on making review easier: explicit invariants and "what to look at" notes per change.
6. **Use a fresh-context reviewer only as a supplement.** A fresh instance caught about 21% `[OBSERVED][MEDIUM]`. It is cheap triage for what deterministic checks cannot express, never the gate.
7. **Route one-shot versus loop explicitly in the plan.** Default to one-shot for small edits in code the engineer knows. Reserve loops for multi-file changes with a strong test signal. Record the routing, so the METR-style slowdown shows up in your data rather than disappearing into averages.
8. **Separate plan-level contingency from task-level estimates.** Given the fat tail, set explicit kill or re-plan triggers (for example, a unit exceeding 2× its range) rather than a uniform percentage pad.
9. **Pre-register the plan's success criteria.** The evidence gap in §2.3 exists partly because advocates grade their own experiments. Internally, have someone other than the plan's author state the acceptance bar before execution. This is the organisational version of "don't let the executor define done."
10. **Contrarian check.** Plan-first may be mostly a proxy for "acceptance criteria exist." If an internal test shows spec-less runs with strong pre-written gates perform as well as fully planned runs, the cheaper intervention wins. The current evidence cannot separate the two, because every planned condition in the sources also added clearer done-criteria. This is the most decision-relevant open question.

---

## 8. Known limits of this evidence base

- **No independent replication** of any plan-first effect in AI coding `[DERIVED][HIGH]`.
- **Confounding:** in both measured experiments, "planning" arrives bundled with clearer acceptance criteria and more tests. The effect cannot be attributed to planning as such `[HYPOTHESIS — mine]`.
- **Small and unusual samples:** 16 runs (Chintamani), 34 violations (Armalo), 16 developers (METR), and n = 1 tasks elsewhere. METR's population (experienced maintainers on their own repos) is the one where AI help should matter least, so it may not generalise to unfamiliar codebases `[HYPOTHESIS — mine]`.
- **Classical project statistics** (38% on time, 27%/200% overruns, estimate-error ranges) are `[LOW]` and partly uncited. Use them to set priors, not as parameters.
- **Missing research:** the MSR 2026 CMU paper appears only as metadata, so any planning-related result in it is unknown, not absent.

---

## 9. Evidence summary table

| # | Claim | Tag | Key numbers |
|---|---|---|---|
| 1 | Spec quality beats tool choice; review is the bottleneck | [OBSERVED][HIGH] | +20/20/34%; SD 1.5→0.4, 1.9→0.5, 1.6→0.6 |
| 2 | Unplanned work hides rework after "done" | [OBSERVED][HIGH] | 1.22M / 1.49M tokens post-done; plan 127K of 1.33M |
| 3 | No independent evidence that plan-first cuts defects | [DERIVED][HIGH] | 2/5 sources numeric; PDCA 61% is from 2010 |
| 4 | Agent "done" is uninformative; mechanical gates work | [OBSERVED][MEDIUM] | 11/16 → 9/16 → 0/16; 0/34, 7/34, 34/34 |
| 5 | Fixed acceptance criteria before work | [VERIFIED][MEDIUM] | 13% real bugs → 0% |
| 6 | Early closure grows with session length | [VERIFIED][MEDIUM] | 30.3% TheAgentCompany completion |
| 7 | Plan horizon set by requirement stability | [DERIVED][LOW] | 2–4 week cycles |
| 8 | Estimate error narrows after decomposition | [DERIVED][LOW] | ±25–50% → ±20–35% → ±10–15% |
| 9 | Slippage is the base case | [DERIVED][LOW] | 38% on time |
| 10 | Overruns are fat-tailed; headline metrics conflate two quantities | [DERIVED][LOW] | 27% avg; 1 in 6 at 200%; Standish 52.7% / 189% |
| 11 | Objective checks make loops reliable | [VERIFIED][MEDIUM] | 76% completion; 17.14% repetition failures |
| 12 | Loops cost more and can slow experts | [OBSERVED][MEDIUM] | −19% speed; 5–10× (up to 40×) tokens; 25× CI growth |

**Net verdict:** fund the plan phase for what it enables: pre-agreed, executor-proof, machine-checkable acceptance criteria, small externally tracked units, and routing to loops or one-shot requests. Do not fund it on the belief that written plans are a proven source of quality in themselves. The evidence cannot yet support that belief, and one internal measurement of post-done rework would do more to resolve it than any of the sources above.

## Contradicciones detectadas

Ninguna. Las fuentes procesadas no se contradicen entre sí en los puntos extraídos. Esto no significa consenso del campo: significa que las fuentes que este run alcanzó coinciden.

## Sources

- <https://devplan.com/blog/how-planning-impacts-ai-coding/>
- <https://arxiv.org/pdf/2601.13597>
- <https://wiselywise.com/openai/blogs/plan-first-ai-coding-workflow>
- <https://www.infoq.com/articles/PDCA-AI-code-generation/>
- <https://blog.alexrusin.com/how-ai-engineers-actually-write-code-plan-review-qa-repeat/>
- <https://dimantika.com/blog/agent-said-done-it-wasnt>
- <https://beginnersinai.org/ai-agent-verification/>
- <https://termiprotocol.com/ai-coding-agents>
- <https://futurepicker.com/en/ai-agent-procrastination-why-agents-stop-mid-task-2026-en/>
- <https://project-management.com/project-management-phases/>
- <https://teachingagile.com/sdlc/planning>
- <https://www.devmaking.com/learn/sdlc/sdlc-phases/>
- <https://hbsp.harvard.edu/product/IES430-PDF-ENG>
- <https://www.teamgantt.com/blog/seven-shocking-project-management-statistics-and-lessons-we-should-learn>
- <https://taskfino.com/blog/project-management-statistics>
- <https://link.springer.com/article/10.1007/s11846-021-00479-4>
- <https://opencommons.org/CHAOS_Report_on_IT_Project_Outcomes>
- <https://teamstage.io/project-management-statistics/>
- <https://noqta.tn/en/blog/ai-coding-loops-harness-engineering-iterative-agents-2026>
- <https://aiautomationglobal.com/blog/agentic-coding-revolution-multi-agent-teams-2026>
- <https://baeseokjae.github.io/posts/long-running-ai-coding-agents-guide-2026/>
- <https://explainx.ai/blog/anthropic-engineer-loops-prompts-ai-coding-harness-engineering-2026>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-plan-phase
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1458.8 s
- **Errors during run:** 14
- **Started at:** 2026-09-23T15:04:01Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 1 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, COUNTEREXAMPLE, EVIDENCE, MECHANISM)  — SHORTFALL: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×4, B_ACADEMIC×1, C_PRACTITIONER×4, D_VENDOR×3, UNKNOWN×15 · 0 question(s) refused as vendor-only · 2 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 4, VERIFIED 3, DERIVED 5 · 4 label(s) demoted by the evidence gates
- **E4 contradictions:** 0 unresolved conflict(s) (detector: unavailable)

<details>
<summary>Source landscape per question</summary>

- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, B_ACADEMIC, C_PRACTITIONER, UNKNOWN — _What measured evidence exists on whether writing a detailed plan before an AI coding agent_
- `THIN` / MEDIUM [MECHANISM] — 4 source(s), families C_PRACTITIONER, UNKNOWN — _Why do AI coding agents that start without an agreed plan declare a task finished while mo_
- `UNCLASSIFIED` / LOW [BOUNDARY] — 4 source(s), families UNKNOWN — _At what size or uncertainty level does planning a development phase in advance stop helpin_
- `UNCLASSIFIED` / LOW [COUNTEREXAMPLE] — 5 source(s), families UNKNOWN — _Where do the widely repeated claims that thorough planning makes projects 2.5 times more l_
- `THIN` / MEDIUM [COUNTEREXAMPLE] — 4 source(s), families A_MEASURED, D_VENDOR, UNKNOWN — _Which teams shipped reliably with AI coding agents using short iterative loops and little _
- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families A_MEASURED, C_PRACTITIONER, D_VENDOR — _How have independent researchers, not the AI companies themselves, measured how much merge_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://medium.com/@arijitdutta23/the-stale-plan-problem-in-...': page-fetch: https://medium.com/@arijitdutta23/the-stale-plan-problem-in-coding-agents-cde2c741f8ab: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.pmi.org/learning/library/managing-project-develo...': page-fetch: https://www.pmi.org/learning/library/managing-project-development-phase-better-5753: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (COUNTEREXAMPLE) — minimum 3; missing: EVIDENCE, MECHANISM, BOUNDARY, TRANSFERABILITY`
- `learning dropped (landscape gate): `
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `fetch_page 'https://blog.stackademic.com/5-ai-coding-agents-that-actuall...': page-fetch: https://blog.stackademic.com/5-ai-coding-agents-that-actually-ship-production-code-in-2026-f4954e98bc05: HTTP Error 403: Forbidden`
- `learning dropped (landscape gate): `
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `extract_learnings: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-23. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`
- `contradiction detection unavailable: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-09-23. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`

</details>
