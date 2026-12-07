---
phase: 03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre
plan: 02
subsystem: downstream-adopter-activity-honesty
tags: [hfpe, activity-honesty, mutant-proof, ox-hf-09]
requires: [03-01]
provides:
  - both emitters of the checklist activity event send no constant elapsed value
  - schema that cannot accept an unmeasured constant
  - gate with station control and planted-mutant proof
affects: [03-03, 03-04]
requirements: [ORCA-HFPE-001, OX-HF-09]
status: complete
commits: 1
plan_head_before: 319204261
actuals:
  tokens: 5250
  tasks: 3
  commits: 4
---

# Phase 3 Plan 02: activity honesty (OX-HF-09 part 1) Summary

Both emitters of the checklist activity event now omit the elapsed field, the schema refuses a bare zero, the tests that pinned the constant pin its absence, and a gate that was proven able to fail guards against the constant returning. Only ids, shas, counts and verdicts are recorded here; the detail is in the Plan 03-02 section of the private evidence file.

ORCAX_BASE: c83929526 (the 03-01 docs commit; this plan's three commits descend from it)
ORCAX_COMMITS: d1c7a1ee9 (task 1), cd0b17ab5 (task 2), f3a86b168 (task 3)
Downstream commits on the reference branch for this plan: 3 (measured with rev-list from the base). CPP commits for this plan: 1 (this summary, measured from the recorded plan head).
Files changed downstream: 10 (310 insertions, 21 deletions).

## Tasks

| Task | Type | Result |
|------|------|--------|
| 1 | tracer | first emitter path sends the item only; schema field optional and positive; real validator accepts the omitted field and rejects a bare zero; three pinned assertions now check strict key absence; 3 test files, 69 tests passed; typecheck rc=0 |
| 2 | auto | second emitter path sends the item only and got its first test (emits once, not when already done, not for the blank choice); schema boundary pinned; 2 test files, 60 tests passed; typecheck rc=0 |
| 3 | auto | gate with a station control and two in-test mutants added; 4 planted mutants each observed red and restored; 6 test files, 135 tests passed; evidence section written |

## Mutants (planted one at a time, restored by checking out the single file)

M1: RED observed
M2: RED observed
M3: RED observed
M4: RED observed

Count RED observed: 4 of 4. A mutant staying green would have blocked the commit; none did. One earlier harness abort (dirty-tree check tripped by the new untracked gate file) was corrected and M1 re-run; it is kept in the log.

## Gates against the 03-01 baseline

Gates no worse than baseline: 3 of 3 re-measured (typecheck PASS rc=0, oxlint on changed files PASS rc=0, max-lines ratchet PASS rc=0, no new bypass). The 7 pre-existing red items from the baseline were not touched and not re-measured. Manifest and lockfile diff: empty. Tracked source tree clean after the last mutant restore.

## Constant-elapsed hits outside the source tree

Count: 0. Disposition: NONE (a repository-wide search over tracked non-test, non-spec files found nothing).

## Deviations from Plan

None to plan scope. Harness notes: the file-edit tools are rejected in the downstream worktree, so edits were applied with scripted exact-match replacements and new files copied in; the pre-commit hook is not installed there, so the lint-staged equivalents were run by hand before each commit.

## Decision

The schema strengthening (refusing zero) goes beyond the locked text of D-02 because a literal zero then can never validate.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

Three downstream commits and their subjects verified with `git log`; mutant log holds 4 RED lines; six-file suite green; tracked source tree clean.
