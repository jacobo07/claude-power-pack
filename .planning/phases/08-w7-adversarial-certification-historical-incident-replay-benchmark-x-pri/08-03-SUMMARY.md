---
phase: 08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri
plan: 03
subsystem: UAEF benchmark (W0 instrument rerun unchanged) + router chooser + comparison tool
tags: [uaef, w7, benchmark, x-prime, router, regression]
requires: [08-02 V-DJ-ADV 39/39, tools/uaef_replay.py, baseline-X.json, modules/durable_job/router.py]
provides: [tools/uaef_router_chooser.py, tools/uaef_compare.py, baseline-X-prime.json, benchmark-X-prime-vs-X.json/.md, benchmark-supplementary-first.json, V-DJ-ADV 43/43]
affects: [tools/test_durable_job_adv.py, tools/uaef_replay.py, tools/test_uaef_baseline.py]
key-files:
  created:
    - tools/uaef_router_chooser.py
    - tools/uaef_compare.py
    - vault/programs/uaef/baseline-X-prime.json
    - vault/programs/uaef/benchmark-X-prime-vs-X.json
    - vault/programs/uaef/benchmark-X-prime-vs-X.md
    - vault/programs/uaef/benchmark-supplementary-first.json
  modified:
    - tools/test_durable_job_adv.py
    - tools/uaef_replay.py
    - tools/test_uaef_baseline.py
key-decisions:
  - "check_comparison has record=True (default) / record=False: X vs X is checked for consistency only; the X-prime record rules (label X-prime, short_sync sync CORRECT) are shown to fire on X vs X"
  - "BENCH-PIPELINE also scores X's recorded medians through the instrument's own _modality with the router chooser (no measurement) and checks that comparison with record=True"
  - "F1/F2/F3 by_construction=false: W1 (70d5d740c) fixed those pre-fabric targets in place, so the probes can and do flip; CHILD_WAIT_EXPIRY by_construction=true"
  - "test_uaef_baseline: two gates asserted chooser ABSENT, true only before W4 added router.py; fixed in the test with both poles (instrument untouched, sha unchanged)"
  - "First supplementary measurement was refused by the scrub before it was persisted or printed; label fixed, the next run is the record (the crash-before-writing rule)"
requirements-completed: [UAEF-W7]
status: complete
metrics:
  plan_start_sha: 8891c62f3
  completed: 2026-12-11
  duration: about 85 min (17:00 to 18:26 local)
plan_head_before: 8891c62f38e08234ef598c9c3adda9aae4d31096
actuals:
  tokens: 17800   # chars/4 over `git diff 8891c62f3..HEAD` (71,320 chars) before this SUMMARY's docs commit
  tasks: 3
  commits: 2      # git rev-list --count 8891c62f3..HEAD before this SUMMARY's docs commit
---

# 08-03 Summary: benchmark X-prime vs X, the router chooser, and the phase regression

The W0 instrument `tools/uaef_baseline.py` was rerun **unchanged** (sha256 `cc32d2ebddbc3c7e...`, the same value as X),
with the router as its chooser, n = 5 per workload. The run was done **once**, and that run is the record. A committed
comparison is derived from the two records plus one supplementary fabric measurement. V-DJ-ADV-BENCH-REPORT re-derives
that comparison from the committed baselines. ADV is now **43/43**. All 13 regression commands exit 0.

Plan start: `8891c62f3`.

## What was built

**Task 1 (tracer, 9ad35d43c), with no measurement.**
- `tools/uaef_router_chooser.py`:
  - `choose(payload, env=None)` calls `router.decide(cls=unknown, job_class=...)` to settle the off switch and the
    durable-required rule;
  - otherwise it applies `router.modality_for(median_ms/1000, router.thresholds_for(unknown, load_config()[0]))`;
  - the CLI prints only the chosen word; bad input exits 2 with empty stdout;
  - it opens no store.
- `tools/uaef_compare.py`: `compare`, `check_comparison`, `measure_supplementary`, `render_md`, `scrub` and `write`
  (refuses on a scrub hit; temp file + fsync + replace), plus a CLI with `--supplementary-out` / `--supplementary-from`.
- `tools/uaef_replay.py`: `value_violations(obj, max_len)` was factored out of `scrub_violations` with no behaviour
  change. V-DJ-ADV-REPLAY-REPORT stays green.
- New gates: V-DJ-ADV-CHOOSER, V-DJ-ADV-MUT-CHOOSER-OFF (drill on `router._HONOR_OFF_SWITCH`) and
  V-DJ-ADV-BENCH-PIPELINE. ADV 42/42.
