# HFPE mission handoff (human-first value realization)

Spec: `vault/specs/human-first-value-realization.md`. Phase packet: `vault/specs/HFPE-PHASES.md`. Epic and dispositions: `vault/backlog/2026-12-04_human-first-product-experience.md` (section 6, carried rows in 6.1).

Ids, paths, counts and verdicts only. Every statement below is read from a committed file or from the output of a gate named here.

## Scope and claim

Everything in this document is observed at the repository level and at the recall-module and script level over committed content; it says nothing about what a session loads at its prompt.

## Phase verdicts (as recorded)

| Phase | Verdict | Record |
| --- | --- | --- |
| 1 CPP contract and applicability | passed (7 of 7 must-haves) | `.planning/phases/01-cpp-contract-and-applicability-hf-01-04-capability-contract/01-VERIFICATION.md` |
| 2 Tower candidate and inheritance | passed (6 of 6 must-haves) | `.planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-VERIFICATION.md` |
| 3 Orca X reference slice | human_needed, accepted as an end state (6 of 7 verified, 1 partial by accepted design) | `.planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-VERIFICATION.md` |
| 4 Flywheel cycle | human_needed, accepted as an end state (7 of 7 verified) | `.planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-VERIFICATION.md` |
| 5 Distillation and reconciliation | recorded by plan 05-05: gate `tools/test_hfpe_distillation.py` in final mode exits 2 with no FAIL and exactly one UNKNOWN (the independent fresh-agent run); epic NOT COMPLETE (ACCEPTED 2, PARTIAL 9, OPEN 12, BLOCKED 2); pilot HF-20 BLOCKED; evidence in `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-EVIDENCE.md` | `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/` |

Epic status per the dispositions section: NOT COMPLETE (ACCEPTED=2 PARTIAL=9 OPEN=12 BLOCKED=2 NOT_APPLICABLE=0 UNKNOWN=0 of 25). The epic is never declared complete by this mission.

## Live in the repository versus Owner-pending

Live (committed):

- the capability contract `vault/capability_runtime/contracts/human_first_value.json` with the classifier `modules/capability_runtime/human_first.py` and the receipt verifier `modules/capability_runtime/value_receipt.py`;
- the tower candidate tier `vault/tower/candidates/human_first_value.json`, inert until a recorded promotion;
- the lessons: the ledger entries listed under Lessons below, in `vault/knowledge_base/ukdl-universal.md`;
- the gates listed under Gates below.

Owner-pending (nothing in this mission ran these against the real home; each line is generated and exercised under a temporary home, and each is a decision of the Owner):

| Tag | What it does | Where the exact line is |
| --- | --- | --- |
| bus | publishes the Phase 4 finding to the findings bus | `.planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-EVIDENCE.md` |
| recall | refreshes the shared recall index and queries one paraphrase | the same Phase 4 evidence file |
| fd07 | runs the FD-07 deposit and the promotion step | the same Phase 4 evidence file |
| hr-seal | seals the added hard-rule entry into the inline hard-rule block (an Owner action under HR-001) | recorded by plan 05-05 in the Phase 5 evidence file; the pointer is appended to this file then |
| issue-26 | posts the drafted comment on issue 26 | `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-COMMENTS.md` |
| issue-15 | posts the drafted comment on issue 15 | the same comments file |
| hook-register | registers the recall prompt hook and the publish hook in the home settings | recorded by plan 05-05 in the Phase 5 evidence file; the Phase 4 residual is in the Phase 4 evidence file |

This file copies none of those command lines (D-02): each is read from its evidence file, where it carries its own writes and expects note. The comments carry a repository-slug placeholder and must be posted only after the Owner has confirmed what issue 15 asks for; their identity is recorded there as UNKNOWN.

Phase 5 evidence pointer: `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-EVIDENCE.md` holds the hr-seal, recall, issue-26, issue-15 and hook-register lines (each with writes and expects), the regression and liveness comparison, the carried rows by name, and the not-done list.

## Carried by name (epic section 6.1)

- DEFERRED rows, eleven: OX-HF-05, OX-HF-06, OX-HF-07, OX-HF-11, OX-HF-12, OX-HF-13, OX-HF-14, OX-HF-15, OX-HF-16, OX-HF-17, OX-HF-18 (reasons as recorded in 6.1: NEEDS_RESULT_SURFACE_UI, PREEMPTION_RULE, NEEDS_LIVE_PRODUCER, PRIORITY_P1_P2).
- UNKNOWN rows: OX-HF-04 and OX-HF-08, reason NEEDS_REAL_DEVICE (the check could not observe a real device, so it does not say pass).
- The OX-HF-10 real leg: PARTIAL, reason NO_LIVE_PRODUCER (no code in the product writes the field that a real effect receipt would set).
- Receipt verdict: NO_PRODUCER.

The OX-HF ids are the downstream numbering and are not mapped onto the HF ids.

