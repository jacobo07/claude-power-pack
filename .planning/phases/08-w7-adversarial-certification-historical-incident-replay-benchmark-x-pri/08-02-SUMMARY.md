---
phase: 08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri
plan: 02
subsystem: durable_job store + procident + admission + messages_async + remote adapter; UAEF replay tool
tags: [uaef, w7, adversarial, replay, wall-guard, liveness, corrupt-result, drills]
requires: [08-01 V-DJ-ADV harness, 08-CONTEXT D1 faults 4-13, 08-CONTEXT D2, 08-PLAN-CHECK W1 W4 I1 I2]
provides: [V-DJ-ADV faults 4-13 with drills, tools/uaef_replay.py, committed uaef.replay/1 report, wall_guard, liveness_verdict, result status CORRUPT + verify_result]
affects: [modules/durable_job/store.py, modules/durable_job/procident.py, modules/durable_job/admission.py, modules/durable_job/adapters/messages_async.py, modules/durable_job/adapters/remote.py, tools/test_durable_job_adv.py, tools/test_durable_job_remote.py, tools/uaef_replay.py]
key-files:
  created:
    - tools/uaef_replay.py
    - vault/programs/uaef/replay-fixtures/liveness.json
    - vault/programs/uaef/replay-report.json
    - vault/programs/uaef/replay-report.md
  modified:
    - modules/durable_job/store.py
    - modules/durable_job/procident.py
    - modules/durable_job/admission.py
    - modules/durable_job/adapters/messages_async.py
    - modules/durable_job/adapters/remote.py
    - tools/test_durable_job_adv.py
    - tools/test_durable_job_remote.py
key-decisions:
  - "Fault 7 mission-hold pole asserts the measured CLEAR (plan fallback), carried to W8 as a false-green finding; integration.py not edited"
  - "Fault 10 certifies 05-CONTEXT line 52 (FAILED / OUTCOME_UNKNOWN wait, CANCELLED cascades), as amended by 08-PLAN-CHECK W1"
  - "Fault 13 end-early asserts OUTCOME_UNKNOWN, not the plan's CANCELLED: LocalAdapter lands a cancel by class through timeout()"
  - "uaef_replay prefers Git for Windows over PATH and requires cat-file -e <sha>^{commit} AND cat-file -t == commit (PATH git is MSYS and brace-expands argv)"
  - "LIVE-STORE gate compares (main, -wal) stats and carries its own stand-in red pole inside the gate (count stays 39)"
  - "The 08-01 trailing-newline finding is closed by \\Z anchors with a two-pole gate extension, not a new drill switch (remote count stays 33)"
requirements-completed: [UAEF-W7]
status: complete
metrics:
  plan_start_sha: 798a43c9f
  completed: 2026-12-11
plan_head_before: 798a43c9fc4f2cfcffcb655429bd335bfbc55a2b
actuals:
  tokens: 31300   # chars/4 over `git diff 798a43c9f -- modules tools` (113,108 chars) + the three new vault files (11,931 bytes)
  tasks: 4
  commits: 5      # git rev-list --count 798a43c9f..HEAD before this SUMMARY's docs commit
---

# 08-02 Summary: faults 4-13, the historical incident replay, the wall guard and the liveness detector

The V-DJ-ADV suite now covers the full locally applicable fault list (08-CONTEXT D1, faults 1-13). Every fault is
driven from both poles, and every defending check has a drill that turns its probe red. The replay report
(`vault/programs/uaef/replay-report.json`, schema uaef.replay/1, plus its `.md`) is written only by
`tools/uaef_replay.py`. Each of its 8 rows has a verdict that the replay computes, and V-DJ-ADV-REPLAY-REPORT
re-derives every verdict from the committed report's own evidence.

**No fault in this plan was failed by the fabric.** Two small fixes came out of the fault list (fault 7: result status
CORRUPT and `verify_result`). Three behaviours are recorded as W8 findings rather than fixed (see below).

Plan start: `798a43c9f`.

## What was built

**Task 1 (tracer, d2fb2bac0): the replay pipeline end to end with one case.**
- `tools/uaef_replay.py` with `build_report`, `scrub_violations` (a key allowlist plus a value denylist covering home
  paths, secret patterns, command-shaped text, drive paths and strings over 400 characters), `write_report` (refuses on
  any violation; temp file + fsync + os.replace) and a CLI (`--out`, `--md`, `--json`). It sets
  `GSD_LONG_RUN_STATE_DIR` and `CPP_DURABLE_JOB_DB` to temp dirs before any import that reads them.
