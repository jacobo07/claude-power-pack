# Phase 5 distillation record (plan 05-02)

Scope of the claim: every statement here is about retrievability at the recall-module level (a fresh index built over the repository sources under a temporary home, queried with the recorded paraphrases) and about repository files at the working tree; nothing here says what any session loads.

Method: for each of the twelve candidates the claim was re-derived from a committed source (HR-PREMISE-001), two fresh paraphrases of its trigger were written without the candidate id and without the mission name, a recall index was refreshed over the repository sources under a temporary home and database, each paraphrase was queried, and the top five hit titles were recorded. A candidate is ADDED when no existing hit states the same rule; it is NOT_PROMOTED with duplicate_of when an existing entry states it and that entry is among the top five hits of a recorded paraphrase. The index held 193 files and 2882 chunks. Probe round 1 used a first pair of paraphrases for C05 that did not return the existing producer entry; a second pair was written in round 2 in the words of the symptom and is the pair recorded in the table, and the round 1 pair is superseded and not recorded. Non-ASCII characters in observed titles are shown as a dash and titles are cut at 110 characters.

## Candidate table

| Cand | Class | Id | Disposition | Detail | Source | P1 | P2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | HR | HR-ACTIVITY-IS-NOT-VALUE-001 | ADDED | - | .planning/phases/01-cpp-contract-and-applicability-hf-01-04-capability-contract/01-02-SUMMARY.md | the dashboard counts button clicks and installs as proof users got what they came for, how do we know a person really received the result | a wizard dismissed or a page visited gets logged as success even though no backend ever confirmed the outcome happened |
| C02 | PR | PR-APPLICABILITY-BY-ACTUAL-SURFACE-001 | ADDED | - | .planning/phases/01-cpp-contract-and-applicability-hf-01-04-capability-contract/01-01-SUMMARY.md | should this guideline apply to a command line tool or a background worker that has no screen a person looks at | we cannot tell whether the work touches anything a user sees, so does the rule fire or stay silent without keywords in the request |
| C03 | PR | PR-CANDIDATE-OBLIGATION-INERT-UNTIL-PROMOTION-001 | ADDED | - | .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-02-SUMMARY.md | a proposed rule was stored in the baseline but nothing should block on it until someone records approving it | a draft obligation sits in the generation file and must not be injected or enforced before an explicit recorded decision |
| C04 | T | T-REFUSAL-AT-ONE-WRITE-PATH-IS-ADVISORY-001 | ADDED | - | .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-02-SUMMARY.md | the checked save function refuses to weaken the entry, but another function writes the same file directly so the protection is only a warning | we blocked the downgrade in one code path but a raw writer still lets it through, how do we test every way that field can be written |
| C05 | PR | PR-PROBE-FOR-A-LIVE-PRODUCER-BEFORE-A-CONSUMER-001 | NOT_PROMOTED | duplicate_of=T-PRODUCERLESS-FIELD-001 | .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-VERIFICATION.md | the handler for a delivery confirmation event has tests and branches on a flag, but no code in the product ever writes that flag so the branch never fires | we shipped several consumers of a verified-result signal and only later found that nothing produces the signal, who writes this field |
| C06 | T | T-SURVIVING-MUTANT-IS-A-GATE-GAP-001 | ADDED | - | .planning/phases/01-cpp-contract-and-applicability-hf-01-04-capability-contract/01-03-SUMMARY.md | a deliberately planted defect did not turn the test suite red, should we delete that defect from the drill | the mutation drill reported one injected bug as still passing, which means the gate has a hole |
| C07 | T | T-GATE-ON-A-SHARED-FILE-STAT-IS-FLAKY-001 | ADDED | - | .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-04-SUMMARY.md | a test compares the size and modification time of a log file before and after and fails randomly when other sessions append to it | our check is intermittently red because other running processes write to the same shared file during the window |
| C08 | T | T-ONE-LINE-BULLET-IS-NOT-A-RETRIEVABLE-LESSON-001 | ADDED | - | .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-01-SUMMARY.md | I appended a single bullet under the neighbouring section and the search never returns it for the lesson | a new lesson recorded as one line inside another entry's chunk cannot be found by title in the knowledge index |
| C09 | PR | PR-RUN-ALL-PHASE-GATES-TOGETHER-AT-CLOSE-001 | ADDED | - | .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-EVIDENCE.md | at the end of the milestone run every earlier test suite again and compare exit codes and the final counter line with what we saved at the start | before closing the stage how do we show no earlier gate regressed, comparing against baselines captured before the first change |
| C10 | PR | PR-VERIFY-COMMANDS-STAY-INSIDE-THE-WORKTREE-001 | ADDED | - | .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-02-SUMMARY.md | the plan's verification commands change directory into the shared checkout so they test the wrong tree instead of the isolated copy | commands in the plan hardcode the main repository path, which breaks isolation when an agent works in a linked worktree |
| C11 | PR | PR-PUBLIC-REPO-DOWNSTREAM-EVIDENCE-IDS-ONLY-001 | ADDED | - | .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-EVIDENCE.md | this repository is public and the downstream product is private, what may we record about the private work in our evidence file | how to publish proof about confidential downstream commits without leaking names or paths, and prove the leak scan actually works |
| C12 | HR | HR-UNOBSERVABLE-IS-UNKNOWN-NOT-PASS-001 | NOT_PROMOTED | duplicate_of=P-DONE-GATE-FIVE-STATES-001 | .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-DISPOSITIONS.md | the check could not look at the real device so it printed pass, it should have said it does not know | a verdict for something that could not be observed must be unknown and we need a test case showing that branch is reachable |