## Pilots

- HF-19, the reference slice: observed at the mechanism level only (Phase 3 evidence, `.planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-EVIDENCE.md`).
- P5, HF-20, the second-family pilot: BLOCKED until the Owner names a product (D-03, D-10). No second-family work was started, and HF-24 stays BLOCKED behind it.

## Gates

Each gate prints one counter line and sets an exit code. Run each from the repository root under a temporary home (`HOME` and `USERPROFILE` pointing at an empty directory), with `python3 -B`. The two environment variables `HFPE_ORCAX_WORKTREE=/home/kobii/missions/hfpe-orcax-reference-slice` and `HFPE_ORCAX_BASE=60dfe963bca94e1219fdbe27133147837c2c0928` are optional inputs for the gates that read the downstream clone; without them the link legs report UNKNOWN and the gate exits 2 (Phase 4 observed this).

| Gate file | Counter line observed | Source of the observation |
| --- | --- | --- |
| `tools/test_human_first_value.py` | HF_PASS=70/71 in Phase 4 (one standing liveness leg), HF_PASS=71/71 in plan 05-03 | Phase 4 evidence; 05-03 summary |
| `tools/test_tower_hf_candidate.py` | TCAND_PASS=61/61 | plan 05-01 baselines |
| `tools/test_orcax_reference_slice.py` | OXRS_PASS=17/17 FAIL=0 UNKNOWN=0 (with both variables) | Phase 4 evidence |
| `tools/test_hfpe_flywheel.py` | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 (with both variables) | Phase 4 evidence; 05-03 summary |
| `tools/test_hfpe_distillation.py` | DIST_PASS=50/50 FAIL=0 UNKNOWN=0 at plan 05-03; from plan 05-04 exit 2 with FAIL=0 and exactly one UNKNOWN leg, V-DIST-FRESH-INDEP | 05-03 and 05-04 summaries |
| `tools/test_ceps_closed_loop.py` | CEPS_PASS=10/10 | Phase 4 evidence |
| `tools/test_ceps_full_cycle.py` | CYCLE_PASS=false with V-FULL-7 and V-FULL-8 failing (the test runner package is absent on this host; present in the baseline too) | Phase 4 evidence |

The distillation gate reads exit 2 by design until an independent run is recorded; that is the honest state, not a defect.

## Lessons

Added to `vault/knowledge_base/ukdl-universal.md` by plan 05-02 (candidate table and duplicate probe in `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-DISTILLATION.md`):

- HR: HR-ACTIVITY-IS-NOT-VALUE-001
- PR: PR-APPLICABILITY-BY-ACTUAL-SURFACE-001, PR-CANDIDATE-OBLIGATION-INERT-UNTIL-PROMOTION-001, PR-RUN-ALL-PHASE-GATES-TOGETHER-AT-CLOSE-001, PR-VERIFY-COMMANDS-STAY-INSIDE-THE-WORKTREE-001, PR-PUBLIC-REPO-DOWNSTREAM-EVIDENCE-IDS-ONLY-001
- T: T-REFUSAL-AT-ONE-WRITE-PATH-IS-ADVISORY-001, T-SURVIVING-MUTANT-IS-A-GATE-GAP-001, T-GATE-ON-A-SHARED-FILE-STAT-IS-FLAKY-001, T-ONE-LINE-BULLET-IS-NOT-A-RETRIEVABLE-LESSON-001
- From Phase 4: T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001

Two candidates were not promoted because existing entries already state them: T-PRODUCERLESS-FIELD-001 and P-DONE-GATE-FIVE-STATES-001.

## Next actions, in order

1. Run the Owner commands (bus, recall, fd07, hr-seal) and register the two hooks, each from its evidence file.
2. Decide whether to schedule a device run for the two UNKNOWN rows OX-HF-04 and OX-HF-08.
3. Decide whether to add a producer for the receipt verdict NO_PRODUCER, so the OX-HF-10 real leg can be observed.
4. Name a product for HF-20 (the blocked second-family pilot), or leave P5 blocked.
5. Run the independent fresh-agent test from `.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-FRESH-AGENT-BRIEF.md` and record its result in `05-FRESH-AGENT-RESULT.md` in that directory, written by the independent agent or the Owner.
6. Confirm what issue 15 asks for, then post the two comments from the comments file.
7. Never close an issue or declare the epic complete without the missing evidence.

## Limits

- The independent-agent leg is an attestation. The gate checks the structure of the record and its prompt hash; it cannot prove that the run was independent or who wrote the record. Until a record exists the leg reads UNKNOWN, and a missing run is never a pass.
- The scripted fresh legs run a fresh process over an export of committed content with its own empty home. They show that the recall module and the applicability engine of that export find the capability and the lessons from ordinary prompts. They do not show what a live session loads.
- The retrievability of a lesson is observed per entry, by an exact title, over the recall module only.