- `case_lost_children_at_expired` drives the REAL `gsd_epoch.decide_turn_end`. Its input is an EXPIRED transcript
  verdict plus a temp store holding the registered obligation. It reads **PREVENTED**: `children_recoverable ==
  ["toolu_adv_lost"]`, `children_lost == []`.
- V-DJ-ADV-REPLAY-REPORT runs the tool as a subprocess into TMP and re-derives the verdict. A planted home path is
  refused. Result: ADV 9/9; `test_gsd_epoch.py` 111/111, exit 0.

**08-01 findings (239ed5074), folded in at the caller's request.**
- `remote.py`: `_HOST_RE`, `_SEGMENT_RE`, `_SEGMENT_RE_ANY_HEAD` and `_JOB_ID_RE` now end in `\Z`. RED was shown
  first: `validate_host("a\n")`, `validate_root("a\n")`, `validate_root("uaef-jobs/x\n")` and
  `job_dir(.., "<32 hex>\n", 1)` were all ACCEPTED. `_JOB_ID_RE` had the same hole, which 08-01 had not named.
  V-DJ-REMOTE-INPUT-VALIDATION now refuses those five newline inputs and accepts the legal poles (`a`, `gex44`, a
  legal job_id). It went from 18 to 23 refused inputs; remote stays 33/33.
- V-DJ-ADV-LIVE-STORE-UNTOUCHED now compares the `(main, -wal)` stats.
  - Inside the gate, on a stand-in store in TMP (never the live one), it shows two things while a second connection
    holds the store open:
    - an open plus an advice-row write (what the router hook does) turns the comparator red;
    - the 08-01 main-file-only comparator is blind to the same write, so the `-wal` term carries weight.
  - The live store is still only `os.stat`-ed.
  - A red caused by another session's router hook is reported, never waived.

**Task 2 (3701be329): faults 4-8, 7 drills.**
- New switches, all default True:
  - procident: `_CHECK_CREATE_TIME`;
  - store: `_EFFECTFUL_TIMEOUT_UNKNOWN`, `_UNSAFE_NO_AUTO_RETRY`, `_CANCEL_PRE_RUN_ONLY`, `_VERIFY_BODY_SHA`,
    `_VERIFY_MANIFEST`.
- Fault 7 fix:
  - `_result_status` returns `CORRUPT` when `sha256(body)` disagrees with the row. The check comes before the
    `_CHECK_INPUT_VERSION` early return (I2). `current_result` and `unconsumed` never see such a row.
  - New `DurableJobStore.verify_result(result_id, base=None)` returns `{ok, sha_ok, manifest_ok, reasons}`. It checks
    the manifest `local_sha256` and each artifact `{path, sha256}`; a missing file counts as a mismatch.
- **Fault 4.** A forged identity (live pid with created+5 s, or a foreign cmdline hash) is never alive and never
  `same_process`. `kill_tree` refuses it ("not the recorded process") and the real sleeper survives. A RUNNING job
  whose attempt records the forged identity gives CLEAR (no HOLD); the true identity gives HOLD.
- **Fault 5.** A real `job.py run` past `--timeout 1` (enqueue flag, I1), with a child that sleeps 30 s:
  - effectful-unsafe: OUTCOME_UNKNOWN, kill 1/1, the child dead, `transition(QUEUED)` refused, absent from
    `job.py list --state QUEUED`;
  - pure: FAILED, re-queue allowed;
  - effectful-idempotent: OUTCOME_UNKNOWN, re-queue allowed.
- **Fault 6.** Each cancel order holds:
  - a late `job.py cancel` on a SUCCEEDED job answers `already_terminal`, and the result stays CURRENT;
  - a cancel while RUNNING only sets the flag; the attempt's SUCCEEDED wins, and a later `finish(CANCELLED)` raises
    StaleFence;
  - 10 run/cancel races each end with exactly one terminal move (first run: 7 SUCCEEDED, 3 CANCELLED), and none is
    left RUNNING.
- **Fault 7.** The torn body was produced with raw sqlite: drop the trigger, append one byte. The store then reads it
  CORRUPT, recreates the trigger on reopen, and `current_result` returns None. The row is not in `unconsumed`,
  `job.py results` shows CORRUPT, and `verify_result` gives `sha_ok False`. Manifest poles: clean gives ok; a changed
  artifact, a missing artifact or a bad `local_sha256` each give `manifest_ok False`. The remote fetch sha check is
  cited, not duplicated (`remote._CHECK_SHA`, drill V-DJ-REMOTE-MUT-SHA).