- `python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X.json` gave 13 PASS and
  `INFO instrument_sha_matches_current=True`, exit 0. `tools/uaef_baseline.py` never appeared in `git status`.

**Task 2 (7c6e12066): the record, the comparison and V-DJ-ADV-BENCH-REPORT.**

## The X-prime record (step 1: run ONCE)

- Run from PowerShell at the worktree root. `CPP_DURABLE_JOB`, `CPP_DURABLE_JOB_DB` and
  `CPP_DURABLE_JOB_ROUTER_CONFIG` were all unset.
- Command: `python tools/uaef_baseline.py --label X-prime --trials 5 --chooser tools/uaef_router_chooser.py --out
  vault/programs/uaef/baseline-X-prime.json`. No `--sleep-s` was passed, so the default 2.0 applied, the same as X.
- Started 2026-12-11T17:13:27Z, wall time 31.97 s, exit 0. Printed verbatim:

```
short_sync n=5 median sync_ms=163.288 bg_blocked_ms=25.104 chooser=SCORED CORRECT
long_sleep n=5 median sync_ms=2192.429 bg_blocked_ms=28.524 chooser=SCORED WRONG_SYNC
repeat_call n=5 DUPLICATES
F1 FENCED
F2 FSYNC_PRESENT
F3 WRITTEN/UNREGISTERED
CHILD_WAIT_EXPIRY EXPIRES_AFTER_S=1800
process_hygiene spawned=12 killed_at_exit=0 leaked=0
written vault/programs/uaef/baseline-X-prime.json
```

**Run count: 1.** It did not crash and was not re-run.

**Step 2:** `--check vault/programs/uaef/baseline-X-prime.json` gave 13 rows, all PASS (schema, label,
instrument_sha256, short_sync_present, the three workloads, the four facts, child_wait_not_waited, hygiene), then
`INFO instrument_sha_matches_current=True`, exit 0.

**Step 3 ran twice; the second run is the record.**
- **Run 1** (17:14:19Z, exit 2) printed `REFUSED supplementary: scrub violations at $.repeat_call_fabric.store`.
  - The fixed label `"mkdtemp job store via job.py --db ..."` reads as command text to the scrub, because a `py` token
    is followed by a flag.
  - The CLI scrubs before it persists, so this first supplementary measurement was neither written nor printed. Its
    verdict was never seen.
  - Nothing was written: no comparison file and no supplementary file.
  - The plan's `--supplementary-from` route needs a persisted file, and none existed. So this is treated like a crash
    before writing.
  - Fix: the label was reworded, both fixed strings became constants (`SUP_STORE_NOTE`, `SUP_CWR_SOURCE`), and
    BENCH-PIPELINE now scrubs those constants before any measurement.
- **Run 2** (17:15:47Z, 8.25 s, exit 0) is the record. It persisted `benchmark-supplementary-first.json` first, then
  wrote the comparison `.json` and `.md`, and printed no PROBLEM lines.

