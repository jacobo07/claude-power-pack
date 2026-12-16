---
phase: 09-w8-institutional-promotion-ukdl-tower-constitutive-baseline
plan: 01
subsystem: verification
tags: [donegate, uaef, w8, honesty-rules, mutation-drills]
requires:
  - phase: 08-w7-adversarial-certification
    provides: the V-DJ suites and floors the donegate judges
provides:
  - tools/uaef_donegate.py: the final executable done-gate (34-row table, four statuses, exit rule)
  - tools/test_uaef_donegate.py: 31 V-DG gates (25 gates, 6 mutation drills)
affects: [09-02, 09-03]
tech-stack:
  added: []
  patterns: [rows as data, exit code AND parsed count AND floor, subprocess probe instead of import, scrubbed table writer]
key-files:
  created: [tools/uaef_donegate.py, tools/test_uaef_donegate.py, .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/deferred-items.md]
  modified: []
key-decisions:
  - "Live-provider rows probe the adapters' own capabilities() in a subprocess (python -I -c), so the donegate never imports an adapter or the job store; only the capability detail text is read."
  - "The environment passes through unchanged; the donegate does not rewrite PATH. A FAIL row notes when git on PATH is the MSYS build."
  - "No flag opens the live store: priors_live_recheck is UNVERIFIED with the read-only command carried as data for the Owner."
  - "Any --only run is partial and never prints COMPLETE, even when it names every row."
duration: ~2h
completed: 2026-12-11
status: complete
commits: 4
plan_head_before: e759d1bca751a05bbed3b01f04c0b352cb28c91b
actuals:
  tokens: 20023   # chars/4 over the two files as committed (80,094 chars)
  tasks: 3
  commits: 4      # MEASURED: git rev-list --count e759d1bca751a05bbed3b01f04c0b352cb28c91b..HEAD, before this SUMMARY commit
---

# Phase 9 Plan 1: tools/uaef_donegate.py Summary

**One executable gate whose exit code is the campaign's answer: 34 rows, four statuses, exit 0 only when every mandatory row is PASS at or above its floor; BLOCKED, UNVERIFIED, shrunken, unparsed and vacuously linted results can never read as PASS, and every rule has a mutation drill.**

## Result

- `python tools/test_uaef_donegate.py` -> **31/31 V-DG gates**, exit 0 (25 gates, 6 drills all red under their mutants).
- `python tools/uaef_donegate.py --only dj_contract` -> one `PASS dj_contract 14/14` row, exit 0; `--only nope` -> exit 2.
- The real table (`python tools/uaef_donegate.py --out <stem>`, native git first on PATH, 2026-12-11, HEAD a4872192c) exits **1**
  with **9 FAIL rows**, not the 7 the plan predicted: the seven rows owned by 09-02/09-03 plus two mandatory suites that
  are red for reasons outside this plan (below). Nothing was floored around.

## Tasks

| Task | Name | Commit |
|------|------|--------|
| 1 | Tracer: one real suite, one row, two-pole control (7/7 V-DG) | 2ee0ddcbf |
| 2+3 | Parsers, floors, HOME refusal, timeout, exit/banner rules, credential rows, reachability / lint / reconciliation / computed / file rows, table writer, AST + shape gates (31/31) | 72bf1d0db |
| fix | A failing row's console tail names the suite's own FAIL gate lines | ff123fa7b |
| docs | deferred-items.md (three out-of-scope findings) | a4872192c |

## The real table on this HEAD

```
PASS       dj_core 23/23 | dj_int 24/24 | dj_route 44/44 | dj_adapt 30/30 | dj_priors 35/35
FAIL       dj_remote        exit code 1 (32/33 on this run; intermittent, see D-09-01-A)
PASS       dj_contract 14/14 | dj_adv 43/43 | hook_boundary 7/7 | uaef_baseline 31/31 | gsd_epoch 111/111
PASS       gsd_milestone_scaffold 18/18 | gsd_mission 248/248 | mission_continuity 38/38
FAIL       cpp_gsd_long_routing  8/9 (deployed command file stale, see D-09-01-B)
PASS       uaef_fixes 8/8 | donegate_selftest 31/31 | tower_chain (exit 0) | reachability (0 offenders, 571 modules, 412 reachable)
PASS       reconciliation   uaef/v1; 20ff285e4 ancestor; 014283a9e/a68836237/7d1603178 present, not ancestors; no remote ref holds HEAD;
                            no merge since 5b136558b; index empty; campaign paths clean; 4 unrelated dirty paths listed, never staged
FAIL       w8_ukdl, w8_detector, w8_ratchet, w8_inheritance   suite file missing: tools/test_uaef_w8.py   (09-02)
FAIL       fresh_agent_record   missing: vault/programs/uaef/inheritance-fresh-agent.md   (09-03)
FAIL       handoff_present      .planning/UAEF-RESUMPTION.md lacks the four headings      (09-03)
FAIL       instruction_lint     no marker blocks in ukdl-universal.md / CLAUDE.md; B1.json/B2.json pair missing   (09-02/09-03)
BLOCKED    live_messages_async, live_managed_agents   no ANTHROPIC_API_KEY / auth token and no ant CLI (optional)
UNVERIFIED remote_live_gex44 (record row 'UNVERIFIED'), priors_live_recheck, posix_hard_timeout, wall_guard_wired
           (7d1603178 not an ancestor of HEAD), adv_flake_41_42   (all optional, never PASS)
ROWS: PASS=18 BLOCKED=2 UNVERIFIED=5 FAIL=9 total=34      MANDATORY: 18/27 PASS
```