- **Fault 8.** v1 runs in a real `job.py run` and v2 is enqueued while it is RUNNING:
  - v1 is INVALIDATED at once;
  - the worker exits 2 with StaleFence;
  - no v1 result exists, `current_result(k)` is None, and the sibling's result stays CURRENT.
- Drills, all red under their mutant: MUT-PID-IDENTITY, MUT-TIMEOUT-UNKNOWN, MUT-UNSAFE-RETRY, MUT-CANCEL-TERMINAL,
  MUT-BODY-SHA, MUT-MANIFEST, MUT-INPUT-VERSION-MIDRUN. Result: ADV 21/21; durable_job 23, int 24, contract 14/14,
  adapt 30/30, remote 33/33.

**Task 3 (63f0d37f0): faults 9-13, 9 drills.**
- New switches, all default True, with the default behaviour unchanged:
  - store: `_CLAIM_REQUIRES_CLAIMABLE`, `_CASCADE_CANCEL`, `_ACKS_PER_CONSUMER`;
  - admission: `_REFUSE_ON_RAM`, over both `ra.refusal` sites;
  - messages_async: `_HOLD_ONLY_WHEN_RUNNING`, `_CANCEL_ON_STOP`.
- **Fault 9.** N = max(2, min(6, cpu-1)), cut to 2 when available RAM < floor + N x 60; M = 25. The gate detail
  records N, M and the RAM reading. Each run so far:
  - all workers exit 0 with no OperationalError;
  - 25 rows; the claims are disjoint and their union is 25;
  - every job has attempts 1, fence 1, 1 attempt row and 1 RUNNING event;
  - event seq is strictly increasing.
- **Fault 10** certifies 05-CONTEXT line 52 for FAILED dependencies:
  - self-cycles and 2-cycles are refused in-process and by `job.py enqueue --depends-on` (exit 2, no row);
  - a CANCELLED A cascades to B and C;
  - a FAILED A leaves B WAITING_DEP with `blocking_deps == [A FAILED]` (also in `job.py status`); A retried to
    SUCCEEDED moves B to QUEUED;
  - an effectful-unsafe A in OUTCOME_UNKNOWN keeps B WAITING_DEP and A is not retryable;
  - A at v2 invalidates A and B (the reason names A); B v2 on A v2 waits, then goes QUEUED; an unrelated job is
    untouched.
- **Fault 11.** Low-RAM poles: a reader at floor-500 leaves the job QUEUED. The event is `admission refused:
  REFUSE_LOW_MEMORY available_mb .. floor_mb 3000`, for both the job_ids admit and the global admit. Admitting poles:
  a reader at floor+100000 admits, and so does `CPP_RESOURCE_ADMISSION=off` (env restored).
- **Fault 12.** A delivered but unconsumed result survives a restart. A fresh `safe_verdict` and a fresh
  `gsd_epoch.durable_children` both HOLD and name it. Consumer poles:
  - `mission:OTHER` delivers and consumes: still HOLD;
  - the mission's own consumer consumes: CLEAR, in-process and in a fresh process;
  - consumed before delivered raises AckOrderError.
- **Fault 13** runs over a recorded transport:
  - a repeat call with identical input makes 1 job and 1 execution;
  - `wait` with nothing running answers `No call is running.` in about 0 s;
  - an end-early stops the job in code: OUTCOME_UNKNOWN with cancel_requested, the child dead, no result after the
    stop, and a failed call with the stopped tail;
  - the live Messages-API and Managed-Agents rows read BLOCKED and are not counted as PASS.
- Drills, all red under their mutant: MUT-DOUBLE-CLAIM, MUT-DEP-CYCLE, MUT-DEP-CLOSURE, MUT-DEP-CASCADE,
  MUT-RAM-REFUSAL, MUT-ACK-CONSUMER, MUT-ASYNC-REPEAT, MUT-ASYNC-NONE-RUNNING (3.02 s hold),
  MUT-ASYNC-CANCEL-ON-STOP. Result: ADV 35/35; adapt 30/30, route 44/44, int 24, durable_job 23, contract 14/14.

**Task 4 (20cc4c9a9): wall guard, liveness detector, the seven remaining cases, and the committed report.**
- `wall_guard(wall, fresh_floor, factor=1.5)` computes min_wall = ceil(fresh x 1.5). Results: 120000 and 135136 are
  BELOW_FRESH_FLOOR, while 135137 and 175000 are OK (all over 90091). None, 0, NaN, a bool or a negative input gives
  UNMEASURED with ok False. It is not wired into `envelope --autocompact` (merge conflict with 7d1603178; backlog).
