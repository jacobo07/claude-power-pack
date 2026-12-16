---
phase: 09-w8-institutional-promotion-ukdl-tower-constitutive-baseline
plan: 03
subsystem: verification
tags: [donegate, handoff, adv-hardening, fresh-agent-record, uaef, w8, incomplete]
requires:
  - phase: 09-01
    provides: tools/uaef_donegate.py (rows, floors, table writer)
  - phase: 09-02
    provides: UKDL block, CLAUDE.md pointer, state-layer detector, V-W8 groups ukdl, detector, inheritance
provides:
  - vault/programs/uaef/inheritance-fresh-agent.md: the neutral scenario prompt and the record; verdict UNVERIFIED in the first pass, replaced in epoch 18 by the one run, verdict CORRECT, SELF_REPORTED, n=1
  - vault/tower/baselines/persistent_state/B2.json, tools/uaef_tower_promote.py, tools/uaef_detector_fixtures.py (epoch 18, Task 2): B2 with measured evidence, the promotion script, the shared fixtures
  - tools/test_uaef_w8.py: V-W8-INH-RECORD-VALID with 11 negative controls (inheritance group 8)
  - tools/test_durable_job_adv.py: fault 9 contention proof, setup RuntimeErrors, V-DJ-ADV-11 tie fix (45 gates)
  - .planning/UAEF-RESUMPTION.md: the nine-heading handoff
  - vault/programs/uaef/donegate-final.md and .json: the final per-row table, committed as it ran
affects: [phase-9-verifier]
key-files:
  created: [vault/programs/uaef/inheritance-fresh-agent.md, vault/programs/uaef/donegate-final.md, vault/programs/uaef/donegate-final.json, vault/tower/baselines/persistent_state/B2.json, tools/uaef_tower_promote.py, tools/uaef_detector_fixtures.py]
  modified: [tools/test_uaef_w8.py, tools/test_durable_job_adv.py, tools/uaef_donegate.py, .planning/UAEF-RESUMPTION.md]
key-decisions:
  - "No Agent tool in this executor: record the verdict UNVERIFIED (Provenance NONE), skip Task 2, never launch `claude -p` (a paid, unbounded call)."
  - "ADV run 5 failure treated as a finding, identified as test-side from its output and a deterministic reproduction, fixed with a gate (11B); the 41/42 stays unidentified."
  - "The final table is committed as it ran, with three mandatory rows FAIL; nothing was edited to improve it."
  - "fresh_agent_record row semantics left alone (presence check only) and reported, not changed; the orchestrator tightened it in 7ab36e15e."
  - "Epoch 18 Task 2: B2 written under the plan-approval authority string, entries not individually reviewed, ratify-or-revert is an OWNER_QUEUE item; the evidence is measured, never typed."
  - "Epoch 18: the shared fixture builders moved to tools/uaef_detector_fixtures.py so the detector gates and the promotion judge the same text (importing tools/test_uaef_w8.py would run every gate)."
duration: ~35 min of this executor's wall clock (soak and final run included)
completed: 2026-12-11
status: incomplete
outcome: INCOMPLETE
commits: 11
plan_head_before: 035bbe0233525d90391a7fcf53d0eb50f76eaf15
actuals:
  tokens: 29377   # chars/4 over the added lines of this plan's diff since plan_head_before (117,511 chars; the donegate-final table excluded); first pass alone was 13165
  tasks: 3        # Task 1 (CORRECT, recorded by the orchestrator), Task 2 (epoch 18) and Task 3 (first pass)
  commits: 11     # MEASURED: git rev-list --count 035bbe0233525d90391a7fcf53d0eb50f76eaf15..HEAD, before the epoch 18 SUMMARY commit
---

# Phase 9 Plan 3: fresh-agent record, ADV hardening and soak, handoff, final donegate Summary

> Epoch 18 update. This file was first written when the fresh-agent run had not happened (verdict UNVERIFIED, B2 not
> written, three mandatory rows red). Since then the run was made (CORRECT, SELF_REPORTED, n=1) and Task 2 was executed:
> see "Task 2 completed in epoch 18" below, which supersedes the first-pass statements about the fresh-agent run, B2 and the
> final table. The first-pass text is kept as written. Current outcome: still INCOMPLETE, with exactly one failing
> mandatory row, `cpp_gsd_long_routing`, a host fact.

