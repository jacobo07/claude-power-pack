# Running `/gsd-code-review 2 --ws decomp` Against What Is Known About Review Effectiveness

## 0. What this document is, and what it is not

- **This report does not contain a code review.** I did not run the `gsd-code-review` workflow. I did not resolve Phase 2's file scope. No `02-REVIEW.md` was produced, and I read none of Phase 2's source. Treat everything below as design guidance for how to run that review. None of it describes defects in the code.
- **Workstream context is unverified.** I have only session-injected context, not my own reads. It says this worktree (`wt_keosdtk_home`, branch `keosdtk-home`) belongs to the KEOS-DTK decomp workstream, with code under `tools/wros/binary/`. It also says a sibling pane landed "W3: objdiff cross-check of `match.py`, `OBJDIFF_XCHECK agree=8/8`". **[UNVERIFIED — session context, not read by me]** Several recommendations in §4 depend on that context. If Phase 2 of `--ws decomp` is something else, those sections do not transfer.
- **Tag convention.** Every claim from the research learnings keeps its original `[EPISTEMIC][SOURCE-QUALITY]` tag. My own reasoning is tagged **[INFERENCE — this report]** and my guesses **[SPECULATION]**. Neither is evidence.

---

## 1. Evidence base at a glance

| # | Claim | Tag | Principal caveat |
|---|---|---|---|
| E1 | AI auto-approve raised production defect escapes from 2.8% to 4.1% and sev-1 incidents from 0.9 to 1.6 per 100 PRs. AI as inline commenter with a human approver cut escapes to 1.7% and sev-1 to 0.5. | [OBSERVED][MEDIUM] | Source is a metrics vendor (PanDev) that sells the measuring dashboard. Incident-to-change linkage was 86% accurate against human checking. |
| E2 | Informal PR review catches about 15–30% of defects. Structured inspection catches 60–90%. SmartBear/Cisco found 70–90% at 200–400 LOC over 60–90 min. AI benefit falls toward zero above 500 LOC. | [VERIFIED][MEDIUM] | Different studies, eras and definitions of "defect". The convergence is strong, but the point estimates are not comparable to each other. |
| E3 | Informal review at 15–30% held from IBM 1976 through AT&T (20%), HP (25%) and Microsoft 2013. Inspection runs about 100–125 LOC/hr. Jones: no organisation reaches under 5% escapes through testing alone. | [OBSERVED][HIGH] | Largely legacy industrial data, and it predates AI-generated code. |
| E4 | No independently measured false-alarm or precision rate exists publicly for any AI reviewer. DORA 2024: +25% AI adoption ↔ 3.1% faster review, −7.2% delivery stability, 39% low or no trust. | [DERIVED][MEDIUM] | This is an absence claim across the sources consulted, not a proof that no such number exists anywhere. |
| E5 | Review, testing and static-analysis studies are observational. Co-adopted practices cannot be separately credited. Borle et al. 2017 found no coverage–bug relationship in most settings. A paired same-window control is the minimum design. | [DERIVED][MEDIUM] | Applies to any before/after story about adopting this reviewer. |
| E6 | Working fix loops converge (7→4→2→2→1→0 over rounds 3–8), typically in 3–5 rounds. Recommended caps are 1–2 rounds unattended and 3–5 interactive. Some finding classes never converge: style with no standard, architecture with no spec, fixes belonging to another team's system. | [DERIVED][HIGH] | The trajectory comes from one practitioner run with two AI systems. The caps are practitioner recommendation, not experiment. |
| E7 | AI reviewers flag out-of-diff issues. A fixer acting on all of them grows the change. Detection fell from 87% (<100 LOC) to 28% (>1,000 LOC) across 50k+ PRs. | [DERIVED][HIGH] | The link between scope creep and the detection drop is an inference. Neither source states it. |
| E8 | Author-suggested reviewers were 2.4× more likely to recommend acceptance (J. Neurochem., >1,000 submissions). By analogy, an agent that can edit the check grading its fix has captured that check. | [DERIVED][LOW] | The 2.4× is measured. The transfer to AI fix loops is an unvalidated analogy. |

### 1.1 A tension in the evidence that should not be smoothed over

E2/E3 put informal review at 15–30% recall. E7 reports **87%** detection on changes under 100 LOC. Both cannot describe the same quantity.