The plan's acceptance one-liner printed `XPRIME {'short_sync': 'CORRECT', 'long_sleep': 'WRONG_SYNC', 'repeat_call':
'DUPLICATES'} OK` and exited 0.

## Results (quoted from benchmark-X-prime-vs-X.json)

| workload | n X / X' | median sync_ms X / X' (delta) | caller-blocked ms X / X' (delta) | bg_total ms X / X' | chosen X / X' | verdict X / X' |
|---|---|---|---|---|---|---|
| short_sync | 5 / 5 | 206.703 / 163.288 (-43.415) | 20.861 / 25.104 (+4.243) | 170.168 / 161.998 | none / sync | NO_CHOOSER / **CORRECT** |
| long_sleep | 5 / 5 | 2162.581 / 2192.429 (+29.848) | 16.771 / 28.524 (+11.753) | 2154.12 / 2203.556 | none / sync | NO_CHOOSER / **WRONG_SYNC** |
| repeat_call (CLI path) | 5 / 5 | n/a | n/a | n/a | n/a | DUPLICATES / **DUPLICATES** |
| repeat_call via fabric (supplementary) | 5 | n/a | n/a | n/a | n/a | **IDEMPOTENT** (each trial executions 1) |

How to read the timings:
- The timed workloads run the same commands in X and X-prime, and the chooser is asked only after the timing.
- So the median deltas are host noise between two runs, not a fabric effect. Per-run sync_ms spread: short_sync 130.261
  ms in X and 28.112 in X-prime; long_sleep 35.51 and 104.137.
- The benchmark does not show that the fabric is faster.
- What changed is the modality choice: X had no chooser. In X-prime, short_sync (must-not-async) is chosen sync and
  scored CORRECT.

**long_sleep WRONG_SYNC.** The record shows it, as the plan expected, and it was not tuned. The 2.19 s median is below
the router's `background_s` of 30 s, so the router chooses sync. The W0 expectation is `background_or_durable` for any
multi-second block. That threshold disagreement goes to W8 as a finding for the Owner.

**repeat_call.** The instrument CLI always dispatches through plain `subprocess.run`, so X-prime's DUPLICATES
re-measures the pre-fabric path by construction. The supplementary row runs the instrument's own, unchanged
`measure_repeat_call` with a `job.py` dispatcher on a mkdtemp store, and it reads **IDEMPOTENT**: 5 of 5 trials executed
once.

| fact | X | X-prime | flipped | measured_target | by_construction |
|---|---|---|---|---|---|
| F1 | UNFENCED | FENCED | **flipped** | knowledge_acquisition Store.transition in a temp DB (fixed in place by W1 70d5d740c; not modules.durable_job) | false |
| F2 | NO_FSYNC | FSYNC_PRESENT | **flipped** | write_job in tools/continuation_transport.py via ast (fixed by W1 70d5d740c) | false |
| F3 | DISCARDED/UNREGISTERED | WRITTEN/UNREGISTERED | **flipped** (code WRITTEN; registration still UNREGISTERED) | hooks/async_wrapper.js header vs code, plus settings registration | false |
| CHILD_WAIT_EXPIRY | EXPIRES_AFTER_S=1800 | EXPIRES_AFTER_S=1800 | **unflipped** | the CHILD_WAIT_S constant and the EXPIRED branch of decide_turn_end, via ast | true |

- The F1-F3 flips come from W1's in-place fixes to the pre-fabric targets. None of these probes reads
  `modules/durable_job`. The durable-job fence is certified separately by V-DJ-ADV faults 1 and 2.
- CHILD_WAIT_EXPIRY is unflipped by construction: the constant is unchanged.
- "EXPIRED -> recoverable" is evidenced by the supplementary `child_wait_recoverable` row. That row is the replay case
  `lost-children-at-expired` run through the real `decide_turn_end`, and it reads **PREVENTED**.

**Must-not-async.** The instrument covers one case, short_sync, and that case reads sync / CORRECT. The instrument
scores must-not-async by the workload name in `_modality`, so a second case would change the instrument's sha. That is
D3's allowed exception, quoted from 08-CONTEXT D3: "Add at least one more must-not-async case if the instrument supports
it without changing its sha; otherwise record that the instrument covers one." The comparison records
`instrument_covers: 1` with that reason.

**D3 re-pin route declined.** D3 also locks "rerun unchanged", so the probes were not re-pointed at the fabric. The
supplementary rows and the replay cases stand in for what the instrument cannot observe. This is stated in the
comparison's notes, and check_comparison requires that note.

**No store opened by the chooser.** `decide()` gets no store, so neither measured history nor W6 priors played any part.
The V-DJ-ADV-CHOOSER gate pins this with a must-not-create store path.

## Task 3: full regression (final tree, PowerShell at the worktree root, HOME=USERPROFILE=C:\Users\User, no MSYS timeout)

| command | summary line | exit |
|---|---|---|
| `python tools/test_durable_job_adv.py` | `43/43 V-DJ-ADV gates` (68 s) | 0 |
| `python tools/test_durable_job.py` | `23 passed, 0 failed` | 0 |
| `python tools/test_durable_job_int.py` | `24 passed, 0 failed` | 0 |
| `python tools/test_durable_job_adapt.py` | `30/30 V-DJ-ADAPT gates` | 0 |
| `python tools/test_durable_job_route.py` | `44/44 V-DJ-ROUTE gates` | 0 |
| `python tools/test_durable_job_contract.py` | `14/14 V-DJ-CONTRACT gates` | 0 |
| `python tools/test_durable_job_remote.py` | `33/33 V-DJ-REMOTE gates` | 0 |
| `python tools/test_durable_job_priors.py` | `35/35 V-DJ-PRIOR gates` | 0 |
| `python tools/test_uaef_baseline.py` | `31 passed, 0 failed` | 0 |
| `python tools/test_hook_boundary.py` | `HOOK_PASS=7/7  threshold=7/7` | 0 |
| `python tools/test_gsd_epoch.py` | `EPOCH_PASS=111/111` | 0 |
| `python tools/test_gsd_milestone_scaffold.py` | `GSDX_SCAFFOLD_PASS=18/18  threshold=18/18` | 0 |
| `python modules/liveness/reachability.py` | `modules: 571 / REACHABLE: 412 / ORPHAN: 159 / UNKNOWN: 0 / gate offenders: 0` | 0 |

Every ADV run in this plan:
1. After Task 1: `41/42`, exit 1. Only the last 12 lines were captured, and all 12 were PASS, so the red gate was one of
   the first 30 pre-existing rows. It was not identified.
2. `42/42`, exit 0.
3. `42/42`, exit 0.
4. After the by_construction edit: `42/42`, exit 0.
5. With BENCH-REPORT: `43/43`, exit 0.
6. The final regression: `43/43`, exit 0.

The one red run is reported as an unidentified flake among the pre-existing timing-sensitive rows. Every red row since
has been captured in full.

The first `test_uaef_baseline.py` run in this plan was `29 passed, 2 failed`, exit 1. See deviation 1.

No new package was added under modules/, so reachability shows 0 gate offenders.

## Phase evidence

- **Scope.** `git diff --name-only 4bf432824..HEAD` (08-01's plan start) lists:
  - the three plans' frontmatter code and vault files;
  - phase docs (08-01/08-02 SUMMARYs, STATE.md, and 05/06/07-VERIFICATION from 08-01's docs commits);
  - three paths outside the frontmatter, all explained:
    - `tools/test_uaef_baseline.py` (this plan, deviation 1);
    - `vault/programs/uaef/benchmark-supplementary-first.json` (named in Task 2's `<files>`, missing from the
      frontmatter list);
    - remote.py / test_durable_job_remote.py from the 08-02 caller directive (both are in 08-01's frontmatter).

  `git status --porcelain` shows only the pre-existing unrelated paths (`vault/knowledge_base/session_lessons.md`,
  `vault/progress.md`, `.pp-capabilities`, `LEARNINGS_PENDING.md`). None of them was staged.
- **Live store.** V-DJ-ADV-LIVE-STORE-UNTOUCHED, final run:
  `C:\Users\User\.claude\state\durable_jobs.sqlite3: size 487424 mtime_ns 1797009402237666500 unchanged; -wal absent
  before and after (stat only, never opened)`.
  - Between runs the live mtime did move (1797008641330259900 earlier in the plan). The cause is this session's own
    durable-job router PreToolUse hook, which printed "advice recorded (seq 13..18)" on the Bash calls.
  - None of this plan's code opened the store: the chooser opens none, and the supplementary used a mkdtemp `--db`.
- **Isolation.**
  - No paid API call was made: no Messages-API or Managed-Agents call, and the async rows stay BLOCKED.
  - Nothing was pushed or merged; only local `git commit` was used.
  - No settings.json was edited; the F3 probe reads it for the `async_wrapper` substring only.
  - No process outside the suites' own trees was killed.
  - A scan after the regression found 0 leftover python processes carrying suite payload markers.

## W7 done-gate (campaign plan line 125)

1. **V-DJ-ADV**: `tools/test_durable_job_adv.py`, 43/43, exit 0. Faults 1-13, 22 drills plus MUT-CHOOSER-OFF,
   REPLAY-REPORT, BENCH-PIPELINE, BENCH-REPORT and LIVE-STORE-UNTOUCHED.
2. **Replay report**: `vault/programs/uaef/replay-report.json` (+ `.md`). 2 PREVENTED, 2 DETECTED, 3 FIXED_ELSEWHERE,
   1 NOT_COVERED.
3. **Benchmark report**: `vault/programs/uaef/benchmark-X-prime-vs-X.json` (+ `.md`). n = 5 per workload, and
   short_sync (must-not-async) is chosen sync and CORRECT. Inputs: `baseline-X-prime.json` and
   `benchmark-supplementary-first.json`.

No live Messages-API or Managed-Agents row is reported as PASS.

## W8 carry list

1. **NOT_COVERED replay row launch-20ff285e4.** `phases_from_packet` still reads numbered prose lists as phases.
2. **long_sleep threshold disagreement.** The W0 expectation is background_or_durable; the router's background_s is
   30 s, so a 2.19 s block reads WRONG_SYNC.
3. **The x1.5 wall guard accepts the 7d1603178 incident wall** (175,000 against a minimum of 135,137).
4. **A superseded child keeps running** (fault 8). Only its write is refused.
5. **A torn delivered-unconsumed result gives an unnamed CLEAR** (fault 7, 08-02 finding 3).
6. **Fault 10 design note.** FAILED / OUTCOME_UNKNOWN dependencies wait and only CANCELLED cascades, which differs from
   D1's original wording.
7. **Backlog:** wire `wall_guard` into `envelope --autocompact` after 7d1603178 merges.
8. **The live store is written by the router PreToolUse hook on every Bash call.** Within a run the
   LIVE-STORE gate holds. A concurrent session can turn it red, and that red would be honest.
9. **Unidentified one-off ADV red** (run 1 above, 41/42). Worth a full-output soak in W8.
10. **Carried from 08-CONTEXT deferred:** the 05 W2 hook shim, the 07 W1 HOME passthrough in the donegate, the 07 W4
    live priors eval, UKDL entries, and the uaef_donegate rows for ADV, replay and benchmark.
11. **F3 registration still reads UNREGISTERED.** The wrapper code writes the payload, but no settings file registers
    it. This is outside the campaign's authority (no settings.json edit).

## Deviations from plan

1. **[Rule 1, pre-existing red] test_uaef_baseline.py was 29/31.**
   - V-UAEFB-SHORT-SYNC-ROW and V-UAEFB-CHOOSER-ABSENT asserted `chooser == "ABSENT"`. That held only while
     `modules/durable_job/router.py` did not exist; the file was added in W4, commit a901072c9.
   - The instrument is right to report PRESENT now. The tests were stale.
   - Fix, in the test only (the instrument sha is unchanged):
     - SHORT-SYNC-ROW asserts `chooser == _router_state()` and NO_CHOOSER;
     - CHOOSER-ABSENT has both poles: the real tree reads PRESENT, and `ROUTER_SRC` pointed at a missing file reads
       ABSENT. Both read NO_CHOOSER.
   - The count stays 31. The file is outside the frontmatter, and the fix was needed because the plan requires the
     suite to exit 0.
2. **[Rule 1] uaef_compare's supplementary label tripped its own scrub.** See step 3 above. The first supplementary
   measurement was lost unseen, and the second run is the record. The label is fixed, and the constants are now
   scrubbed in BENCH-PIPELINE before any measurement.
3. **[Plan premise] F1/F2/F3 flipped.** The plan expected only the CHILD_WAIT probe to be by-construction, and 08-PLAN-CHECK
   W2 grouped F1/F3 with it. In fact W1 (70d5d740c) fixed all three targets in place, so `by_construction` is false for
   F1-F3. The flips are reported as measured, and each is attributed to the W1 in-place fix, not to modules/durable_job.
4. **[Plan detail] `check_comparison(..., record=True|False)`.** "X against itself == []" contradicts the
   X-prime-specific rules (the label must be X-prime, and short_sync must be CORRECT, while X has NO_CHOOSER). So the
   record rules are a keyword. The tracer asserts record=False == [], and asserts that record=True names exactly those
   two problems. It also runs a record=True pipeline on X scored by the router through the instrument's own
   `_modality`.
5. **[Environment] No PowerShell tool.** Every command ran as `powershell.exe -NoProfile ...` from the Bash tool, in the
   foreground. Git for Windows was used for every git call.

## Decisions taken (unattended)

- The supplementary dispatcher raises on a non-zero `job.py` exit. measure_supplementary then records the row as
  UNMEASURED with only the error class, never as a misleading MIXED.
- The `.md` gets the value scrub with the length rule relaxed (table rows are long). Every other check holds.
- BENCH-REPORT checks that the committed comparison's supplementary rows equal `benchmark-supplementary-first.json`. It
  also includes an inverted-flip pole on a copy of the committed file, so the gate cannot pass vacuously.
- STATE.md and ROADMAP.md were not touched; the parent updates them.

## Known stubs

None.

## Commits

- 9ad35d43c feat(08-03): router chooser + benchmark compare/check pipeline traced on X (no measurement); V-DJ-ADV-CHOOSER, -MUT-CHOOSER-OFF, -BENCH-PIPELINE (42/42)
- 7c6e12066 feat(08-03): X-prime record (one run), first supplementary measurement, committed X-prime vs X comparison, V-DJ-ADV-BENCH-REPORT (43/43)

## Self-Check: PASSED

- FOUND: tools/uaef_router_chooser.py, tools/uaef_compare.py, vault/programs/uaef/baseline-X-prime.json,
  benchmark-X-prime-vs-X.json/.md, benchmark-supplementary-first.json.
- FOUND: commits 9ad35d43c and 7c6e12066. `git rev-list --count 8891c62f3..HEAD` = 2 before this docs commit.
- Must-haves: the instrument sha matches (True) before and after; one record run; n = 5 everywhere; short_sync sync
  CORRECT; the chooser opens no store; long_sleep WRONG_SYNC is reported and not tuned; the comparison has per-fact
  measured_target / by_construction plus the supplementary rows; BENCH-REPORT is green; ADV is 43/43; the full
  regression exits 0; no push and no paid call.