- `liveness_verdict(rec, grace_s=300)` gives LIVE, STARTING, GREEN_BUT_DEAD, NOT_WORKING or UNMEASURED. Only tool calls
  at or after `launched_at` count, and a missing launch time is never LIVE. The mission sweep is not edited.
- `vault/programs/uaef/replay-fixtures/liveness.json` holds 6 cases. The 014283a9e case is built from the findings
  row; the healthy, starting, stopped, stale-call and unmeasured cases are boundary cases. Each carries `provenance`,
  and none has a path, a session id or command text.
- V-DJ-ADV-WALL-GUARD, V-DJ-ADV-MUT-WALL-GUARD, V-DJ-ADV-LIVENESS-DETECTOR and V-DJ-ADV-MUT-LIVENESS are new. The
  liveness gate also tests the grace boundary.
- V-DJ-ADV-REPLAY-REPORT is extended to cover the COMMITTED report:
  - 8 unique ids, in D2 order, each verdict re-derived by rules restated in the suite;
  - FIXED_ELSEWHERE only with `commit_exists` true, `on_branch` false, the matching `fixing_commit` and "not on
    uaef/v1" in the scope;
  - the wall_guard arithmetic and the scaffolder `extra` recomputed;
  - counts recounted, a clean scrub and no home path; the `.md` names all 8 cases;
  - the committed verdicts equal a fresh replay;
  - planted home-path, secret and command-text strings are each refused by `write_report`.
- Fault 9 now gives each worker a seeded shuffle of its claim order and 0-4 ms jitter between operations; see deviation
  4.

## The eight replay verdicts (verbatim from the committed report)

| case | verdict |
|---|---|
| `armed-never-started` | **DETECTED** |
| `lost-children-at-expired` | **PREVENTED** |
| `wrong-terminal-delivery` | **PREVENTED** |
| `green-but-dead` | **DETECTED** |
| `launch-014283a9e` | **FIXED_ELSEWHERE** (commit_exists true, on_branch false) |
| `launch-a68836237` | **FIXED_ELSEWHERE** (commit_exists true, on_branch false) |
| `launch-7d1603178` | **FIXED_ELSEWHERE** (commit_exists true, on_branch false) |
| `launch-20ff285e4` | **NOT_COVERED** (on_branch true; extra 3 at lines 68, 71, 74; 12 phases, 9 labelled W) |

Counts: PREVENTED 2, DETECTED 2, FIXED_ELSEWHERE 3, NOT_COVERED 1. Each FIXED_ELSEWHERE row is fixed on
`feature/knowledge-acquisition`; **none of those fixes is on uaef/v1**. The report was generated at git head
`63f0d37f0` and committed in 20cc4c9a9.

## W8 findings (not fixed here)

1. **launch-20ff285e4: NOT_COVERED.** 20ff285e4 corrected the ROADMAP by hand (docs only).
   `phases_from_packet` (tools/gsd_milestone_scaffold.py:26,44-63) still reads the campaign plan's numbered prose
   lists as phases: W0-W8 plus lines 68, 71 and 74, capped at 12. The scaffolder is not edited in W7, because it has a
   second consumer in the ascension autopilot.
2. **The x1.5 guard accepts the 7d1603178 incident wall.** The guard's floor is ceil(90,091 x 1.5) = 135,137, so a
   175,000 wall reads OK. The guard would not have refused this incident. The factor is locked by D2 and not changed.
3. **A torn delivered-unconsumed result turns HOLD into an unnamed CLEAR (fault 7, false-green risk).**
   `unconsumed()` keeps CURRENT rows only, so once the body is CORRUPT, `store_verdict` / `safe_verdict` read CLEAR
   without naming the result. The gate asserts this measured CLEAR, as the plan's W4 fallback requires.
   - Today the corruption is visible only at the store level: status CORRUPT, `verify_result`, and `job.py results`.
   - A W8 fix could add a `corrupt` key to `store_verdict`, and have gsd_epoch's evidence carry it.
4. **A superseded running child is not stopped (fault 8).** The v1 child was alive right after the invalidation. It
   runs to completion, and only its write is refused.
