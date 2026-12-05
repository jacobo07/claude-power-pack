---
phase: 04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through
plan: 02
subsystem: flywheel
tags: [ceps, findings-bus, fd-07, hermetic-gate, corruptions]
requires: [04-01]
provides:
  - tools/test_hfpe_flywheel.py extended to 17 legs (CEPS row, CEPS admission, bus, FD-07, six corruptions, hermetic bracket and controls)
affects: [04-03, 04-04]
key-files:
  created: []
  modified: [tools/test_hfpe_flywheel.py]
decisions:
  - "Gate constants BUS_TOPIC, BUS_CLAIM, BUS_EVIDENCE, NOISE_CLAIM, HOME_ALLOWED are defined once at module level for plan 04-04"
  - "The home allowed set holds exactly one relative path, the CEPS module log"
status: complete
commits: 3
plan_head_before: 4af7ae9968ee2cd3b7e89ebf619cea6dccbc3057
actuals:
  tokens: 6800
  tasks: 3
  commits: 3
---

# Phase 4 Plan 02: Hermetic store legs for the flywheel gate Summary

The flywheel gate now exercises the CEPS store, the findings bus and the FD-07 classifier through their real entry points against temporary stores, each leg has a negative arm, six planted corruptions were each observed turning their named gate red, and the whole run is bracketed by a git-status comparison and a temporary-home scan (counter FLY_PASS=17/17, exit 0, nothing UNKNOWN).

## Commits (task commits, in order)

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 05d69745f | test(04-02): add the hermetic CEPS legs and corruptions to the flywheel gate |
| 2 | 9d9dc6c1f | test(04-02): add the findings bus and FD-07 legs with corruptions |
| 3 | 1cd69a979 | test(04-02): bracket the flywheel gate with the git-status and home tripwires |

The summary is committed afterwards in a docs commit; `commits: 3` is the measured count of task commits (`git rev-list --count 4af7ae996..HEAD` at write time).

## Gate counters

| After | Counter line | Exit |
|-------|--------------|------|
| Task 1 | FLY_PASS=9/9 FAIL=0 UNKNOWN=0 | 0 |
| Task 2 | FLY_PASS=14/14 FAIL=0 UNKNOWN=0 | 0 |
| Task 3 | FLY_PASS=17/17 FAIL=0 UNKNOWN=0 | 0 |

## Store legs

| Leg | Verdict | Observed |
|-----|---------|----------|
| V-FLY-CEPS-ROW | OK | 1 row with the phase origin, id ceps_a0249a304a715d91, no field problems |
| V-FLY-CEPS-ADMIT | OK | same event id from the real record_error, 1 events line, lesson section and ledger bullet present, rejections 0 then 1 (invalid category) then 2 (vacuous claim), 7 patched constants restored |
| V-FLY-BUS | OK | fresh hit, lead for the unanchored finding, other topic none, other repository none, 1 line for the repeated publish |
| V-FLY-FD07 | OK | run 1 processed 1 deposited 1 hard_rule 1 pending 1; run 2 dup 1 deposited 0; noise discarded 1; statuses only pending; no promote call in the gate source |

## Corruptions (all RED observed)

| Id | Target gate | Verdict | Reason the gate turned red |
|----|-------------|---------|----------------------------|
| S1 | V-FLY-CEPS-ROW | RED observed | category no longer scaffold |
| S2 | V-FLY-CEPS-ROW | RED observed | evidence path absent |
| S3 | V-FLY-CEPS-ADMIT | RED observed | vacuous root cause rejected, no event |
| S4 | V-FLY-BUS | RED observed | querying bus on another directory, fresh hit false |
| S5 | V-FLY-FD07 | RED observed | destination dataset_part, no hard_rule, pending 0 |
| S6 | V-FLY-FD07 | RED observed | second run on a fresh directory, dup 0 deposited 1 |

The reasons for S4 to S6 were confirmed by calling the check functions directly with the planted inputs and reading their evidence strings. The six lines are logged in `/tmp/hfpe-04-mutants/04-02.log` (copy under the job temp directory).

## Hermetic bracket

- V-FLY-HERMETIC OK: git status lines before 1 after 1, changed 0 (the one line is the gate file under edit); a second run with an untracked scratch file present gave before 2 after 2, changed 0; the scratch file was removed.
- Home scan: 1 file found under the temporary home, 0 outside the allowed set; allowed-set size 1 (the CEPS log written by the rejection arms).
- V-FLY-HERMETIC-CONTROL-STATUS OK and V-FLY-HERMETIC-CONTROL-HOME OK (planted positive reported 1, clean case reported 0).

## Baseline comparison (temporary HOME and USERPROFILE)

| Gate | Result | Same as plan 04-01 baseline |
|------|--------|------------------------------|
| tools/test_ceps_closed_loop.py | CEPS_PASS=10/10 | yes |
| tools/test_ceps_full_cycle.py | CYCLE_PASS=false, V-FULL-7 and V-FULL-8 (pytest not installed) | yes |

events.jsonl line count was 80 before and 80 after (no foreign append observed), the temporary baseline home was empty afterwards, git status showed only the gate file.

## Deviations from Plan

- [Process] The home allowed set (one path, the CEPS log) was introduced in Task 1, not Task 3, because the rejection arms write that log from Task 1 onward and V-FLY-HOME-CLEAN from plan 04-01 would otherwise fail. Task 3 reuses the same constant.
- [Process] Temporary files (commit messages, logs) are under the job temp directory instead of /tmp as the plan text names; the mutant log is also at /tmp/hfpe-04-mutants/04-02.log. Verify commands were run with the adjusted log paths.
- [Process] The summary lands in a docs commit after the Task 3 commit, as in plan 04-01.
- No Rule 1-4 deviations. No auth gates. No checkpoints. No open UNKNOWN.

## Known Stubs

None.

## Threat Flags

None.