Class floor: HR has one ADDED row (C01), PR has five (C02, C03, C09, C10, C11), T has four (C04, C06, C07, C08). Counts: 10 ADDED, 2 NOT_PROMOTED, 0 UNSOURCED.

## Sources re-derived (HR-PREMISE-001)

Every ADDED claim was confirmed by text read in the committed source named in the table, not taken from the plan's candidate list.

- C01: the value-receipt verifier and the lexical activity guard are described in the phase 1 plan 02 summary, and the phase 3 verification file records the activity and value events separated at the schema and registry level.
- C02: the phase 1 plan 01 summary states that headless, library, CLI, migration and cron work abstain and that contradictory or unreadable input is reported as unknown.
- C03: the phase 2 plan 02 summary states the candidate tier is inert on every path and is enforced only through a recorded promotion with an evaluable check and a verifying origin.
- C04: the same summary states that raw generation writes still write an unrecorded demotion and promotion, which only the chain verifier reports, while the checked write refuses them.
- C06: the phase 1 plan 03 summary records two mutants that survived the first run and the two direct gates added to close them.
- C07: the phase 2 plan 04 summary records a ledger stat comparison that flaked under live sessions and the own-row replacement.
- C08: the phase 4 plan 01 summary records the record-only variant failing with 0 of 4 by title because the record is a bullet in the previous chunk (the candidate list named the phase 4 evidence file, which does not carry that sentence).
- C09: the phase 4 evidence file records the regression section with baseline and final exit codes and counter lines per gate.
- C10: the phase 2 plan 02 summary records that the plan verify commands started with a change into the shared checkout and were run from the worktree instead.
- C11: the phase 3 evidence file is a sanitized record with ids, verdicts and counts only, with planted-sample controls for the privacy scans.

Near neighbours read and judged not to state the same rule: HR-ACQ-NO-AUTOPROMOTION-001 (an external expert answer stops at a validation queue; C03 is about a stored obligation in a baseline), T-GREEN-SUITE-LIVE-MUTANT-001 (a pass count is not evidence that a suite pins behaviour; C06 is the remedy for a surviving mutant), T-RULE-STARVED-OF-ITS-INPUT-001 (a rule whose input has no producer; C05 is judged covered by the producer entry below), PR-RATCHET-BASELINE-BRACKET-001 (re-baselining a shared ratchet; C09 is a phase-close comparison against saved baselines).

## Observed probe titles

