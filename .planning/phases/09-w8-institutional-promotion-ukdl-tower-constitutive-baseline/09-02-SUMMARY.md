---
phase: 09-w8-institutional-promotion-ukdl-tower-constitutive-baseline
plan: 02
subsystem: institutional-memory
tags: [ukdl, detector, inheritance, recall, uaef, w8, mutation-drills]
requires:
  - phase: 09-01
    provides: tools/uaef_donegate.py rows w8_ukdl, w8_detector, w8_inheritance (floors set to 1)
provides:
  - vault/knowledge_base/ukdl-universal.md: the uaef-w8 block, 21 `###` entries (incident, rule, pinning gate; open weaknesses named)
  - CLAUDE.md: the uaef-w8 fabric pointer block (982 characters, 9 lines)
  - tools/test_uaef_w8.py: 42 V-W8 gates in three groups (ukdl 23, inheritance 7, detector 12; ratchet lands in 09-03)
  - tools/uaef_state_detector.py: ast-only state-layer detector (fencing, fsync, identity, liveness), exit 0 / 1 / 2
affects: [09-03]
tech-stack:
  added: []
  patterns: [one entry per ### chunk validated by parsing, gate refs resolved by literal search, mutated copies refused, hermetic recall index, ast-only evidence with drill switches]
key-files:
  created: [tools/test_uaef_w8.py, tools/uaef_state_detector.py]
  modified: [vault/knowledge_base/ukdl-universal.md, CLAUDE.md, tools/uaef_donegate.py]
key-decisions:
  - "STATUS is a comma list (OPEN, FIXED_ELSEWHERE) so the wall-guard entry can be both: fixed elsewhere and still open."
  - "OPEN entries beyond the three named weaknesses are allowed: F3 (the wrapper is registered nowhere) and the scaffolder over-match say STATUS OPEN too. The gate refuses a missing OPEN on the three and does not refuse an extra one."
  - "The block sits before the DAIF Two-Arm heading, in the UKDL aggregate itself, as D1 names; the PR-APPEND-FIRST-INSTITUTIONAL-WRITES-001 tension is recorded below and the move is one path constant."
  - "A fence guard is an AND condition on the write, ignoring SELECTs; a python comparison counts only as equality between a fence-named value and another non-constant value."
duration: ~6h (wall clock, includes two 25-minute consumer sweeps)
completed: 2026-12-11
status: complete
commits: 4
plan_head_before: 962035fc1a138d508ecbeeaab3a92bcb469a4433
actuals:
  tokens: 22205   # chars/4 over the lines this plan added to its five files (88,823 chars)
  tasks: 3
  commits: 4      # MEASURED: git rev-list --count 962035fc1a138d508ecbeeaab3a92bcb469a4433..HEAD, before this SUMMARY commit
---

# Phase 9 Plan 2: UKDL promotion, CLAUDE.md pointer block, state-layer detector Summary

**Twenty-one UKDL entries (incident, rule, resolved gate, open weaknesses named), a 982-character pointer a fresh agent can follow, and an ast-only detector that fails a deficient project on all four criteria and passes the campaign's own state layer; 42 V-W8 gates, every rule with a mutated copy or drill that turns red.**

## Result

| command | result |
|---|---|
| `python tools/test_uaef_w8.py --group ukdl` | **23/23 V-W8 gates**, exit 0 |
| `python tools/test_uaef_w8.py --group inheritance` | **7/7 V-W8 gates**, exit 0 |
| `python tools/test_uaef_w8.py --group detector` | **12/12 V-W8 gates**, exit 0 (3 drills red under their mutants) |
| `python tools/uaef_state_detector.py . --state modules/durable_job` | exit 0: fencing, fsync, identity, liveness all PRESENT |
| `python tools/uaef_donegate.py --only w8_ukdl,w8_detector,w8_inheritance,reachability,reconciliation` | PASS x5, exit 0 (23/23, 12/12, 7/7; reachability 0 offenders, 571 modules, 412 reachable) |
| `python tools/uaef_donegate.py --only w8_ratchet` | FAIL (`0/0 V-W8 gates`, the group lands in 09-03), as the plan requires |
| `python tools/test_uaef_donegate.py` | 31/31 V-DG gates |
| `python tools/test_durable_job_adv.py` | 43/43 V-DJ-ADV gates |
| `python tools/prompt_antipattern_lint.py CLAUDE.md --json` | `[]` (the whole file, not only the block) |

Floors raised in `tools/uaef_donegate.py` (`W8_FLOORS`): w8_ukdl 1 -> **23**, w8_detector 1 -> **12**, w8_inheritance 1 -> **7**.
w8_ratchet stays 1 (09-03). The instruction_lint row now extracts the ukdl and claude_md sources cleanly; its only remaining
problem is the tower_b2 pair (09-03).

## Tasks

| Task | Name | Commit |
|------|------|--------|
| 1 | Tracer: the F1 entry written, validated, retrieved through recall, two donegate rows green (14 + 3 gates) | dc6db28aa |
| 2a | The other twenty entries; coverage, open-weakness, not-re-fixed, wall-number and lint gates (ukdl 23) | f6ee251aa |
| 3 | `tools/uaef_state_detector.py` and the detector group (12 gates); F2 entry cites the detector gate | b99384faa |
| 2b | CLAUDE.md pointer block and its four discoverability gates (inheritance 7) | a3129b213 |

## What the entries say (21, ids fixed by the finding map)

HR-ATTEMPT-WRITE-CARRIES-ITS-FENCE-001, HR-DURABLE-WRITE-IS-FSYNCED-BEFORE-ACK-001, PR-A-RESULT-NOBODY-REGISTERED-IS-DISCARDED-001,
T-HOST-WORKING-IS-NOT-A-TOOL-CALL-001, HR-PROCESS-IDENTITY-IS-PID-PLUS-START-001, T-UNACKNOWLEDGED-WORKER-IS-NOT-AN-OWNER-001,
T-TRANSCRIPT-CHILD-IS-NOT-LOST-AT-30-MIN-001, T-RESULT-DELIVERED-TO-THE-WRONG-TERMINAL-001, T-ARMED-IS-NOT-STARTED-001,
T-WALL-GUARD-X1-5-ACCEPTS-THE-INCIDENT-WALL-001, T-NUMBERED-PROSE-READ-AS-PHASES-001, T-TORN-RESULT-READS-AS-CLEAR-001,
T-SUPERSEDED-CHILD-KEEPS-RUNNING-001, T-GLOBAL-DEFERRAL-LEAVES-NO-EVENT-001, HR-A-LINK-FAILURE-EXPLAINS-ONLY-ITS-OWN-JOB-001,
T-DASH-LED-PATH-SEGMENT-READ-AS-OPTION-001, T-DOLLAR-ANCHOR-ACCEPTS-A-TRAILING-NEWLINE-001, T-MTIME-ONLY-STAT-MISSES-A-WAL-WRITE-001,
T-BENCHMARK-INSTRUMENT-BLIND-TO-THE-FABRIC-001, T-TIMEOUT-KILLS-THE-CHILD-NOT-THE-DRAIN-001, T-ADVICE-PATTERN-MATCHES-A-TOOL-NAME-ANYWHERE-001.

- 43 gate refs, 8 distinct cited commits, 17 distinct repo paths: every gate id is found literally in its named file, every
  commit resolves with `git cat-file -e`, every path exists. Largest entry 1,097 of 1,100 characters.
- **STATUS OPEN (5):** the wall guard (the x1.5 guard returns OK for 175,000 over 90,091, minimum 135,137, so it would not
  have refused the incident wall; not wired; factor not tuned), the torn result (HOLD turns into an unnamed CLEAR), the
  superseded child (only its write is refused), F3 (hooks/async_wrapper.js now writes the payload but is registered nowhere),
  the scaffolder (`phases_from_packet` still reads numbered prose: 12 phases read, 9 labelled, 3 extra, NOT_COVERED).
- **FIXED_ELSEWHERE (3):** green-but-dead (014283a9e), the unacknowledged-worker rollover (a68836237), the wall (7d1603178).
  Each cites the commit and `vault/programs/uaef/replay-report.json`; a gate proves none of the three is an ancestor of HEAD
  and that 20ff285e4 is (both poles are asserted). They are never re-fixed on uaef/v1.
- F3 is stated as measured: tools/test_restart_and_lag.py references the wrapper (existence-level test only), not "untested".

## The detector

`python tools/uaef_state_detector.py <repo> --state <path> [--json]`; exit 0 when no applicable criterion is ABSENT and at
least one is PRESENT, 1 when any applicable criterion is ABSENT, 2 when nothing could be judged (empty or unreadable layer,
no criterion applies, a path missing or outside the repo root). Evidence is calls, identifiers and string constants from
`ast.parse`; docstrings and bare strings are dropped; the subject is never imported or run (gate V-W8-DET-08 proves a module
that writes a marker and exits at import time is only parsed).

- Campaign layer (16 files): fencing PRESENT `modules/durable_job/store.py:735` (`AND fence=?`), fsync PRESENT `store.py:222`
  (`PRAGMA synchronous=FULL`), identity PRESENT `adapters/local.py:51` (proc_created), liveness PRESENT `adapters/remote.py:587`
  (heartbeat).
- Deficient fixture (unguarded UPDATE, plain write, `pid_exists` only, mtime staleness): exit 1, all four ABSENT. Four
  good-minus-one fixtures each fail naming exactly one criterion. Good fixture exit 0. Comments and docstrings that name
  every mechanism change nothing. A file that does not parse counts for nothing (alone: exit 2; beside the deficient code: still 1).
- Drills, each red under its mutant: `_USE_RAW_TEXT=True` (comments become evidence), `_ABSENT_FAILS=False` (ABSENT reads as
  pass), `_EMPTY_IS_UNJUDGED=False` (an empty layer exits 0).
- **Limit (docstring, and the F2 entry text):** presence of each mechanism in the state layer, not coverage of every write
  site. The real-layer gate shows it concretely: removing one `AND fence=?` fragment from the campaign layer did not turn it
  red, because other guards remain; per-site coverage is the V-DJ-ADV suite's job. tools/ is outside the liveness
  reachability scan; the donegate, the tests and (09-03) the B2 entries invoke the detector.

## The CLAUDE.md pointer and the fresh-session gates

The block (982 characters, 9 lines, before `## Compact Instructions`, insertions only; CLAUDE.md 27,599 -> 28,639 bytes) names
store.py, router.py, procident.py, `tools/job.py` with enqueue, run, recover, status, list, cancel and the `--db` scratch rule,
`hooks/durable_job_route_advisory.js` (the registered router hook, named in 05-VERIFICATION and verified in the tree),
`python tools/uaef_donegate.py`, `python tools/family_baseline.py show persistent_state`, the detector and where the HR-/PR-/T- lessons
live. Gates: every required entry point is named, every named path exists (a stand-in tree passes; deleting procident.py is
refused; dropping the hook path from the text is refused), size <= 1,800 characters (oversize refused), lint clean (planted control reports).

Before / after the CLAUDE.md edit (measured; these gates read SKILL.md, core.md and the global CLAUDE.md, so they show the
edit did not change them, not the size of the project CLAUDE.md; that size is the byte count above):

```
before: FRESH_INHERITANCE_PASS=6/6  threshold=6/6        FLOOR_PASS=70/70  threshold=70/70  skipped=10  inconclusive=0
after:  FRESH_INHERITANCE_PASS=6/6  threshold=6/6        FLOOR_PASS=70/70  threshold=70/70  skipped=10  inconclusive=0
        (the full output of each is byte-identical before and after)
```

**What is mechanical and what is not (D3):** this plan proves the mechanical preconditions only: entry points named and real,
each entry returned by `modules.gsd_x.recall` for a query built from its own words (hermetic temp db, never the shared recall
state), a deficient project failing a detector. No fresh-agent run happened here; the recorded fresh-agent transcript is 09-03.

## Consumers of ukdl-universal.md (before / after, same driver, 13 test suites + 3 tools)

Run once after the F1 entry (before) and once after the final UKDL and CLAUDE.md edits (after). **Nothing went red.** Every
result is identical except `tools/test_osa.py`, which read 14/15 before and 15/15 after (not caused by this plan: it reads
the UKDL file but the difference is a count going up).

Green and unchanged: test_fresh_session_inheritance 6/6, test_floor_regression_gate 70/70, test_weekly_burn_tracking 10/10,
test_strategic_gaps 21/21, test_playwright_resilience, test_design_gate 16/16, test_claude_swap 9/9, test_ceps_admission 20/20,
test_capture_liveness. **Standing red, identical before and after, not caused by this plan:** test_restart_kclear (13/14;
`V-BASELINE-INTACT`, RESTART_AND_LAG 15-16/17), test_enforcement_systems (17/19: `V-UKDL-NO-COLLISION` U-43 duplicate in the
older U- ledger, `V-MALFORMED-REJECTED` HR-002..HR-007), test_compact_rescue (exit 1), router_freshness_gate (`V-ROUTER-STORES`,
1 of 4 stores unreachable). s9_kv_check and s9_done_gate exit 2 with their usage text when run without arguments (not a verdict).
I did not run these four against the pre-plan commit; "pre-existing" rests on identical before/after output and on each failure
naming something other than the new block.

## Deviations from Plan

**1. [Rule 3 - Ordering] Task 3 landed before the CLAUDE.md half of Task 2.** The pointer block names
`tools/uaef_state_detector.py` and its gate checks that every named path exists, which cannot pass until Task 3 creates the file.
Commits: Task 1, Task 2a (entries and ukdl gates), Task 3 (detector), Task 2b (pointer block). Nothing was skipped.

**2. [Rule 1 - Plan table wording corrected against the record]**
- F1/F2/F3 are pinned in `tools/test_uaef_fixes.py` (`V-UAEF-FIX-F1-FENCED`, `V-UAEF-FIX-F2-FSYNC`, `V-UAEF-FIX-F3-WRITTEN`),
  where the map said "grep". F1's reproduced fact is in the knowledge-acquisition store, fixed in place by 70d5d740c; the
  durable-job guard is the same pattern and is cited with its own ADV gates.
- The hard-timeout entry cites 86ef7778f only. 51abc951f (the plan named both) is the normcase fix for spawned names, not the
  timeout fix.
- F3 is OPEN (registration) and the scaffolder is OPEN (no gate requires it to ignore numbered prose); the map listed neither as open.
- The wall entry's STATUS is `FIXED_ELSEWHERE, OPEN` (the plan asked for both words on it).

**3. [Rule 2 - Missing test] Two detector gates the plan did not list.** V-W8-DET-08 (the subject is parsed, never executed;
threat T-09-14) and V-W8-DET-09 (copies of the real layer with every fence name, the synchronous pragma, or every create-time
identity removed fail naming exactly that criterion; liveness has no real-layer mutant because without a heartbeat the real
layer has no mtime staleness either and would read NOT_APPLICABLE).

**4. [Rule 1 - Detector bug found by gate 09, fixed with its own fixture]** The first guard pattern accepted `WHERE version = ?` on a
SELECT and on `UPDATE prior_version ... WHERE version=?` (a key lookup, not a guard), and any python comparison on a fence-named
value (`fence < 1` validation). Both let a layer with every fence removed still read PRESENT. The guard is now an `AND <col> = ?`
condition on a non-SELECT constant, and a python comparison counts only as equality with another non-constant value
(`a["fence"] == fence`). V-W8-DET-02/03/09 prove the deficient and single-defect fixtures still fail.

**5. [Process] No PowerShell tool.** The Bash tool was used with the `# bash-safe` marker and `C:\Program Files\Git\cmd` first on PATH
(native git); commits used `git commit -F`. No suite ran under an MSYS `timeout` wrapper.

**6. [Info 4 of the plan check] No recall word tuning was needed.** All 21 entries are the top hit for their own words on the first run.

## Decisions recorded

- **PR-APPEND-FIRST-INSTITUTIONAL-WRITES-001 tension.** The block is written into `ukdl-universal.md` (D1 names it), inside a
  region no pane appends to (before `## DAIF Two-Arm Behavioral Trial`), insertions only (`git diff 962035fc1 HEAD` on the two
  files: 157 insertions, 0 deletions). If a later merge conflicts, moving the block to a new candidates file is one edit plus the
  `UKDL` path constant in tools/test_uaef_w8.py and the `ukdl` entry of `lint_sources_default()` in tools/uaef_donegate.py.
- No edit to vault/hard_rules/HARD_RULES.md; sealing any HR-class entry as a hard rule is an OWNER_QUEUE item for the 09-03 handoff.
- vault/knowledge_base/session_lessons.md is unchanged by this plan (md5 b0b7fd115309eb7244d7bf8973f7160e before and after); vault/progress.md,
  `.pp-capabilities` and LEARNINGS_PENDING.md were dirty before the plan and never staged.

## Deferred Issues

None new. Standing items from 09-01 (deferred-items.md) are untouched: cpp_gsd_long_routing 8/9 (global commands copy, Owner queue) and the
MSYS-git warning. The dj_remote flake was fixed in 962035fc1 before this plan.

## Authentication Gates

None. No network call, no paid API call, no live store opened, no settings.json or ~/.claude/commands write, no push or merge.

## Known Stubs

None. The five OPEN entries are named weaknesses with their reasons, not placeholders.

## Threat Flags

None beyond the register (T-09-10..17). T-09-12 (comments as evidence) is gated by V-W8-DET-05 and the RAW-TEXT drill; T-09-14 by V-W8-DET-08;
T-09-16 (recall writing to shared state) by the explicit temp db on every refresh and query.

## Self-Check: PASSED

Files present: tools/test_uaef_w8.py, tools/uaef_state_detector.py, the uaef-w8 blocks in vault/knowledge_base/ukdl-universal.md and CLAUDE.md.
Commits present: dc6db28aa, f6ee251aa, b99384faa, a3129b213. `python tools/test_uaef_w8.py` groups 23/23, 7/7, 12/12 on the committed tree.