5. **Fault 10 design note (from 08-PLAN-CHECK W1).** D1 said "a failed dependency cascades". The certified W4
   semantics are different: FAILED or OUTCOME_UNKNOWN leaves dependents WAITING_DEP, and only CANCELLED cascades. The
   gate certifies the declared W4 semantics; it does not re-decide W4.

## Verification (fresh closing run; PowerShell at the worktree root, HOME/USERPROFILE = C:\Users\User)

| Suite | Result |
|---|---|
| `python tools/test_durable_job_adv.py` | `39/39 V-DJ-ADV gates`, exit 0 (120 s) |
| `python tools/test_durable_job.py` | `23 passed, 0 failed`, exit 0 |
| `python tools/test_durable_job_int.py` | `24 passed, 0 failed`, exit 0 |
| `python tools/test_durable_job_adapt.py` | `30/30 V-DJ-ADAPT gates`, exit 0 |
| `python tools/test_durable_job_route.py` | `44/44 V-DJ-ROUTE gates`, exit 0 |
| `python tools/test_durable_job_priors.py` | `35/35 V-DJ-PRIOR gates`, exit 0 |
| `python tools/test_durable_job_remote.py` | `33/33 V-DJ-REMOTE gates`, exit 0 |
| `python tools/test_durable_job_contract.py` | `14/14 V-DJ-CONTRACT gates`, exit 0 |
| `python tools/test_hook_boundary.py` | `HOOK_PASS=7/7  threshold=7/7`, exit 0 |
| `python modules/liveness/reachability.py` | `modules: 571 / REACHABLE: 412 / ORPHAN: 159 / UNKNOWN: 0 / gate offenders: 0`, exit 0 |
| `python tools/test_gsd_epoch.py` | `EPOCH_PASS=111/111`, exit 0 |
| `python tools/test_gsd_milestone_scaffold.py` | `GSDX_SCAFFOLD_PASS=18/18`, exit 0 |
| replay acceptance one-liner (plan Task 4) | `REPLAY {'DETECTED': 2, 'FIXED_ELSEWHERE': 3, 'NOT_COVERED': 1, 'PREVENTED': 2} OK`, exit 0 |

The suite's own ADV rows: faults 01-13, 22 drills (the 6 from 08-01 plus 16 new), WALL-GUARD, LIVENESS-DETECTOR,
REPLAY-REPORT, and LIVE-STORE-UNTOUCHED last.

Other checks:
- **Fault 9 in the closing run:** N=6 (RAM 3938 MB met the floor + N x 60), claims [0, 0, 0, 0, 7, 18], union 25.
  Earlier runs read N=2 when available RAM was 2643 MB, below 3000 + 120; the sizing rule cut N as designed.
- **Leftover processes:** after the closing run, a scan of every python process whose cmdline holds a suite payload
  marker (`time.sleep(60|30|3)`, the async slow tool) found 0.
- **Isolation:** every store was a mkdtemp path, and every `job.py` call carried `--db`. The live store was only
  `os.stat`-ed: `size 487424`, its `-wal` absent, unchanged within each run.
- **Scope:** `git diff --name-only 798a43c9f..HEAD` lists:
  - the plan's frontmatter files: procident, store, admission, messages_async, test_durable_job_adv, uaef_replay and
    the three vault files;
  - remote.py and test_durable_job_remote.py, from the caller directive.

  The diff does not touch tools/gsd_mission.py, tools/gsd_milestone_scaffold.py, the mission sweep or the envelope
  code. The only other dirty paths are the hook-written `vault/progress.md` and
  `vault/knowledge_base/session_lessons.md`, plus the untracked `.pp-capabilities` and `LEARNINGS_PENDING.md`. None of
  them was staged.

## Deviations

1. **[Caller directive] Two 08-01 findings folded in.** This put `modules/durable_job/adapters/remote.py` and
   `tools/test_durable_job_remote.py` outside the plan's frontmatter `files_modified`. Neither suite's gate count
   changed:
   - remote: the INPUT-VALIDATION gate was extended, with no new switch;
   - ADV: the LIVE-STORE gate carries its own stand-in poles.
   So ADV is 39/39 as planned, and 08-03's arithmetic is unaffected.
2. **[Rule 1, plan premise vs code] Fault 13 end-early lands OUTCOME_UNKNOWN, not CANCELLED.** `LocalAdapter.cancel`
   kills the tree, and `_land` then calls `store.timeout()`, which lands by class: OUTCOME_UNKNOWN for the loop's
   default effectful-idempotent class. V-DJ-ADAPT-MSG-7 already pins this. The gate asserts the real semantics
   (OUTCOME_UNKNOWN with cancel_requested, the child dead, no result after the stop). It does not assert the plan's
   wording.