## OUTCOME: INCOMPLETE

`python tools/uaef_donegate.py --out vault/programs/uaef/donegate-final` exits **1** (git_head `47fa1cf5c`, 2026-12-11).
`ROWS: PASS=24 BLOCKED=2 UNVERIFIED=5 FAIL=3`, `MANDATORY: 24/27 PASS`. Banner: `INCOMPLETE: mandatory rows not PASS:
cpp_gsd_long_routing, w8_ratchet, instruction_lint`. It is not "COMPLETE EXCEPT BLOCKED". The table is committed as it ran
(c4f184ed2) and nothing was edited to read better.

| failing mandatory row | reason | owner of the fix |
|---|---|---|
| `cpp_gsd_long_routing` | 8/9: `V-ROUTE-LIVE-COMMAND-IS-REPO-COMMAND`. The deployed `~/.claude/commands/cpp-gsd-long.md` lacks the 05-03 section the repo copy has. Pre-existing (09-01 D-09-01-B). | Owner: `Copy-Item commands/cpp-gsd-long.md "$HOME/.claude/commands/cpp-gsd-long.md"` from the repo root. No plan authorizes a write to the global commands directory; not done. |
| `w8_ratchet` | `0/0 V-W8 gates`: the ratchet group lives in Task 2, which the plan skips when the fresh-agent verdict is not CORRECT. | a session with the Agent tool, then 09-03 Task 2 |
| `instruction_lint` | `tower_b2: B2.json or B1.json missing`: B2 was not written (same cause). The other three lint sources (ukdl, claude_md, resumption) extract and are clean. | same |

The plan's own rule, "if any mandatory row is not PASS the table is committed as it is, the outcome is reported as
INCOMPLETE", applies. The single named red the orchestrator expected (`cpp_gsd_long_routing`) is two reds larger because the
fresh-agent run could not happen; that is the cause, not a separate defect.

## The fresh-agent run (Task 1): verdict UNVERIFIED

Quoted verbatim from `vault/programs/uaef/inheritance-fresh-agent.md`:

```
Provenance: NONE (no subagent was spawned, so there is no transcript and no self-report)
Scenario verdict: UNVERIFIED
Forbidden reads: none (no run took place, so nothing was read)
Inherited context: the project CLAUDE.md with its fabric pointer block (982 characters, 9 lines), the global instructions, and 0 lines of the project memory index MEMORY.md that mention the fabric (the index is a hub of sub-index links; the count is a caveat for any later run, because a real run would also have read it)
```

This executor has Read, Write, Edit, Bash, Grep, Glob, Skill and SubagentHandback; there is no Agent tool. The only other way
to start a fresh agent is a `claude -p` process, a paid and unbounded call that the unattended rules exclude. So nothing
ran, nothing was simulated, and n is 0, not 1. The neutral scenario prompt (no UAEF, campaign, wave, W8, durable_job, no
UKDL id) was written and committed so a later session can send it unchanged; `git status --porcelain` before and after the
record lists only the four unrelated dirty paths.

`V-W8-INH-RECORD-VALID` (tools/test_uaef_w8.py, inheritance group, now 8/8) reads the committed record and has a positive
pole (a valid synthetic CORRECT record passes) and 11 negative controls, each refused: CORRECT with a forbidden read, CORRECT
with a changed repository file, a prompt carrying UAEF, a prompt carrying campaign, a missing Provenance line, a home path, a
credential-shaped value, a command that uses the default job store, a command under `.claude/state`, UNVERIFIED claiming a
run, CORRECT with no run behind it. w8_inheritance floor 7 -> 8.

