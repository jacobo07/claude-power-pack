---
phase: 04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through
plan: 04
subsystem: flywheel
tags: [evidence, regression, owner-commands, final-gate, diff-fence]
requires: [04-01, 04-02, 04-03]
provides:
  - 04-EVIDENCE.md (incident chain, nine red-observed mutants and corruptions, link table, regression table, one Owner command per global store, residuals)
  - final-mode gate green with all four summaries and the evidence file present
affects: []
key-files:
  created: [.planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-EVIDENCE.md]
  modified: []
decisions:
  - "Owner commands are generated from the gate's own constants by the ast module and exercised only against temporary homes and state directories"
  - "The Stop-hook entry of FD-07 is cited as zero flags with stdin JSON and the frontier-session environment variable, not as a command line flag set"
status: complete
commits: 2
plan_head_before: 4b9161f09d751be39d9050433ff3a8d725c9d409
actuals:
  tokens: 6200
  tasks: 3
  commits: 2
---

# Phase 4 Plan 04: Close the flywheel cycle Summary

The phase is closed by one evidence file and one reproducible command: the whole gate is green under the downstream environment (37 of 37), the four baselined gates and the liveness output are unchanged, and exactly one Owner command per global store is recorded with flags confirmed from help output. Retrievability is claimed at the recall-module level from a fresh query. Nothing outward was done.

## Commits (in order)

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 822d5b350 | docs(04-04): record the flywheel gate, regression and link evidence |
| 2 | f549dfe7a | docs(04-04): record the Owner command per global store and the residuals |
| 3 | this summary, committed next as docs(04-04): close the flywheel cycle phase summary | |

`commits: 2` is the measured count of task commits (`git rev-list --count 4b9161f09..HEAD` before the summary commit).

## Gate counters of this plan

| Run | Mode | Exit | Counter line |
|-----|------|------|--------------|
| Task 1 first run (downstream environment) | default | 0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 |
| Task 1 rerun reading the new evidence file | default | 0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 |
| Task 2 rerun reading the owner sections | default | 0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 |
| Task 3 closing run | HFPE_FLY_FINAL=1 | 0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 |
| Task 3 closing run, downstream worktree variable removed | HFPE_FLY_FINAL=1 | 2 | FLY_PASS=33/37 FAIL=0 UNKNOWN=4 (V-FLY-LINK, V-FLY-NOPRIVATE-NAMES, V-FLY-NOVERBATIM, V-FLY-CLONE-READONLY), no FAIL |

## Evidence line counts (04-EVIDENCE.md)

| Line kind | Count |
|-----------|-------|
| OWNER-CMD | 3 (bus, recall, fd07) |
| FLAGS-CONFIRMED | 4, all yes |
| OBSERVED | 3 |
| NOT-DONE | 6 |
| MERGE-NOTE | 1 |
| REGRESSION | 4, all counter_same=yes |
| LIVENESS | 1, new_lines=0 |
| LINK | 3, all ancestor_of_head=yes |
| mutants and corruptions | 9 (S1 to S6, M1 to M3), all RED observed |

## Regression and liveness

| Gate | Baseline exit | Final exit | Counter same |
|------|---------------|------------|--------------|
| tools/test_ceps_full_cycle.py | 1 | 1 | yes (same two failing ids, pre-existing) |
| tools/test_ceps_closed_loop.py | 0 | 0 | yes (CEPS_PASS=10/10) |
| tools/test_human_first_value.py | 1 | 1 | yes (HF_PASS=70/71, same single leg, pre-existing) |
| tools/test_orcax_reference_slice.py | 0 | 0 | yes (OXRS_PASS=17/17) |

Liveness reachability output: 0 lines new against the baseline sorted output (modules 550, orphans 222, offenders 68, as before).

## Requirements

- HF-18 (incident to causal finding to tracked item to proof): evidenced by V-FLY-CEPS-ROW, V-FLY-CEPS-ADMIT, V-FLY-BUS, V-FLY-FD07 and the corruption legs V-FLY-CORRUPTION-S1 to S6; the fix and regression link by V-FLY-LINK.
- HF-22 (retrieval from a fresh query without naming the lesson, non-matching queries abstain): evidenced by V-FLY-QUERY-FRESH, V-FLY-RECALL-POS, V-FLY-RECALL-NEG, V-FLY-TITLE-CONTROL and V-FLY-COPY-CONTROL; the link to the fix and regression by V-FLY-LINK.
- HF-25 (reachable from a fresh query, committed hermetic test): evidenced by V-FLY-RECALL-POS with the mutant legs V-FLY-MUTANT-M1, V-FLY-MUTANT-M2 and V-FLY-MUTANT-M3 and their controls, the brackets V-FLY-HOME-CLEAN and V-FLY-HERMETIC, and the final-mode leg V-FLY-SUMMARIES.

## Diff fence

The files changed between the commit that first added 04-01-PLAN.md and HEAD were compared against the declared set (the gate, the events ledger, the universal ledger, the lessons file, the phase directory, the two planning state files). Result: 10 paths changed since the base commit 15f7f0f57 (the commit that first added 04-01-PLAN.md), 0 outside the declared set (the planning state files appear because the orchestrator ticked them in earlier commits; this plan did not touch them).

## Deviations from Plan

- [Process] The FD-07 command is the Stop-hook entry (JSON on stdin and the frontier-session environment variable), so for the dry exercise of its classification step a direct call of `run_flywheel` against a temporary state directory was used, and the Owner line wraps the hook entry as the Owner will run it.
- [Process] The three commit shas of this plan become two task commits plus the summary commit; the summary cannot name its own sha.
- [Process] Temporary files (commit messages, generator scripts) are under the job temporary directory; gate logs are under `/tmp/hfpe-04-final/` as named by the plan.
- [Process] The evidence file is untracked at creation, so it was added to the index before the pathspec commit.
- No Rule 1-4 deviations. No auth gates. No checkpoints. No UNKNOWN leg in the downstream environment run.

## Known Stubs

None.

## Threat Flags

None.