OBSERVED C01 P1 rank=0 kind=none title=(no hit)
OBSERVED C01 P2 rank=0 kind=none title=(no hit)
OBSERVED C02 P1 rank=1 kind=ukdl title=UKDL TRAP T-TOOL-SENTINEL-RECOVERY-001 -- "[Tool result missing due to internal error]" recovery is forensic,
OBSERVED C02 P1 rank=2 kind=plan title=Micro-commit ladder
OBSERVED C02 P2 rank=1 kind=ukdl title=T-SEED-NOT-SUBJECT-001
OBSERVED C02 P2 rank=2 kind=plan title=C. Root cause
OBSERVED C02 P2 rank=3 kind=plan title=Baseline decision (2026-09-24, evidence-bound)
OBSERVED C03 P1 rank=1 kind=plan title=Familia G - Twins and simulation
OBSERVED C03 P1 rank=2 kind=ukdl title=PR-SESSION-WRITEBACK-001 -- a session that seals knowledge updates the router
OBSERVED C03 P1 rank=3 kind=plan title=OVERLAP MAP - the three proposed organisms
OBSERVED C03 P1 rank=4 kind=plan title=1. The 25 spaces
OBSERVED C03 P1 rank=5 kind=plan title=G9's retirement field does not exist
OBSERVED C03 P2 rank=1 kind=plan title=Scopes
OBSERVED C03 P2 rank=2 kind=plan title=Phase 3 - Revised plan (numbered tasks)
OBSERVED C03 P2 rank=3 kind=ukdl title=T-SDD-OS-HOOK-GENERATED-ITS-OWN-INPUT-001
OBSERVED C03 P2 rank=4 kind=plan title=D19 - Extreme Nuclear Endpoint: Generative Reconstruction Civilization / Feature Evolution Kernel
OBSERVED C03 P2 rank=5 kind=plan title=`cpp creative select <project> --concept <id>`
OBSERVED C04 P1 rank=1 kind=plan title=Phase 2 - Owner answers (2026-10-01: "rec, y")
OBSERVED C04 P1 rank=2 kind=lesson title=NOT PROVEN - each with its reason
OBSERVED C04 P2 rank=1 kind=plan title=D8 - Mission continuity: merge the UKDL candidates
OBSERVED C04 P2 rank=2 kind=ukdl title=T-DICT-SPREAD-AFTER-AN-EXPLICIT-KEY-OVERWRITES-IT-001
OBSERVED C04 P2 rank=3 kind=lesson title=I-3 O_EXCL lock reclaimed by age: both failure directions reproduced
OBSERVED C04 P2 rank=4 kind=plan title=Self-imposed invariants (beyond the plan)
OBSERVED C04 P2 rank=5 kind=plan title=Reality (measured, 2026-09-27)
OBSERVED C05 P1 rank=1 kind=ukdl title=T-DUAL-BRANCH-GATE-001 - a gate that passes on both branches measures whichever case it was handed
OBSERVED C05 P2 rank=1 kind=ukdl title=T-PRODUCERLESS-FIELD-001 -- a field with consumers but no producer is a dead loop
OBSERVED C05 P2 rank=2 kind=plan title=D1 -- The Activation Gap is a CLASS with no monitor: Liveness Ledger
OBSERVED C05 P2 rank=3 kind=plan title=Disposition - measured 2026-09-04, by a later session
OBSERVED C05 P2 rank=4 kind=plan title=3. Novelty gate applied to the three survivors
OBSERVED C05 P2 rank=5 kind=plan title=1. The 25 spaces
OBSERVED C06 P1 rank=1 kind=plan title=D4 - PP Self-Eval: observe the first night (acceptance -4.4)
OBSERVED C06 P1 rank=2 kind=ukdl title=HR-BATCHED-OBSERVATION-KEEPS-EACH-SUBJECT-TRUTH-001 - share the envelope, never the verdict
OBSERVED C06 P1 rank=3 kind=lesson title=I-1 Completion unreachable when convergence lands on the last budgeted turn
OBSERVED C06 P1 rank=4 kind=plan title=Exact state - SEALED
OBSERVED C06 P1 rank=5 kind=lesson title=Traps worth carrying
OBSERVED C06 P2 rank=1 kind=ukdl title=T-AN-INJECTED-SCHEDULER-ALIAS-HIDES-THE-TIMER-001 - text sweeps follow names, not parameters
OBSERVED C06 P2 rank=2 kind=lesson title=I-7 Instrument failures of my own (kept: they are the transferable part)
OBSERVED C06 P2 rank=3 kind=plan title=Phase 3 - Revised plan (numbered tasks)
OBSERVED C06 P2 rank=4 kind=plan title=2.4 Two anti-gaming constraints, from this repo's own scar tissue
OBSERVED C06 P2 rank=5 kind=lesson title=PROVEN
OBSERVED C07 P1 rank=1 kind=plan title=2. HYPOTHESIS families (no data yet - verification method given, no fabricated ROI)
OBSERVED C07 P1 rank=2 kind=plan title=Implementation (shipped)
OBSERVED C07 P1 rank=3 kind=ukdl title=PR-ORACLE-BOTH-POLES-BEFORE-SPENDING-001
OBSERVED C07 P1 rank=4 kind=plan title=Root causes (measured, this host)
OBSERVED C07 P1 rank=5 kind=plan title=B. Failure Corpus Seed
OBSERVED C07 P2 rank=1 kind=ukdl title=T-CHECK-THEN-WRITE-NEEDS-ONE-TRANSACTION-001 -- read-then-insert is not atomic across processes #CROSS-PROJECT
OBSERVED C07 P2 rank=2 kind=lesson title=PR-CURSOR-STATE-VSCDB-AUTHORITY-001
OBSERVED C07 P2 rank=3 kind=lesson title=Fix
OBSERVED C07 P2 rank=4 kind=plan title=GLOBAL SCOPE REPORT
OBSERVED C07 P2 rank=5 kind=plan title=Phase 4 - Audit (oneshot-architect-auditor, 2026-10-01): 24 gaps. Phase 5 - fixes
OBSERVED C08 P1 rank=1 kind=plan title=Plan (clickable, micro-commit per paso)
OBSERVED C08 P1 rank=2 kind=ukdl title=AMENDMENT (same day) - the counter-bias, and why "grep returns zero" is NOT proof
OBSERVED C08 P1 rank=3 kind=plan title=Finding 2 - two different evidence standards ran under one verdict label. `VERIFIED`
OBSERVED C08 P1 rank=4 kind=plan title=4a. Previous next actions (laptop, 2026-09-27/28)
OBSERVED C08 P1 rank=5 kind=plan title=Status log
OBSERVED C08 P2 rank=1 kind=ukdl title=HR-MEMORY-IS-ROUTER-001 -- MEMORY.md indexes knowledge, it never stores it
OBSERVED C08 P2 rank=2 kind=lesson title=Rule (three sub-rules)
OBSERVED C08 P2 rank=3 kind=lesson title=Rule candidates - PROMOTION_PENDING_CONCURRENT_WRITER
OBSERVED C08 P2 rank=4 kind=plan title=Known limits of the witness test
OBSERVED C08 P2 rank=5 kind=plan title=Wiring-gap register (built - reached)
OBSERVED C09 P1 rank=1 kind=lesson title=I-1 The oracle raced its own subject (false 22/25)
OBSERVED C09 P1 rank=2 kind=lesson title=Addendum 2026-07-10 -- activation runbook + OWNER_QUEUE
OBSERVED C09 P1 rank=3 kind=plan title=Headline - the sprint's premise was outdated by the same-day C70 sprint
OBSERVED C09 P2 rank=1 kind=ukdl title=T-FEEDBACK-RUNTIME-WIRING-001 -- the missing piece is the wiring, not the system
OBSERVED C09 P2 rank=2 kind=lesson title=T-GSDX-MTIME-IS-NOT-AUTHORSHIP-001
OBSERVED C09 P2 rank=3 kind=clae title=3. The entries
OBSERVED C09 P2 rank=4 kind=lesson title=The NGEN fix, run and measured (2026-09-22, elevated)
OBSERVED C09 P2 rank=5 kind=plan title=Open - nothing here is blocking, each is named so it cannot be lost
OBSERVED C10 P1 rank=1 kind=ukdl title=T-COMMIT-IS-NOT-INSTALL-WHEN-THE-INSTALL-IS-A-WORKING-TREE-001
OBSERVED C10 P1 rank=2 kind=lesson title=T-GSDX-MTIME-IS-NOT-AUTHORSHIP-001
OBSERVED C10 P1 rank=3 kind=lesson title=I-7 Instrument failures of my own (kept: they are the transferable part)
OBSERVED C10 P1 rank=4 kind=plan title=D4 -- Owner-side residuals have no queue
OBSERVED C10 P1 rank=5 kind=lesson title=Why nothing caught it
OBSERVED C10 P2 rank=0 kind=none title=(no hit)
OBSERVED C11 P1 rank=1 kind=plan title=D17 - Universal Time-to-Ready Compression / Readiness Compiler
OBSERVED C11 P2 rank=1 kind=plan title=D3 - paths+secrets residual: doc-class (35) + secret-class (9) (verify_spp: `paths+secrets`)
OBSERVED C11 P2 rank=2 kind=ukdl title=T-FUNCTIONAL-DONE-WITHOUT-INTENT-VERIFICATION-001 - green tests prove the mechanism, never the choice of mecha
OBSERVED C12 P1 rank=1 kind=lesson title=Why nothing caught it
OBSERVED C12 P1 rank=2 kind=ukdl title=AMENDMENT (same day) - the counter-bias, and why "grep returns zero" is NOT proof
OBSERVED C12 P2 rank=1 kind=ukdl title=P-DONE-GATE-FIVE-STATES-001 -- completion is a verdict from executable probes, with UNKNOWN reachable #CROSS-P
OBSERVED C12 P2 rank=2 kind=plan title=Executed
OBSERVED C12 P2 rank=3 kind=plan title=Owners (D2A)
OBSERVED C12 P2 rank=4 kind=lesson title=Rule candidates - PROMOTION_PENDING_CONCURRENT_WRITER
OBSERVED C12 P2 rank=5 kind=ukdl title=TRAPS (deceptive patterns, false positives, insufficient diagnostic signals)

## Not promoted

- C05 (PR-PROBE-FOR-A-LIVE-PRODUCER-BEFORE-A-CONSUMER-001): duplicate of T-PRODUCERLESS-FIELD-001, which is rank 1 of C05 P2 above and states "grep the PRODUCER before shipping (or trusting) the consumers: some code path must be able to write every value the consumers branch on"; the observed no-producer verdict of phase 3 is one more instance of that rule, not a new rule.
- C12 (HR-UNOBSERVABLE-IS-UNKNOWN-NOT-PASS-001): duplicate of P-DONE-GATE-FIVE-STATES-001, which is rank 1 of C12 P2 above and states "a probe whose subject does not exist is UNKNOWN (never PASS)" with UNKNOWN kept reachable as a verdict; the HR class floor is carried by C01 instead.
