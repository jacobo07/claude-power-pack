---
phase: 04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through
plan: 01
subsystem: flywheel
tags: [ceps, ukdl, recall, hermetic-gate, tracer]
requires: []
provides:
  - tools/test_hfpe_flywheel.py (V-FLY tracer gate, 4 legs)
  - one scaffold CEPS event for the constant-measurement incident
  - one UKDL T-entry T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001 at the ledger tail
affects: [04-02, 04-03, 04-04]
key-files:
  created: [tools/test_hfpe_flywheel.py]
  modified: [vault/ceps/events.jsonl, vault/knowledge_base/session_lessons.md, vault/knowledge_base/ukdl-universal.md]
decisions:
  - "CEPS category scaffold (no generated stub test)"
  - "Gate scope is recall-module level only, not session injection (D-04)"
status: complete
commits: 3
plan_head_before: 15f7f0f573d98e8ab31c88783149b712577e45d6
actuals:
  tokens: 2760
  tasks: 3
  commits: 3
---

# Phase 4 Plan 01: Flywheel records and tracer gate Summary

One real CEPS event plus one distilled UKDL T-entry now exist for the constant-measurement placeholder incident, and a hermetic title-asserting gate went RED, stayed RED after the record alone, and turned GREEN only when the T-entry existed (4 of 4 fresh paraphrases).

## Commits (task commits, in order)

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 824a8e9a7 | test(04-01): add the flywheel recall gate tracer, red until the lesson exists |
| 2 | 439694784 | feat(04-01): record the constant-measurement incident through the real CEPS entry point |
| 3 | aaad31060 | feat(04-01): distill the constant-measurement placeholder into one retrievable UKDL T-entry |

The summary itself is committed after these three (a docs commit), so `commits: 3` is the measured count of task commits at write time (`git rev-list --count 15f7f0f57..HEAD`).

## Records

- CEPS event id: `ceps_a0249a304a715d91`, category `scaffold`, subsystem `telemetry-emitter`, admission_status `valid`, origin `hfpe-phase4`, confidence `high`, root_cause length 439 (limit 600), evidence_path exists in the repository.
- Written by `ceps.record_error` under a temporary HOME; the files left under that home afterwards: 0. The real `~/.claude/logs/ceps.log` stayed at 201 bytes across the whole plan.
- `vault/ceps/events.jsonl` lines: 79 before, 80 after (exactly +1, no other writer appended).
- Byte sizes: `ukdl-universal.md` 986708 -> 986930 (CEPS bullet) -> 988221 (T-entry); `session_lessons.md` 117541 -> 118371; both originals are an exact prefix of the new files (sha256 of the saved-length prefix equals the pre-phase hash). T-entry diff: 20 lines added, 0 deleted; exactly one heading starting with the entry id.
- `vault/ceps/patterns.db` (derived, gitignored) was updated by the real API and is not staged. `events.jsonl` is tracked although ignored, so it was staged with `git add -u` (plain `git add` refuses an ignored path).

## Gate observations (tools/test_hfpe_flywheel.py)

| Run | Counter line | Recall leg |
|-----|--------------|------------|
| Task 1, lesson absent (red log) | `FLY_PASS=3/4 FAIL=1 UNKNOWN=0`, exit 1 | FAIL: 0 of 4 by title (other title 4, no ledger hit 0) |
| Task 2, CEPS record only | `FLY_PASS=3/4 FAIL=1 UNKNOWN=0`, exit 1 | FAIL: 0 of 4 by title (same; the record is a bullet in the previous chunk) |
| Task 3, T-entry appended | `FLY_PASS=4/4 FAIL=0 UNKNOWN=0`, exit 0 | OK: 4 of 4 paraphrases reach the entry by title |

- V-FLY-ISOLATION-CONTROL OK (plant detected, clean listing not flagged), V-FLY-QUERY-FRESH OK (control flags 3 of 3 planted, 0 of 1 clean), V-FLY-HOME-CLEAN OK in all three runs.
- Paraphrase hit count: 4 of 4. Repair rule not needed: no words were added to the entry, no paraphrase or assertion edited.
- Recall index built from `default_sources()` under the tripwire HOME: 193 files, 2881 chunks before the entry, 2882 after.
- Claim scope: recall-module level over the repository ledgers. Nothing here shows the lesson is injected into fresh sessions (D-04).

## Baseline comparison (existing gates, before vs after, run under a temporary HOME and USERPROFILE)

| Gate | Before | After | Same |
|------|--------|-------|------|
| tools/test_ceps_full_cycle.py | exit 1, fails V-FULL-7 and V-FULL-8 | exit 1, same two ids | yes |
| tools/test_ceps_closed_loop.py | CEPS_PASS=10/10, exit 0 | same | yes |
| tools/test_human_first_value.py | HF_PASS=70/71, exit 1 (V-HF-LIVENESS-NEW-MODULES) | same | yes |
| tools/test_orcax_reference_slice.py (worktree and base env set) | OXRS_PASS=17/17, exit 0 | same | yes |
| modules/liveness/reachability.py | exit 1 | identical output | yes |

The three non-green baseline results exist before this plan (V-FULL-7 and V-FULL-8 cannot run here because pytest is not installed; V-HF-LIVENESS-NEW-MODULES reports 68 offenders against a limit of 59 from the standing liveness debt). They are recorded, not fixed (out of scope). All baseline gate runs used a fresh temporary HOME, so the global CEPS log was not appended.

## Deviations from Plan

- [Process] The T-entry commit and this summary are two commits instead of one, so the summary can record the third task commit sha and the measured commit count. The workflow step "summary exists in the T-entry commit" is therefore satisfied by the next docs commit.
- [Process] The gate has one extra leg beyond the three behaviours listed in the plan (V-FLY-HOME-CLEAN, a post-run scan of the temporary home). It was OK in every run and does not change the expected red counters (FAIL=1).
- [Process] Baseline gates were run with HOME and USERPROFILE pointing at a fresh temporary directory per the checker warning, via small scripts under /tmp/hfpe-04-exec (not committed). The scripts are scratch and not part of the repository.
- No Rule 1-4 deviations. No auth gates. No checkpoints.

## Known Stubs

None.

## Threat Flags

None. No new network surface, auth path or schema change.

## Open items

- No UNKNOWN leg. Nothing outward-facing was performed (no push, merge, issue comment; no write to the global home).
- Privacy review of the new row and entry against the allowed detail list (a field name, two emitters, a schema that accepts a constant): done by reading; plan 04-03 adds the automated scan.
- Expected merge note: the ledger tail is appended by many branches, so a mechanical conflict at merge is likely (research Pitfall 2).

## Self-Check: PASSED

- tools/test_hfpe_flywheel.py exists; commits 824a8e9a7, 439694784, aaad31060 exist on the branch; git status was empty after each task commit.