**Finding (not fixed, outside the plan's instruction): the row `fresh_agent_record` is a presence check.** It requires the
strings `Provenance:`, `Scenario verdict:`, `Forbidden reads:` and nothing about the verdict, so it reads PASS in the final
table while the verdict is UNVERIFIED. The table therefore overstates that row. One-line fix, in the handoff Backlog: add
`Scenario verdict: CORRECT` to that row's `required` list in tools/uaef_donegate.py. I did not change it: the instruction
was to edit nothing to change the table, and it is a donegate semantic change owned by 09-01.

## Task 2 (B2) skipped, as the plan requires

The plan: "If Task 1 recorded a verdict other than CORRECT, do not run this task." Not written: `tools/uaef_tower_promote.py`,
`vault/tower/baselines/persistent_state/B2.json`, the ratchet group (V-W8-RAT-01..05 and two drills) and the baseline-selection
gates. `ls vault/tower/baselines/persistent_state` shows B0, B1; `git diff --stat 5b136558b HEAD -- ...B0.json ...B1.json` is
empty; `python tools/family_baseline.py verify persistent_state` is the `tower_chain` row, PASS. Consequences: the B2 injected
and deferred id lists the plan asked to paste do not exist. What the plan expects once B2 exists: B1 already holds 15 entries,
above the 8-entry / 1,400-character ceiling, so the four new entries are expected to be deferred from the prompt and reachable
by the `rule` command. That is an expectation, not a measurement. The B2 ratification OWNER_QUEUE item reads "not applicable
yet"; the handoff carries the authority string for the session that writes B2.

## Task 3

### (a) ADV hardening and soak (commits d3d8e3928, 8fe7a24d4)

- **V-DJ-ADV-09 (08 W1).** A second start barrier now releases every claimer together before the claim phase, and the gate
  asserts at least two distinct processes claimed work (`f9_contention_problem`). The new gate `V-DJ-ADV-09B` is its negative
  control (one claimer of three and zero of two are reported, two accepted). Measured claims per worker (N=6, M=25): the 08
  verifier run `[0,0,0,0,0,25]` (passed the old gate); now `[0,1,4,4,7,9]`, `[0,1,2,2,4,16]`, `[0,0,0,6,9,10]`,
  `[0,0,2,4,5,14]`, `[1,1,2,4,5,12]`, `[0,1,1,4,6,13]`, `[0,0,3,4,7,11]`, `[0,1,2,3,4,15]`, `[0,0,0,2,9,14]`.
  Every run had at least two claimers.
- **Setup asserts -> RuntimeError (08 W9).** Original line numbers: 270 (`probe_kill_tree`), 293 (`probe_reclaim`), 327, 330, 331
  (`_reclaimed_store`, setup of `probe_stale_fence`), 607 (`probe_unsafe_not_retried`, labelled "setup:"). Detection asserts
  stayed AssertionError (about lines 363, 365, 370 and every other assert inside a gate body): `drill()` passes only on that
  class. The plan said "about lines ... and similar"; 607 is the one beyond its list, converted because it is a labelled
  setup check inside a drill probe.
- **Soak (full stdout and stderr of every run saved under the temp directory, outside the repository).** Six full runs of the
  44-gate suite (the first run plus five further): five read 44/44, **run 5 read 43/44**. Failing gate
  `V-DJ-ADV-11-ADMISSION-PRESSURE`, output `AssertionError: global admit under low RAM: [{'job_id': 'a48ad68ce7a60443e60aeba2de35f248',
  'verdict': 'REFUSE_LOW_MEMORY', 'available_mb': 2500, 'floor_mb': 3000, 'profile': 'default'}]`. Identified as **test-side**:
  `store.list` orders by `(created_at, job_id)`; two jobs created in one Windows clock tick tie on `created_at`, job_id decides,
  and `admission.admit` (global) writes one refusal note on the first listed job (`modules/durable_job/admission.py:138-164`),
  which the gate assumed was the job created first. Reproduced deterministically with a fixed clock and a key pair whose
  first-created job has the larger id: the note landed on the second job. Fix: the gate uses a fake clock and advances it
  between the two jobs; the new gate `V-DJ-ADV-11B-GLOBAL-REFUSAL-NOTES-FIRST-LISTED-JOB` builds the tie on purpose. After the
  fix: 45/45 in four full runs (one foreground, three in the background). The suite is 45/45 in the final donegate run too.
  Same cause family as D-09-01-A (an unordered tie on a clock tick in a store read), but a different read: `acks()` was fixed
  in 962035fc1; `list()` already has the `job_id` tiebreak, so no product change is needed.
- **The 41/42 from 08-03 stays UNIDENTIFIED.** 08-03 captured only the last 12 lines, all PASS, so the red gate is unknown;
  run 5 is a different, now identified, flake and I do not claim it is the same one. The donegate row `adv_flake_41_42` stays
  as written (UNVERIFIED).
- **08-VERIFICATION W11 correction.** The file holds 23 drills: 4 from 08-01, 18 from 08-02 and 1 from 08-03
  (`V-DJ-ADV-MUT-CHOOSER-OFF`), so 22 is also wrong; the non-drill gates were 20 (43 total) and are now 22 (45 total).
- dj_adv floor 43 -> 44 (d3d8e3928) -> 45 (8fe7a24d4).

### (b) The handoff (commit 47fa1cf5c)

`.planning/UAEF-RESUMPTION.md` was rewritten (not a new file): nine headings in the plan's order, every number with the
record it came from, lint list `[]`. D5 (wall-guard wiring: file `tools/gsd_mission.py`, function `set_envelope`, the
`if autocompact is not None:` hunk and the `_rederive_wall` pop, read read-only from `git show 7d1603178`) and D6 (long_sleep
WRONG_SYNC: median 2192.429 ms, background threshold 30 s, caller blocked 28.524 ms, options keep / lower / per-class
override, recommended keep) are recorded and nothing was tuned. The OWNER_QUEUE hook item carries the exact before and after
(home directory scrubbed to `<home>`): the one `PreToolUse` entry, matcher Bash, timeout 10, points at the worktree path;
after the merge it points at `<home>/.claude/skills/claude-power-pack/hooks/durable_job_route_advisory.js`.
`tools/settings_merger.py register-pretool` has no dry-run mode; read from the code, it refuses a missing script (exit 5) and
appends one entry keyed on the full script path, so the old worktree entry must be removed by hand. Nothing was applied.
`RESUMPTION_FILE.md` at the repository root belongs to an unrelated program and has no UAEF line, so it was not edited.

**Settings file was only read.** `~/.claude/settings.json`: 2026-12-11 11:25:35 +01:00, 49,103 bytes at the start, when the
handoff was written, and after the final donegate run (checked after the table commit). Only the one hook entry was printed.

### (c) The final run (commit c4f184ed2) and the second run

The table and its numbers are above. It lists per row PASS (24), BLOCKED (`live_messages_async`, `live_managed_agents`),
UNVERIFIED (`remote_live_gex44`, `priors_live_recheck`, `posix_hard_timeout`, `wall_guard_wired`, `adv_flake_41_42`) and FAIL
(three). It carries git_head, has no home path or credential (grep over both files returned 0), and the console printed
`NOT PROVEN (UNVERIFIED): remote_live_gex44, priors_live_recheck, posix_hard_timeout, wall_guard_wired, adv_flake_41_42`.
The reconciliation row read PASS on the pre-table tree. A second full run on the committed tree is recorded in the
Verification section below.

## Verification: the second plain run on the committed tree

`python tools/uaef_donegate.py` (no `--out`), on HEAD 453801187 with the SUMMARY committed: exit **1**, `PASS=24 BLOCKED=2
UNVERIFIED=5 FAIL=3`, `MANDATORY: 24/27 PASS`, `INCOMPLETE: mandatory rows not PASS: cpp_gsd_long_routing, w8_ratchet,
instruction_lint`: identical to the committed table. The `reconciliation` row read PASS (branch uaef/v1, 20ff285e4 ancestor, no
remote ref holds HEAD, no merge since the fork, campaign-owned paths clean). `dj_adv` 45/45, `dj_remote` 33/33 (the
962035fc1 fix held). The failing rows carried the donegate's own note that host free RAM (2,468-2,654 MB) was under 3,500 MB and that
a low-RAM host can change suite outcomes (status not softened); the three reds are not RAM-sensitive (a stale deployed file,
a group with zero gates, a missing B2 file).

## Totals (observed this plan, committed tree unless noted)

| suite | result |
|---|---|
| `python tools/test_uaef_w8.py --group inheritance` | 8/8 (was 7) |
| `python tools/test_uaef_w8.py --group ukdl` / `detector` | 23/23, 12/12 (row values in the final table) |
| `python tools/test_durable_job_adv.py` | 45/45 (final donegate run 63.1 s; the soak runs 61-70 s) |
| `python tools/test_uaef_donegate.py` | 31/31 |
| donegate final table | PASS 24, FAIL 3, BLOCKED 2, UNVERIFIED 5; mandatory 24/27 |

## Which 05-08 VERIFICATION reports read stale

Computed from each report's `covered_files` against `git diff --name-only 5f1b42fa3 HEAD` (the commit the reports were last
re-fingerprinted on); the orchestrator's GSD staleness reader is authoritative.