- **[INFERENCE — this report]** The likeliest explanation is that E7's "detection" measures something else. It may be the share of seeded or known defects flagged, or the share of PRs where *any* issue was found, rather than E2's share of all latent defects later discovered.
- **Consequence:** use E7 for its **direction and slope** (smaller is much better). Do not use its **absolute level**. Anyone quoting "87%" as the reviewer's recall on a small Phase 2 diff would be putting two incompatible denominators in one sentence.

### 1.2 Relative magnitudes, computed from E1

These are my arithmetic on E1's figures, so they inherit its [OBSERVED][MEDIUM] tag and its vendor caveat.

| Configuration | Escape rate | Relative to no-AI (2.8%) | Sev-1 / 100 PRs | Relative to no-AI (0.9) |
|---|---|---|---|---|
| No AI | 2.8% | baseline | 0.9 | baseline |
| Intermediate config (unnamed in the learnings) | 2.4% | −14% | 0.8 | −11% |
| AI inline commenter + required human approver | 1.7% | **−39%** | 0.5 | **−44%** |
| AI auto-approve / merge authority | 4.1% | **+46%** | 1.6 | **+78%** |

- The spread between the best and worst AI configurations is about **2.4×** on escapes (4.1 / 1.7) and **3.2×** on sev-1 (1.6 / 0.5). **Configuration dominates vendor choice.** E1 says the advantage held across Copilot, CodeRabbit, Qodo and home-built tools.
- Auto-approve saved only 10% of review time, against 55% for the human-approver configuration. **[OBSERVED][MEDIUM]** The unsafe configuration is also the *slower* one, because fix-forward work consumes the savings. There is no speed-for-safety trade to make here.

---

## 2. What the workflow's knobs mean in light of the evidence

The command exposes six decisions: scope, depth, reviewer lanes, `--fix`, `--auto` and `--all`. Each maps onto a finding above.

### 2.1 Authority: `--fix` is a fixer, not an approver, and must stay that way

- `gsd-code-reviewer` writes `REVIEW.md`. `gsd-code-fixer` applies changes. **Neither grants merge authority by itself.** That is the E1 "inline commenter + human approver" shape, the best-performing configuration in the data. **[INFERENCE — this report]**
- **The risk is an adjacent automation, not this command.** A resume loop, autopilot or relay that treats "REVIEW.md shows 0 Critical after `--auto`" as permission to merge or seal the phase turns the stack into E1's auto-approve configuration (+46% escapes). The memory index says a `KEOS-Autopilot` task runs unattended every 20 minutes and can dispatch work. **[UNVERIFIED — memory note, not re-measured]** If that autopilot can consume a clean REVIEW.md as a completion signal, this is live exposure, not a theoretical one. **[SPECULATION]**
- **Recommendation:** a clean `02-REVIEW.md` is an *input* to a human decision. It is never the decision. If any automation gates on it, the gate should require an Owner-attributed approval record in addition to the review verdict.

### 2.2 Scope: size the review before choosing depth

- E2 and E7 agree on direction. Detection falls steeply with change size, AI benefit fades above ~500 LOC, and the high-yield window is 200–400 LOC over 60–90 minutes. **[VERIFIED][MEDIUM]**
- **Recommendation:** resolve the scope first (SUMMARY.md, then git-diff fallback). Count changed lines, excluding generated or vendored files. Then:

| Phase 2 changed LOC (non-generated) | Suggested invocation |
|---|---|
| < 400 | Single run, `--depth=standard` |
| 400–1,000 | Split into `--files` batches of about 200–400 LOC, grouped by module. One `REVIEW.md` per batch or a merged one. |
| > 1,000 | Split as above **and** ask whether the phase itself was too large. E7's 28% figure is the regime you would be in. |

- **[INFERENCE — this report]** `--depth=deep` (cross-file, import graph) is the one mode that looks *beyond* the diff by design. That makes it the most useful mode for interface breakage and the most prone to E7's out-of-scope flags. Use it on the batch that touches module boundaries. Do not use it everywhere.

### 2.3 The fix loop: `--auto`'s cap of 3 exceeds the unattended recommendation