3. **[Rule 1, host] git resolution in uaef_replay.** On this host `shutil.which("git")` is MSYS git
   (`C:\msys64\usr\bin\git.EXE`). Its runtime brace-expands argv, so `<sha>^{commit}` reached git as `<sha>^commit`,
   and all three launch commits first read `commit_exists False`. That first temp run would have reported NOT_COVERED,
   wrongly. The tool now prefers Git for Windows, and `commit_exists` requires both `cat-file -e <sha>^{commit}` and
   `cat-file -t <sha> == commit`; both are read-only. tools/uaef_baseline.py is unchanged (it has its own resolver).
4. **[Rule 2, anti-vacuity] Fault 9 contention.** With every worker claiming in key order, one worker took all 25
   claims: [0, 25] at N=2 and [0, 0, 0, 0, 0, 25] at N=6. SQLite's busy-handler backoff lets the running writer keep
   the lock. The no-duplicate and no-lost-update invariants held, but the contention was thin. Each worker now claims
   in a seeded shuffled order, with 0-4 ms jitter between operations. Nothing was loosened.
5. **[Plan detail] `case_launch` on-branch branch.** If a launch commit existed but were an ancestor of HEAD, the row
   reads NOT_COVERED ("replay it directly") rather than FIXED_ELSEWHERE. None of the three is on the branch.
6. **[Environment] PowerShell through `powershell.exe`.** As in 08-01, there was no PowerShell tool, so every suite and
   git command ran as `powershell.exe -NoProfile -Command ...` in the foreground, or in the background when a batch
   passed 180 s. Nothing ran under an MSYS `timeout` wrapper.

## Decisions taken (unattended)

- Fault 7 mission-hold pole: kept to the plan's sanctioned fallback (assert the honest CLEAR, report it as a W8
  finding). I did not add a `corrupt` key to `integration.store_verdict`: integration.py is outside the plan's files,
  the plan says "nothing else in the fabric changes behaviour", and a HOLD on a corrupt result would have no wait
  bound.
- Fault 6 "a second terminal": counted as events that MOVE a job into a terminal (`from_state != to_state`). A late
  cancel on a SUCCEEDED job writes a same-state `cancel requested` note, and that note is not a second terminal.
- The LIVE-STORE red pole stays inside the gate rather than in a separate drill row, so the plan's 39 and 08-03's
  42/43 arithmetic hold.
- The 08-01 newline finding was closed with `\Z` and an extended gate, not a new switch and drill, so remote stays
  33/33. RED was demonstrated on the old code before the fix.

## Known stubs

None. The only switches are the drill switches, which default to True and are commented as tests-only.

## Commits

- d2fb2bac0 feat(08-02): replay tracer -- uaef_replay.py lost-children case through the real decide_turn_end, scrubbed uaef.replay/1 report, V-DJ-ADV-REPLAY-REPORT
- 239ed5074 fix(08-02): 08-01 findings -- remote validators anchor with \Z, LIVE-STORE gate compares the -wal stat with a stand-in red pole
- 3701be329 feat(08-02): ADV faults 4-8 -- pid recycle, effectful timeout, cancel race, corrupt result (CORRUPT status + verify_result), input change mid-run; 7 drills
- 63f0d37f0 feat(08-02): ADV faults 9-13 -- concurrent writers, dependency faults (W4 semantics), admission under pressure, delivery vs consumption across a restart, async-tools loop; 9 drills
- 20cc4c9a9 feat(08-02): wall guard + liveness detector with drills, seven remaining replay cases, committed uaef.replay/1 report

STATE.md and ROADMAP.md were not touched (the parent updates them).

## Self-Check: PASSED

- FOUND: d2fb2bac0, 239ed5074, 3701be329, 63f0d37f0 and 20cc4c9a9 (`git cat-file -e`, all exit 0). `git rev-list
  --count 798a43c9f..HEAD` = 5 before this docs commit.
- FOUND: tools/uaef_replay.py, vault/programs/uaef/replay-fixtures/liveness.json, vault/programs/uaef/replay-report.json
  and vault/programs/uaef/replay-report.md.
- Every must-have truth in the plan holds, with one wording deviation: fault 13's end-early lands OUTCOME_UNKNOWN by
  class, not CANCELLED (deviation 2). The ADV summary line is `39/39 V-DJ-ADV gates`.