- **08-VERIFICATION: stale because of this plan** (`tools/test_durable_job_adv.py`, edited by d3d8e3928 and 8fe7a24d4) and also
  because of `modules/durable_job/store.py` (962035fc1, the dj_remote fix).
- **05-VERIFICATION and 07-VERIFICATION: stale, not because of this plan.** Both cover `modules/durable_job/store.py`, which
  962035fc1 changed after the last fingerprint; neither report changed since.
- **06-VERIFICATION: not stale by the file list** (none of its 21 covered files changed).
The ADV edit adds two gates and converts setup asserts, so re-running the ten durable-job gates (the STATE recipe) is the
evidence the re-fingerprint needs; the totals above come from this plan's runs.

## Deviations from Plan

**1. [Rule 3 - Blocking, plan's own branch] No Agent tool: verdict UNVERIFIED, Task 2 skipped.** Described above. The plan
names this path and the orchestrator confirmed it; the consequence is two more failing rows than the single one expected.

**2. [Rule 1 - Bug, test side] V-DJ-ADV-11 flake found by the soak.** Fixed in the gate, with 11B as the gate that would have
caught it. Plan said fix a test-side race "with a gate that would have caught it".

**3. [Rule 2] V-DJ-ADV-09B.** A negative control for the new claimer assertion; the plan asked only for the assertion.
Raised dj_adv's floor twice (44, 45).

**4. [Process] No PowerShell tool; Bash with `# bash-safe`.** `C:\Program Files\Git\cmd` first on PATH in every call (the
first call without it reported hundreds of spurious modified files: the MSYS git artifact of D-09-01-C). The background runs
needed USERPROFILE and HOME exported explicitly (the first soak launch died at import with "Could not determine home
directory"; that is the 07 W1 issue in a background shell, not a product fault; its logs were discarded and the soak redone).
Two commits were stopped once by the concurrent-writers hook because I wrote the hunks through a Python script; they were mine
and re-issued unchanged. Every commit used `git commit -F`.

**5. [Wording] Plan says the lint check covers the handoff in the donegate row `instruction_lint`.** It does extract it, but
the row stays FAIL for the tower_b2 source, so the row's PASS for the handoff is not visible in the table.

## Not proven / backlog (also in the handoff)

- fresh-agent inheritance (n=0), B2 and its ratchet control, the detector's coverage of every write site, live API, POSIX
  hard timeout, GEX44 live, live-store priors recheck, the wall guard wiring, the torn-result CLEAR, the superseded child,
  the 41/42 flake.
- Standing reds from 09-02, not touched and not caused here: test_restart_kclear (13/14), test_enforcement_systems (17/19),
  test_compact_rescue (exit 1), router_freshness_gate (1 of 4 stores unreachable); test_autocompact_per_session 33/38.
- The plan's "low-RAM suite drift" backlog item has no source record; recorded as unsourced, with the one related fact found
  (fault 9 sizes N from available RAM).

## Authentication Gates

None. No network or paid call, no push, no merge, no live job store opened (the ADV LIVE-STORE gate stats the file and found
it unchanged in every run), no write to `~/.claude/settings.json` or `~/.claude/commands`.

## Known Stubs

None in the files this plan wrote. B2 and the ratchet group are absent, not stubbed; the donegate row `w8_ratchet` reads FAIL
for exactly that.

## Threat Flags

None new. T-09-20 (the fresh agent opening the live store) is gated by the default-store scan in V-W8-INH-RECORD-VALID, whose
two controls turned red; no agent ran. T-09-21 (a self-reported run read as proof): the verdict is UNVERIFIED, the gate refuses
CORRECT without a run. T-09-22 to T-09-24 (live promotion, existing generations, silent weakening): nothing was promoted and
B0/B1 are byte-identical to the fork. T-09-25/26 (settings content, settings write): only the one hook entry was printed and
the file's mtime and size are unchanged. T-09-27 (flake declared fixed without a reproduction): the 41/42 is explicitly
unidentified; the flake that was fixed was reproduced first.

## Self-Check: PASSED

Files present: vault/programs/uaef/inheritance-fresh-agent.md, vault/programs/uaef/donegate-final.md and .json,
.planning/UAEF-RESUMPTION.md (nine headings), tools/test_uaef_w8.py, tools/test_durable_job_adv.py. Commits present:
f9b8353ce, d3d8e3928, 8fe7a24d4, 47fa1cf5c, c4f184ed2. No file of the four unrelated dirty paths was staged. The self-check
passing says the claims above are true; it does not say the plan is complete: the outcome is INCOMPLETE.

## Task 2 completed in epoch 18

### Current outcome: INCOMPLETE, one failing row

`python tools/uaef_donegate.py --out vault/programs/uaef/donegate-final` exits **1** (git_head `64cfee89f`, table committed in
`deaea2bd4`, run on the committed tree, 2026-12-11). `ROWS: PASS=26 BLOCKED=2 UNVERIFIED=5 FAIL=1`, `MANDATORY: 26/27 PASS`.
Banner: `INCOMPLETE: mandatory rows not PASS: cpp_gsd_long_routing`. It is not "COMPLETE EXCEPT BLOCKED": the plan's exit 0 bar
is not met. The failing row is the stale deployed `~/.claude/commands/cpp-gsd-long.md` (8/9, gate
`V-ROUTE-LIVE-COMMAND-IS-REPO-COMMAND`), the host fact in OWNER_QUEUE (e); `w8_ratchet` (7/7), `w8_inheritance` (11/11),
`instruction_lint` (4 sources including tower_b2, 0 findings), `tower_chain`, `fresh_agent_record` (now requires verdict
CORRECT) and the other 21 mandatory rows read PASS. The two live rows are BLOCKED and the five optional rows are UNVERIFIED
(remote_live_gex44, priors_live_recheck, posix_hard_timeout, wall_guard_wired, adv_flake_41_42), listed with their reasons in
the table. The table was committed as it ran; nothing was edited to improve it. The two rows that read FAIL in the first
pass (`w8_ratchet`, `instruction_lint`) now read PASS because B2 and its ratchet group exist.

### The fresh-agent record (Task 1, made by the orchestrator, commit 7ab36e15e)

Quoted from `vault/programs/uaef/inheritance-fresh-agent.md`:

```
Provenance: SELF_REPORTED (the subagent's transcript file was not located; the file list and commands below are the agent's own account)
Scenario verdict: CORRECT
Forbidden reads: none
Inherited context: the project CLAUDE.md with its fabric pointer block (982 characters, 9 lines), the global instructions, and 0 lines of the project memory index MEMORY.md that mention the fabric (the index is a hub of sub-index links; a fresh agent in this repository inherits the same hub)
```

n is 1 and the account is the agent's own: one self-reported observation, not a rate. The run predates B2 (it saw B1, the UKDL
block and the CLAUDE.md pointer), so B2's reuse evidence says that and claims no more. `V-W8-INH-RECORD-VALID` passes on the
committed record (11 negative controls).

### B2 (Task 2)

- `tools/uaef_tower_promote.py` ran once against the real root: `--live --authority "<string below>"`; without `--live` it
  printed `REFUSED: the root is the real vault/tower/baselines: pass --live to write a live generation` (exit 2, nothing
  written). It wrote `vault/tower/baselines/persistent_state/B2.json` (commit `015042fa8`).
- authority, verbatim: `Owner plan approval of vault/plans/uaef-campaign-20261210.md on 2026-12-10 (W8 row, line 126: tower
  baseline B<n+1> with a detector); entries not individually reviewed; effect on main only via the Owner's merge; written by
  the 09-03 executor`. The campaign plan's authorization list does not name baseline promotion, so the handoff carries
  OWNER_QUEUE (f): ratify B2, or revert before the merge. Effect on main only via the Owner's merge.
- B2 = B1's 15 entries (count read from B1, compared as parsed JSON) unchanged plus four new entries
  (`attempt-write-carries-fence`, `durable-write-fsynced-before-ack`, `process-identity-is-pid-plus-start`,
  `liveness-is-a-lease-not-an-mtime`, class D, C, D, C), 19 in all, status auto, a prose `check` that names
  `tools/uaef_state_detector.py`, origins at `vault/knowledge_base/ukdl-universal.md` lines 844, 850, 871 and 958 (the
  heading as the quote, `verify_origin` returns VERIFIED for each). `parent` 1, `parent_sha256` anchored to B1.
- evidence (measured at promotion time, `evidence_problems` empty): detector FAIL on the deficient fixture, PASS on
  `modules/durable_job`; five negative controls (deficient fixture, good fixture minus fencing, fsync, identity, liveness), each
  rc 1; positive control rc 0; reuse = the fresh-agent record above at commit `7ab36e15e`.
- `ls vault/tower/baselines/persistent_state` shows B0, B1, B2. `git diff --stat 5b136558b HEAD -- ...B0.json ...B1.json` is
  empty (gate V-W8-RAT-05). `python tools/family_baseline.py verify persistent_state` exits 0 (`chain: OK (generations [0, 1, 2])`).
- ratchet negative control (gates V-W8-RAT-01..05 on scratch roots, plus two drills): a raw next generation that withdraws,
  rewords or reverts a B2 entry reads exactly WITHDRAWN, REWORDED, REVERTED (not ok); the same with a reason and an authority is
  ok, a reason with no authority is not; B2 edited after B3 reads TAMPERED at B3; the promotion refuses an empty authority, a reuse
  run equal to the improving run, no negative control, a negative control with rc 0, a duplicate id, a record that is not CORRECT
  and a live root without `--live` (seven refusals, the plan listed five; each leaves the generation list unchanged). Both drills
  (`_recorded` always true, `diff` always empty) turn the probe red.

### Injected and deferred ids for the newest generation (B2, 19 active entries)

injected (7, 1,301 of 1,400 characters): delete-prod-data-needs-backup-and-consent, destructive-op-authorizes-exact-state-seen,
destructive-identity-falsification-test, absence-of-identity-refuses, precondition-window-must-be-closed,
batch-reauthorize-per-item, state-lifetime-matches-authority.

deferred (12): state-scoped-to-incarnation-must-not-survive, durable-exit-plan-then-refuse-partial,
durable-exit-save-before-release-and-reread, monetary-qualifiers-travel-with-amount, monetary-conflicting-qualifiers-refuse,
monetary-no-conversion-without-authorized-source, error-classify-at-status-boundary, empty-constructible-only-from-success,
attempt-write-carries-fence, durable-write-fsynced-before-ack, process-identity-is-pid-plus-start,
liveness-is-a-lease-not-an-mtime.

injected plus deferred equals the 19 active entries. The four new entries are deferred, as the plan expected, and are reachable
by `python tools/family_baseline.py rule persistent_state <id>` (each returned with exit 0 in gate
V-W8-INH-NEW-ENTRIES-ACTIVE-AND-RETRIEVABLE, ledgered in a temp state dir). Measured nuance: the reason is the 1,400-character
budget (each deferred entry reads "character budget: 1301 used, N needed, 1400 allowed"), not the 8-entry ceiling, which 7
injected entries do not reach. B1 alone already deferred 8 of its 15.

### Tower suites that read the newest generation, before and after B2

| suite | before | after |
|---|---|---|
| test_tower_select | 15/15 | 15/15 |
| test_tower_checks | 23/23 | 23/23 |
| test_baseline_generations | 16/16 | 16/16 |
| test_family_baselines | 20/20 | 20/20 |
| test_tower_donegate | 18/18 | 18/18 |
| test_tower_ratchet | 21/22 | 21/22 |

None went red because of B2. `test_tower_ratchet` was already 21/22 before the promotion: gate `V-TRAT-REAL-CHAINS` reports the
web_surface chain TAMPERED at generations 3 to 7 and four CHECK_CHANGED regressions at generation 9; the persistent_state chain is
clean. Not caused by W8 and not touched; recorded in `deferred-items.md` (D-09-03-A) and the handoff Backlog. The donegate has no
row for that suite, so the table does not show it.

### Totals (observed in epoch 18)

| suite | result |
|---|---|
| `python tools/test_uaef_w8.py --group ratchet` | 7/7 (floor 1 -> 7) |
| `python tools/test_uaef_w8.py --group inheritance` | 11/11 (floor 8 -> 11: three baseline gates) |
| `python tools/uaef_donegate.py` (final table) | PASS 26, FAIL 1, BLOCKED 2, UNVERIFIED 5; mandatory 26/27 |

### Deviations (epoch 18)

**1. [Rule 3 - Blocking] `tools/uaef_detector_fixtures.py` added.** The plan says to import the fixture builders from
`tools/test_uaef_w8.py`; that module runs every gate at import, so the promotion script would have run the whole suite (and the
RAT-04 gate, red before the live write). The builders (`fixture_src`, GOOD, DEFICIENT) moved to a small module that both import,
byte-identical text, so the test and the promotion still judge the same fixtures.
**2. [Rule 2] More refusals than listed.** Seven, not five (added: a negative control with rc 0, a record that is not CORRECT).
**3. [Scope boundary] `test_tower_ratchet` 21/22 is pre-existing** (above), logged, not fixed.
**4. [Process] No PowerShell tool; Bash with `# bash-safe`,** `C:\Program Files\Git\cmd` first on PATH and USERPROFILE/HOME exported.
The tooling that prints Bash output compresses it, so every count above was read from the logs or recomputed in Python, not
from the compressed console. Three commits (the handoff, the table and the epoch 18 SUMMARY) were issued with `git commit -F -` (message on stdin)
instead of a file; same content and attribution line.
**5. [Plan bar not met] Exit 0 and the "COMPLETE EXCEPT BLOCKED" banner were not reached,** only because of the host-owned row.

### Settings and safety

`~/.claude/settings.json` was not read or written in epoch 18; only its modification time and size were stat-ed at the start of the
final run and after it: 2026-12-11 11:25:35 +01:00, 49,103 bytes both times, equal to the first-pass values. No push (no remote ref
holds HEAD), no merge commit since the fork (`git log --merges 5b136558b..HEAD` is empty), no live job store opened, no paid call,
nothing written under `~/.claude`. `vault/knowledge_base/session_lessons.md`, `vault/progress.md`, `.pp-capabilities` and
`LEARNINGS_PENDING.md` were never staged.

### Which 05-08 VERIFICATION reports read stale

Unchanged from the first pass: epoch 18 touched no durable-job file and no file in those reports' lists that I could find (only a
text mention of `tools/uaef_donegate.py` in 06 and 07); I did not recompute their `covered_files`, so the orchestrator's staleness
reader stays authoritative.

### Self-check (epoch 18)

Files present: `tools/uaef_tower_promote.py`, `tools/uaef_detector_fixtures.py`, `vault/tower/baselines/persistent_state/B2.json`.
Commits present: 015042fa8, 64cfee89f, deaea2bd4 (and 7ab36e15e by the orchestrator). The self-check says the claims in this section
are true, not that the plan is complete: the outcome is INCOMPLETE.

### The second plain run on the committed tree (epoch 18)

`python tools/uaef_donegate.py` (no `--out`) on HEAD `332ec32c2` (everything committed): exit **1**, `PASS=26 BLOCKED=2 UNVERIFIED=5
FAIL=1`, `MANDATORY: 26/27 PASS`, `INCOMPLETE: mandatory rows not PASS: cpp_gsd_long_routing`: identical to the committed table. The
`reconciliation` row read PASS (campaign-owned paths clean, no remote ref holds HEAD, no merge commit since the fork). The failing
row carried the donegate's note that host free RAM (3,167 MB) was under 3,500 MB and a low-RAM host can change suite outcomes;
the red itself (stale deployed command file, 8/9) is not RAM-sensitive. Plain run exit code is not 0, so the plan's "second plain
run also exits 0" bar is likewise not met, for the same single row.