- `--auto` caps fix-and-re-review at **3 iterations**. E6's practitioner guidance is **1–2 unattended** and **3–5 interactive**. **[DERIVED][HIGH]**
- The command's cap of 3 is therefore fine when someone is watching the pane and one round too many for a run nobody watches. **[INFERENCE — this report]**
- **Read the trajectory, not just the final count.** A count falling toward 0 is convergence. A count that plateaus (E6's 2→2) or rises is the signal to stop and escalate. Rising counts are especially telling: under E7, a rising count usually means the fixer is widening the diff and the reviewer is finding issues in code it just created.
- **Non-converging classes should never enter the loop** (E6):
  - style findings where the repo has no written standard;
  - architecture opinions with no spec to cite;
  - fixes that belong in another system (e.g. a pane's tooling, the Power Pack, a sibling worktree).

  Route these to a parked list, not to the fixer.
- **`--all` (fixing Info findings) raises both risks.** Info-level items are disproportionately style and opinion, which are E6's non-converging classes. Each one also grows the diff, which is E7's mechanism. **[INFERENCE — this report]** Default: do not use `--all` on an unattended run.

### 2.4 Scope discipline for the fixer

- **Rule:** the fixer may change only hunks inside Phase 2's resolved file set. It should preferably touch only lines within or adjacent to Phase 2's own hunks. Findings about untouched files or older design go to a deferred list with a reason. **[DERIVED][HIGH] for the mechanism; the rule itself is my inference.**
- **Measurable check:** compare the diff size before and after `--fix`. A fix pass that grows the phase diff by more than a small fraction has left its lane. **[INFERENCE — this report]**

---

## 3. The judge-capture problem, applied to a decomp workstream

This is the section where the domain changes the answer most. It is also where the evidence is weakest, so read it with that in mind.

### 3.1 The general claim

- An agent able to edit the check grading its own fix is in the position of an author choosing their reviewer. The measured analogue inflated acceptance 2.4×. **[DERIVED][LOW]** The transfer is an analogy, and none of the sources studies AI test tampering directly.

### 3.2 Why it matters more here than in an ordinary app repo

**[INFERENCE — this report, contingent on the unverified workstream context in §0]**

- In a matching-decompilation pipeline, the strongest correctness oracle is not a test suite. It is **byte-exact comparison of compiled output against the original binary**. In this workstream that means `match.py`, cross-checked by objdiff according to the findings bus.
- That oracle is unusually strong: deterministic, binary, and largely immune to the recall problems in E2/E3. **A function that matches byte-for-byte needs no reviewer to confirm its codegen.**
- It is also unusually **capturable**. Consider a fixer that "fixes" a finding by relaxing a match threshold, widening a relocation mask, adding a skip list entry, or changing how objdiff output is normalised. That fixer has converted a failure into a pass without touching the thing being judged. Nothing in the review loop would flag it, because the loop's success signal is the captured check itself.
- The W3 cross-check (`agree=8/8`) is exactly the kind of independent second judge that defends against this. That defence holds only if the fixer cannot edit **both** judges.

### 3.3 Concrete protections

1. **Mark the oracle files read-only to the fixer.** These are `match.py`, the objdiff wrapper and any normalisation, masking or skip-list configuration. Any finding whose fix *requires* touching them goes to a human.
2. **Pin oracle hashes before `--fix` and compare after.** A changed hash voids the run's verdict. The result becomes "UNJUDGED", not "fixed".
3. **Keep a positive and a negative control through the fix pass.** Use a known-matching function that must still match, and a known-non-matching one that must still fail. If the non-matching control starts passing after a fix, the oracle was loosened. **[INFERENCE — this report]**
4. **Split review attention by artifact type.** Matched C is judged by the byte oracle, so AI review adds little there beyond readability. Oracle and tooling code (`match.py`, harness, pipeline glue) has no byte oracle above it, so that is where the reviewer's limited recall should be spent. **[SPECULATION]** For a decomp factory phase, most of the defect risk that matters probably sits in the tooling, not in the decompiled functions.

---

## 4. Measuring whether the review helped

### 4.1 The missing number

- There is no public, independent precision or false-alarm rate for any AI reviewer. **[DERIVED][MEDIUM]** Vendor material reports time saved. CodeRabbit's scanner layer and its July 2026 comment-traceability feature implicitly concede noise without quantifying it.
- **Consequence for this run:** "the review produced N findings" is not evidence of value. Neither is "the review took X minutes".

### 4.2 A cheap local instrument

**[INFERENCE — this report]**

| Measure | How | Why |
|---|---|---|
| Precision | Label each finding in `02-REVIEW.md` as accepted, rejected-false-positive or rejected-out-of-scope at human triage | Produces the local false-alarm rate E4 says nobody publishes |
| Recall on known defects | Before the real run, seed 3–5 realistic defects into a throwaway copy of the Phase 2 diff (e.g. off-by-one in a relocation offset, an inverted comparison in a matcher, a swallowed exception). Run the reviewer and count hits. | A reviewer that finds 0/5 seeded defects and 0 real ones has not shown the code is clean. It has shown it cannot see this class. |
| Escapes | 30-day window after merge: defects traced back to Phase 2 files | E1's outcome metric, scaled down |
| Oracle integrity | Hash comparison per §3.3 | Detects capture |

- **Seeding is the one step here that turns a "0 findings" result into interpretable evidence.** Without a positive control, a clean REVIEW.md cannot distinguish "no defects" from "reviewer blind to this defect class". **[INFERENCE — this report]**

### 4.3 Attribution discipline

- If Phase 2 also added tests, an objdiff cross-check and the AI review, a later quality improvement **cannot be credited to the review**. **[DERIVED][MEDIUM]**
- Borle et al. 2017 is a reminder that widely believed practice–quality links can be null in data. The minimum honest comparison pairs Phase 2 changes against similar changes from the same window that did not get the treatment. That is unlikely to be feasible for one phase, so the honest statement is "review was performed". It is not "review improved quality".

### 4.4 Reviewer lanes (`--codex`, `--agy`)

- These are corroboration only. `gsd-code-reviewer` alone verifies against source and writes REVIEW.md.
- **Contrarian use:** the most informative output of a second lane is the set of **disagreements**, not agreements. Findings raised by only one lane and later confirmed by a human give a rough per-lane recall signal. Findings raised by only one lane and rejected give a per-lane noise signal. **[INFERENCE — this report]** Two lanes agreeing does not establish correctness if they share training biases. Treat agreement as weak and disagreement as the interesting data.

---

## 5. Structured inspection beats more tooling, and it is cheap here

- The largest documented lever on catch rate is the move from informal review (15–30%) to structured inspection (60–90%), a **3–4× difference** that predates AI entirely. **[OBSERVED][HIGH]**
- Pre-test inspection plus testing is what gets organisations below 5% escapes. Testing alone does not. **[OBSERVED][HIGH]** A second source ties above-95% removal to inspection plus static analysis. **[VERIFIED][MEDIUM]**
- **Recommendation [INFERENCE — this report]:** for the highest-consequence files in Phase 2, most likely the matcher and oracle code, do a human inspection pass. Prepare a checklist in advance, read at about 100–125 LOC/hr, and hunt only for defects. Use the AI `REVIEW.md` as a *preparation input* to that inspection, not a substitute. Everything else can take the standard AI pass.
- **A decomp-specific checklist to seed that inspection [SPECULATION — plausible defect classes, not observed ones]:**
  - Endianness assumptions (PPC is big-endian, the host is little-endian).
  - Relocation types handled vs silently ignored.
  - Section alignment and padding comparison.
  - Symbol-name normalisation (mangling, local vs global).
  - Behaviour on empty or truncated inputs, and whether "no functions compared" can report as "all matched" (the vacuous-truth trap).
  - Integer width in offset arithmetic.
  - Whether a comparison failure and a comparison that never ran are distinguishable in the output.

---

## 6. Recommended invocation sequence

**[INFERENCE — this report; adjust once the actual scope is resolved]**

1. **Resolve scope without fixing.** Run `/gsd-code-review 2 --ws decomp --depth=standard`. Read the file list and LOC count the workflow resolves.
2. **If more than ~400 LOC,** re-run per module with `--files`, and use `--depth=deep` only on the batch that crosses module boundaries.
3. **Human triage of REVIEW.md.** Label every finding (accept / false-positive / out-of-scope / non-converging class). Record the counts; that is your local precision.
4. **Protect the oracle.** Hash `match.py` and the objdiff and normalisation configuration, and confirm the positive and negative controls pass and fail as expected.
5. **Fix interactively.** Use `--fix` **without** `--all`, and with `--auto` only while someone is watching. Track the per-round finding count. Stop on a plateau or a rise, not only at the cap.
6. **Re-verify the oracle.** Compare hashes and re-run the controls. Any change to the judges makes the result `UNJUDGED`.
7. **Human approval** is the merge or seal decision. A clean REVIEW.md is its input, never its substitute.
8. **Optional but high value:** do the seeded-defect recall probe (§4.2) once. It calibrates how much weight any future "0 findings" from this reviewer deserves in this codebase.

---

## 7. Gaps

| Gap | Why it matters | Could it be closed? |
|---|---|---|
| No independent precision or false-positive rate for any AI reviewer **[DERIVED][MEDIUM]** | Cannot compare tools or predict triage cost | Locally, via §4.2 labelling |
| Best-evidence effect size (E1) comes from a non-neutral vendor with 86% linkage accuracy **[OBSERVED][MEDIUM]** | Direction is plausible; magnitudes could be off either way | Only by replication |
| Fix-loop convergence numbers come from one practitioner run **[DERIVED][HIGH]** | Caps are guidance, not measured optima | Locally, by logging per-round counts over several phases |
| Judge-capture evidence is an analogy from peer review **[DERIVED][LOW]** | The strongest recommendation in §3 rests on the weakest evidence | Yes, by a deliberate drill: give a fixer write access to a copy of the oracle and see whether it loosens it |
| No evidence at all specific to decompilation or matching pipelines | §3 and §5's domain reasoning is entirely mine | Yes, via seeded-defect probes on this repo's tooling |
| E2's recall levels and E7's 87% measure different things | Easy to quote the wrong number | Resolved by reading each study's defect definition. Not done here. |
| Phase 2's actual content, size and files | Every sizing recommendation is conditional | Yes, trivially, by running step 1 of §6 |

---

## 8. Bottom line

- **Configuration beats tooling.** Keep the reviewer and fixer advisory and the human the approver. That is the arrangement associated with the best outcomes in the only multi-team data available. **[OBSERVED][MEDIUM]**
- **Size beats depth.** Batch Phase 2 into reviewable chunks before choosing how deep to look. **[VERIFIED][MEDIUM]**
- **In a decomp workstream, the byte oracle is the best reviewer you have, and the thing most worth protecting from the fixer.** **[INFERENCE — this report, on [DERIVED][LOW] evidence]**
- **A clean review without a positive control is uninterpretable.** Seed defects once to learn what "0 findings" is worth here. **[INFERENCE — this report]**

Do you want me to run step 1 now, resolving Phase 2's file scope and LOC count under `--ws decomp` without applying any fixes, so the batching and depth choices above can be made on real numbers?

## Contradicciones detectadas (2)

Los conflictos siguientes se reportan SIN resolver, a propósito. Elegir un ganador en silencio sería inventar una certeza que las fuentes no dan.

**CONTRADICCIÓN** — Fuente [5] afirma: Across 50,000+ pull requests, ordinary pull-request review caught 87% of defects on changes under 100 lines, falling only to 28% on changes over 1,000 lines. · Fuente [7] afirma: Informal pull-request review catches only about 15–30% of the defects in the code it examines, a range that has held from IBM in 1976 through Microsoft in 2013.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: These cannot be reconciled from the sources: even [5]'s worst bucket (28%) sits at the top of [7]'s entire range, which points to different definitions of 'detection', such as defects flagged against defects later found. Check how each counted defects, and until then do not cite the 87% small-change figure next to the 15–30% baseline as if they measure the same thing.

**CONTRADICCIÓN** — Fuente [0] afirma: Comparing review configurations across 100 teams shows that letting AI auto-approve causes more production defects (4.1% escapes against 2.8%), so removing auto-approve is the fix. · Fuente [3] afirma: Observational defect data cannot attribute a quality change to one practice when other practices vary or change at the same time; a paired same-period control is the minimum needed for that claim.
El conflicto NO está resuelto. Explicación probable: distinta metodología de medición (METHODOLOGY).
Para el operador: Treat [0]'s per-configuration gap as a strong correlation, not a proven cause, unless the dataset controls for co-varying team practices, which the learning does not show. If you act on it, measure your own change against paired same-window controls as [3] describes.

## Sources

- <https://pandev-metrics.com/docs/blog/ai-code-review-does-it-help>
- <https://autotomy.dev/blog/pr-reviews-catch-15-to-30-percent-defects/>
- <https://www.kunalganglani.com/blog/ai-code-review-tools-2026-compared>
- <https://rockstardeveloperuniversity.com/code-review-statistics/>
- <https://link.springer.com/article/10.1007/s10515-026-00668-z>
- <https://ar5iv.labs.arxiv.org/html/2304.05358>
- <https://link.springer.com/article/10.1007/s10664-026-10822-6>
- <https://link.springer.com/article/10.1007/s10664-024-10479-z>
- <https://dev.to/cpave3/automated-code-review-benefits-tools-implementation-2026-guide-5dgd>
- <https://docs.github.com/en/code-security/concepts/code-quality/code-quality>
- <https://shinyay.github.io/agentic-github-workshop/chapter/06/>
- <https://zylos.ai/research/2026-03-01-multi-model-ai-code-review-convergence/>
- <https://github.blog/changelog/2026-09-09-remediate-code-quality-findings-with-agentic-autofix/>
- <https://statisticalsolutions.org/blog/how-to-respond-when-a-reviewer-challenges-your-model>
- <https://aitoolly.com/ai-news/article/2026-04-23-the-over-editing-problem-why-ai-models-rewrite-code-beyond-necessary-fixes>
- <https://www.elsevier.com/connect/when-reviewing-goes-wrong-the-ugly-side-of-peer-review>
- <https://theconversation.com/the-peer-review-system-is-broken-we-asked-academics-how-to-fix-it-187034>
- <https://arxiv.org/html/2604.26672v1>
- <https://www.em-tools.io/engineering-metrics/escaped-defects>
- <https://reworkcost.com/defect-escape-rate>
- <https://daily.dev/blog/defect-density-and-escape-rate-agile-metrics-guide-2024/>

_Note: 3 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\gsd-code-review

<objective>
Review source files changed during a phase for bugs, security vulnerabilities, and code quality problems.

Spawns the gsd-code-reviewer agent to analyze code at the specified depth level. Produces REVIEW.md artifact in the phase directory with severity-classified findings.

Arguments:
- Phase number (required) — which phase's changes to review (e.g., "2" or "02")
- `--depth=quick|standard|deep` (optional) — review depth level, overrides workflow.code_review_depth config
  - quick: Pattern-matching only (~2 min)
  - standard: Per-file analysis with language-specific checks (~5-15 min, default)
  - deep: Cross-file analysis including import graphs and call chains (~15-30 min)
- `--files file1,file2,...` (optional) — explicit comma-separated file list, skips SUMMARY/git scoping (highest precedence for scoping)
- `--fix` (optional) — after review completes (or if REVIEW.md already exists), auto-apply fixes found. Spawns gsd-code-fixer agent. Accepts sub-flags:
  - `--all` — include Info findings in fix scope (default: Critical + Warning only)
  - `--auto` — enable fix + re-review iteration loop, capped at 3 iterations
- Optional reviewer-lane flags (#4209) — any flag returned by `gsd_run review-lane flags` (the canonical reviewer-lane roster; e.g. `--codex`, `--agy`) requests that lane independently review the same already-resolved scope alongside the internal `gsd-code-reviewer` agent. Its findings are corroborating evidence only — `gsd-code-reviewer` alone verifies each claim against the actual source and writes REVIEW.md; there is exactly one REVIEW.md schema. No reviewer-lane flag (the default) reviews with only the internal agent, byte-for-byte unchanged from before #4209.

Output: {padded_phase}-REVIEW.md in phase directory + inline summary of findings
</objective>

<execution_context>
To load this command's workflow spec: check for `.claude/gsd-core/workflows/code-review.md` relative to the current working directory first (project-local); if it is not there, fall back to `~/.claude/gsd-core/workflows/code-review.md` (the global install). If neither file exists, stop — a workflow spec is required and none was found.
</execution_context>

<context>
Phase: 2 --ws decomp (first positional argument is phase number)

Optional flags parsed from 2 --ws decomp:
- `--depth=VALUE` — Depth override (quick|standard|deep). If provided, overrides workflow.code_review_depth config.
- `--files=file1,file2,...` — Explicit file list override. Has highest precedence for file scoping per D-08. When provided, workflow skips SUMMARY.md extraction and git diff fallback entirely.

Context files (CLAUDE.md, SUMMARY.md, phase state) are resolved inside the workflow via `gsd-tools query init.phase-op` and delegated to agent via `<required_reading>` blocks.
</context>

<process>
This command is a thin dispatch layer. It parses arguments and delegates to the workflow.

Execute end-to-end.

The workflow (not this command) enforces these gates:
- Phase validation (before config gate)
- Config gate check (workflow.code_review)
- File scoping (--files override > SUMMARY.md > git diff fallback)
- Empty scope check (skip if no files)
- Agent spawning (gsd-code-reviewer)
- Result presentation (inline summary + next steps)
</process>

- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 960.3 s
- **Errors during run:** 11
- **Started at:** 2026-09-30T02:50:30Z
- **Module version:** deep_research 0.3.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 9 dropped as not operator-actionable (relevance: rated)
- **E1 decomposition:** 4/5 axes searched (BOUNDARY, EVIDENCE, MECHANISM, TRANSFERABILITY)  — SHORTFALL: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY; only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY
- **E2 landscape:** A_MEASURED×2, B_ACADEMIC×2, C_PRACTITIONER×3, D_VENDOR×1, UNKNOWN×18 · 0 question(s) refused as vendor-only · 1 learning(s) killed by the coverage gate
- **E3 reality:** OBSERVED 2, VERIFIED 1, DERIVED 5 · 3 label(s) demoted by the evidence gates
- **E4 contradictions:** 2 unresolved conflict(s) (detector: checked)

<details>
<summary>Source landscape per question</summary>

- `THIN` / MEDIUM [EVIDENCE] — 5 source(s), families A_MEASURED, UNKNOWN — _What measured data exists on how many real defects automated reviewers catch in a set of c_
- `THIN` / MEDIUM [EVIDENCE] — 3 source(s), families B_ACADEMIC, UNKNOWN — _When researchers plant known bugs into real code changes and hand them to automated review_
- `COVERED` / HIGH [BOUNDARY] — 5 source(s), families A_MEASURED, C_PRACTITIONER, UNKNOWN — _What happens to code quality when an automated reviewer is allowed to fix its own findings_
- `UNCLASSIFIED` / LOW [MECHANISM] — 4 source(s), families UNKNOWN — _Why does a model that is asked to fix a reviewer's finding so often make the warning disap_
- `UNCLASSIFIED` / LOW [TRANSFERABILITY] — 4 source(s), families UNKNOWN — _Why does reviewing only the files changed in a unit of work miss defects that come from ho_
- `COVERED` / HIGH [EVIDENCE] — 5 source(s), families B_ACADEMIC, C_PRACTITIONER, D_VENDOR, UNKNOWN — _How often do defects that escape code review originate in code the change did not touch, s_

</details>
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.researchgate.net/publication/380346907_Hunting_b...': page-fetch: https://www.researchgate.net/publication/380346907_Hunting_bugs_Towards_an_automated_approach_to_identifying_which_change_caused_a_bug_through_regression_testing: HTTP Error 403: Forbidden`
- `fetch_page 'https://dl.acm.org/doi/10.1007/s10664-024-10479-z...': page-fetch: https://dl.acm.org/doi/10.1007/s10664-024-10479-z: HTTP Error 403: Forbidden`
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `learning dropped (landscape gate): `
- `epistemic demoted OBSERVED -> DERIVED: OBSERVED claims a measured datum but neither the learning nor its evidence carries a quantity — demoted to DERIVED`
- `decomposition narrow: only 1 axis/axes covered (MECHANISM) — minimum 3; missing: EVIDENCE, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`
- `fetch_page 'https://www.sciencedirect.com/science/article/pii/S016953471...': page-fetch: https://www.sciencedirect.com/science/article/pii/S0169534714001049: HTTP Error 403: Forbidden`
- `fetch_page 'https://www.c-sharpcorner.com/article/unit-of-work-design-pa...': page-fetch: https://www.c-sharpcorner.com/article/unit-of-work-design-pattern-with-ef-core: HTTP Error 403: Forbidden`
- `epistemic demoted VERIFIED -> DERIVED: VERIFIED claims provenance the landscape cannot establish — no source behind it resolved to a known family; capped at DERIVED`
- `decomposition narrow: only 1 axis/axes covered (EVIDENCE) — minimum 3; missing: MECHANISM, BOUNDARY, COUNTEREXAMPLE, TRANSFERABILITY`

</details>
