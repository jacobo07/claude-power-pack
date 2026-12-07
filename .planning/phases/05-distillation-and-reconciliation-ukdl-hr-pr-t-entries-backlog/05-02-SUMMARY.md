---
phase: 05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog
plan: 02
subsystem: testing
tags: [distillation, ukdl, recall, gate, mutants]
requires:
  - phase: 05-01
    provides: tools/test_hfpe_distillation.py tracer, saved ukdl baseline
  - phase: 04-flywheel-cycle
    provides: tripwire HOME, recall_run, title_is_entry, mutant helpers
provides:
  - vault/knowledge_base/ukdl-universal.md (ten distilled HR, PR and T entries appended at the tail)
  - .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-DISTILLATION.md (candidate table, duplicate probe)
  - tools/test_hfpe_distillation.py (distillation legs, copy control, mutants M1-M6)
affects: [05-03, 05-05]
requirements: [HF-22, HF-18]
actuals:
  tokens: 13788
  tasks: 3
  commits: 3
plan_head_before: c5b4e353c2c88e25e7c247154a35fe6d593fe44f
tech-stack:
  added: []
  patterns: [duplicate probe through the real recall path before an append, token-exact title assertion, mutant counted only when the named leg returns FAIL for the planted reason]
key-files:
  created: [.planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-DISTILLATION.md]
  modified: [vault/knowledge_base/ukdl-universal.md, tools/test_hfpe_distillation.py]
key-decisions:
  - "Ten of twelve candidates are ADDED; C05 and C12 are NOT_PROMOTED as duplicates of T-PRODUCERLESS-FIELD-001 and P-DONE-GATE-FIVE-STATES-001, each in the observed top five of a recorded paraphrase"
  - "The ledger changes by one append only; the original 988221 bytes stay an exact prefix with the saved hash"
status: complete
completed: 2026-12-05
---

# Phase 5 Plan 02: Distilled UKDL entries Summary

Ten generic HR, PR and T entries distilled from the mission were appended once to the universal ledger after a recorded duplicate probe of twelve candidates; every recorded paraphrase of every added entry reaches its entry by token-exact title through the recall module, and six planted corruptions are each observed red.

Scope of the claim: recall-module level and repository files at the working tree. Nothing here says what any session loads (D-07).

## Commits

The `commits: 3` in the frontmatter is the measured count of code commits before this summary commit (`git rev-list --count c5b4e353c..HEAD` at write time), the same convention as plan 05-01.

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 76a3889d9 | docs(05-02): record the distillation candidates and the duplicate probe |
| 2 | ec984abb0 | test(05-02): add the distillation recall and append legs, red until the entries exist |
| 3 | 0ec43520c | feat(05-02): append the distilled HR, PR and T entries to the ledger |
| 3 | this commit | docs(05-02): record the distillation entries |

## Candidates

Probe: a fresh recall index (193 files, 2882 chunks before the append, 2893 after) built under a temporary home, queried with two paraphrases per candidate, top five hit titles recorded in 05-DISTILLATION.md (84 OBSERVED lines).

ADDED (10), by class:

- HR (1): HR-ACTIVITY-IS-NOT-VALUE-001
- PR (5): PR-APPLICABILITY-BY-ACTUAL-SURFACE-001, PR-CANDIDATE-OBLIGATION-INERT-UNTIL-PROMOTION-001, PR-RUN-ALL-PHASE-GATES-TOGETHER-AT-CLOSE-001, PR-VERIFY-COMMANDS-STAY-INSIDE-THE-WORKTREE-001, PR-PUBLIC-REPO-DOWNSTREAM-EVIDENCE-IDS-ONLY-001
- T (4): T-REFUSAL-AT-ONE-WRITE-PATH-IS-ADVISORY-001, T-SURVIVING-MUTANT-IS-A-GATE-GAP-001, T-GATE-ON-A-SHARED-FILE-STAT-IS-FLAKY-001, T-ONE-LINE-BULLET-IS-NOT-A-RETRIEVABLE-LESSON-001

NOT_PROMOTED (2):

- C05 PR-PROBE-FOR-A-LIVE-PRODUCER-BEFORE-A-CONSUMER-001: duplicate_of=T-PRODUCERLESS-FIELD-001 (rank 1 for the second C05 paraphrase)
- C12 HR-UNOBSERVABLE-IS-UNKNOWN-NOT-PASS-001: duplicate_of=P-DONE-GATE-FIVE-STATES-001 (rank 1 for the second C12 paraphrase)

Class floor kept: HR 1, PR 5, T 4 ADDED. UNSOURCED rows: 0.

## Gate counter lines observed