### The five measured floors (09-01 Task 2, first full run on this HEAD, 2026-12-11, uaef/v1 after e759d1bca)

| row | suite | observed | floor set |
|-----|-------|----------|-----------|
| gsd_milestone_scaffold | tools/test_gsd_milestone_scaffold.py | `GSDX_SCAFFOLD_PASS=18/18` | 18 |
| gsd_mission | tools/test_gsd_mission.py | `MC_PASS=248/248` | 248 |
| mission_continuity | tools/test_mission_continuity.py | `AMCR_PASS=38/38` | 38 |
| cpp_gsd_long_routing | tools/test_cpp_gsd_long_routing.py | `ROUTE_PASS=8/9` (red) | 9 (its total) |
| uaef_fixes | tools/test_uaef_fixes.py | `8 passed, 0 failed` | 8 |

The eleven verified floors (23, 24, 44, 30, 35, 33, 14, 43, 7, 31, 111) all held: each row read exactly its floor. The
donegate_selftest floor is 31, this suite's own total.

## Deviations from Plan

**1. [Process] Tasks 2 and 3 committed together.** Both extend the same two files and were built in one pass; the
engine and its tests were committed once the 31 gates were green (72bf1d0db). Task 1 is its own commit (2ee0ddcbf).

**2. [Rule 1 - Bug in my own output] Failing-row tail hid the failing gate.** The last-6-lines tail of a failing suite
showed only passing drill lines. `_tail` now lists the suite's own `FAIL` lines first (ff123fa7b); gate V-DG-02 pins it.

**3. [Rule 2 - Missing critical functionality] A sixth drill and an MSYS-git note.** Added V-DG-MUT-SCRUB-OFF (the plan
asked for a scrub mutant; it is wired as a drill) and a FAIL-row note when `git` on PATH is the MSYS build, because
three suites read falsely red under it (below).

**4. [Plan contradiction resolved, plan-check B2] Live rows via subprocess.** As the revised plan directs: capabilities()
is probed in `python -I -c` and only the detail text is read, so the AST gate can forbid every store/adapter import.

**5. [Environment] No PowerShell tool was available; the Bash tool was used with the `# bash-safe` escape marker** and
`C:\Program Files\Git\cmd` put first on PATH to reproduce native-PowerShell git. Suites were never run under an MSYS
`timeout` wrapper. The first measurement pass, run with MSYS git first, read three suites falsely red; the native-git
rerun is what the floors above record.

**6. [Acceptance not met as written] The real table has 9 FAIL rows, not 7.** The two extra are mandatory suites red
for reasons outside this plan's files; see Deferred Issues. They are reported, not worked around.

## Deferred Issues (full text in deferred-items.md)

- **D-09-01-A dj_remote intermittent 32/33.** `V-DJ-REMOTE-CERT-LINK-DOES-NOT-HIDE-FAIL` fails when the `delivered` and
  `consumed` acks tie on `at` in one Windows clock tick: `modules/durable_job/store.py:850-852` orders `ORDER BY at`
  with no tiebreak. One-token candidate fix `ORDER BY at, rowid`; not applied (pre-existing, outside this plan's files,
  touches a certified module). The row reads FAIL about half the time until fixed. It failed 2 of 2 times under the donegate
  and passed 3 of 3 times outside it (one measurement-driver run, two standalone runs); a tie on the clock tick is the
  read cause, not a proven one.
- **D-09-01-B cpp_gsd_long_routing 8/9.** `~/.claude/commands/cpp-gsd-long.md` (14.1 KB) lacks the 05-03 section the repo
  copy (14.7 KB) has. The suite's remedy is a Copy-Item into the user's global commands directory, which no plan
  authorizes: OWNER_QUEUE for 09-03's handoff.
- **D-09-01-C MSYS git.** Run the donegate from native PowerShell.
- `tools/test_autocompact_per_session.py` (33/38 on this host) is not a row; the handoff lists it as standing debt.

## Authentication Gates

None. No credential was present (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `ant` all absent), so both live rows read
BLOCKED and optional; had one existed they would read UNVERIFIED and mandatory, and the final gate would exit 1 by design.

## Known Stubs

None. Rows owned by 09-02/09-03 are deliberately missing-file FAIL rows, not stubs.

## Threat Flags

None beyond the plan's register (T-09-01..09). The donegate spawns only repo-owned suites and read-only git verbs; the
credential-shaped scrub and home-path scrub are gated, with mutants.

## Notes for 09-02 / 09-03

- Raise the floors of w8_ukdl, w8_detector, w8_ratchet, w8_inheritance from 1 to their observed totals when the suite lands.
- `SELFTEST_FLOOR` (31) must be raised if gates are added to tools/test_uaef_donegate.py.
- `instruction_lint` extracts `<!-- uaef-w8:begin -->`/`<!-- uaef-w8:end -->` blocks from `vault/knowledge_base/ukdl-universal.md`
  and `CLAUDE.md`, the whole of `.planning/UAEF-RESUMPTION.md`, and persistent_state B2 entries not in B1.
- The reconciliation row fails on any uncommitted change under modules/durable_job, tools/test_durable_job*, tools/uaef_*,
  tools/test_uaef_*, .planning/phases, vault/programs/uaef: commit before running the donegate.

## Self-Check: PASSED

Files present: tools/uaef_donegate.py, tools/test_uaef_donegate.py, deferred-items.md. Commits present: 2ee0ddcbf, 72bf1d0db,
ff123fa7b, a4872192c. `python tools/test_uaef_donegate.py` 31/31 on the committed tree.