- Task 2, entries absent (`J/t2-red.log`): `DIST_PASS=21/24 FAIL=3 UNKNOWN=0`, exit 1. FAIL on V-DIST-LEDGER-APPEND (tail_bytes=0, 10 ids missing), V-DIST-RECALL-ADDED (0 of 20 paraphrases reach their entry) and V-DIST-HF-DISPOSITIONS (owned by plan 05-03). Table, floor, hygiene, duplicate-cites and negative legs OK.
- Task 3, entries appended (`J/t3.log`): `DIST_PASS=30/31 FAIL=1 UNKNOWN=0`, exit 1. The only FAIL is V-DIST-HF-DISPOSITIONS. V-DIST-LEDGER-APPEND OK (prefix intact, 10 expected, 10 found, none missing, extra or duplicated), V-DIST-RECALL-ADDED OK (20 of 20 paraphrases reach their entry by title), V-DIST-RECALL-NEG OK (3 queries, 0 entry leaks, control planted flagged 1, clean flagged 0), V-DIST-DUP-CITES OK, V-DIST-COPY-CONTROL OK.
- Append-only check: the first 988221 bytes of the new ledger hash to d0e604e08c617afde264d9caf3786b9c24e127c53801824e6d59ea49c12bab56, equal to the saved baseline; `git diff --numstat` shows 183 insertions and 0 deletions for the ledger.

## Mutants (D-08)

Each applied to a temporary copy, real files untouched, each `RED observed` against the named leg with verdict FAIL for the planted reason (13 `RED observed` lines in the whole gate run, 7 carried from plan 05-01):

- M1 the block of HR-ACTIVITY-IS-NOT-VALUE-001 cut out: V-DIST-RECALL-ADDED, 2 of 2 of its paraphrases missed, 0 other entries missed.
- M2 the same id renamed with a suffix, body kept: V-DIST-RECALL-ADDED, 2 of 2 missed. On the same hits a presence-only assertion and a bare prefix assertion both stay green (presence_only=pass prefix_only=pass); only the token-exact title assertion turns red.
- M3 its retrieval terms scrubbed with the id token kept (49 replacements): V-DIST-RECALL-ADDED, 2 of 2 missed.
- M4 one byte inside the original ledger prefix changed: V-DIST-LEDGER-APPEND.
- M5 a duplicate_of replaced by an id absent from the ledger: V-DIST-DUP-CITES.
- M6 every HR row removed from the table copy: V-DIST-CLASS-FLOOR.
- Copy control: the unmodified ledger copy keeps recall-added and append green.

## Decisions followed

D-01 hermetic (the gate imports the Phase 4 gate first; probes ran under that temporary home), D-03 unknown stays UNKNOWN (no carried row converted), D-04 duplicate probe then one append, D-07 claim scope, D-08 controls and mutants, D-09 privacy (entries and record carry ids, repository paths of this repository, counts and verdicts only; a scan of the appended text for source paths, downstream names and claim-scope phrases found only the gate file name), D-10 no new subsystem and no liveness registration.

## Owner commands (recorded, not run)

Run by the Owner against the real home, never by this plan:

- Seal the HR entry through the hard-rule compiler: `python3 tools/bug_to_hardrule.py` for HR-ACTIVITY-IS-NOT-VALUE-001.
- Refresh the shared recall index so a live session can retrieve the new entries: `python3 -B modules/gsd_x/recall.py --refresh`.

## Deviations from Plan

1. **[Rule 1 - source correction] Five candidates cite a different committed source than the plan named.** Probing the text showed that the named files did not carry the claim: C06 is sourced from the phase 1 plan 03 summary (two mutants survived the first run), C07 from the phase 2 plan 04 summary (the shared-ledger stat flake), C10 from the phase 2 plan 02 summary (verify commands began by changing into the shared checkout), C08 from the phase 4 plan 01 summary (record-only variant 0 of 4 by title; the phase 4 evidence file does not carry that sentence, so the entry origin line was corrected before the append) and C09 from the phase 4 evidence file. The table cites the real source of each.
2. **[Rule 3 - blocking] An untracked file cannot be committed by pathspec alone.** The distillation record was staged with `git add <path>` for that one path, then committed with `git commit -F <file> -- <path>`.
3. **Probe round 2 for C05.** The first pair of paraphrases did not return the existing producer entry; a second pair, written in the words of the symptom, did (rank 1). The first pair is superseded and the fact is stated in the record. No other candidate needed a second round.
4. **The near-miss and unrelated negative queries** are constants chosen before any entry existed and were not reworded after the append; none returned an added entry.

No fix attempts beyond the above were needed. `git diff --diff-filter=D` between the plan base and HEAD lists no deleted file.

## Known Stubs

None.

## Threat Flags

None. The gate reads committed files, a read-only `git show` of the base ledger revision and a recall index under a temporary home; it has no network access.

## Self-Check: PASSED

- 05-DISTILLATION.md, 05-02-SUMMARY.md, tools/test_hfpe_distillation.py and vault/knowledge_base/ukdl-universal.md exist; commits 76a3889d9, ec984abb0 and 0ec43520c exist on the branch with the planned subjects.
- The gate exits 1 with exactly one FAIL (V-DIST-HF-DISPOSITIONS), 13 `RED observed` lines.
- STATE.md, ROADMAP.md and the Orca X worktree untouched.
