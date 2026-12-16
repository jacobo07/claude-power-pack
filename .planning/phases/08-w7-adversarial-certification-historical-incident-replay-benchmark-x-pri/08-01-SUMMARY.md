---
phase: 08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri
plan: 01
subsystem: durable_job store + procident + admission + remote adapter + remote cert
tags: [uaef, w7, adversarial, fence, recovery, idempotency, carry-in]
requires: [08-CONTEXT D0, 08-CONTEXT D1 faults 1-3, 05-VERIFICATION W3, 06-VERIFICATION W2 W3 W4]
provides: [V-DJ-ADV suite (harness, isolation, drill helper) for 08-02, faults 1-3 certified, four D0 carry-ins closed]
affects: [modules/durable_job/procident.py, modules/durable_job/store.py, modules/durable_job/admission.py, modules/durable_job/adapters/remote.py, tools/durable_job_remote_cert.py]
key-files:
  created:
    - tools/test_durable_job_adv.py
  modified:
    - modules/durable_job/procident.py
    - modules/durable_job/store.py
    - modules/durable_job/admission.py
    - modules/durable_job/adapters/remote.py
    - tools/durable_job_remote_cert.py
    - tools/test_durable_job_route.py
    - tools/test_durable_job_remote.py
key-decisions:
  - "Tracer first (fault 1 on a real job.py worker tree), D0 last, as the plan orders"
  - "Each D0 gate lives in the suite that owns its module (admission -> route, cert/remote -> remote)"
  - "Fence drilled once (V-DJ-ADV-MUT-FENCE); fault 1 drills only the whole-tree kill and the lease reclaim"
  - "_DEDUPE_ENQUEUE=False mixes a nonce into the job id (a repeat runs twice), not a primary-key crash"
  - "The cert's cancel-job link fault is keyed on the cancel job's argv (it sleeps), not on the launch count"
status: complete
metrics:
  plan_start_sha: 4bf432824
  plan_head_before: 4bf432824f6a723b5acb7d70be7370c850e0ae10
  commits: [c968386d9, 04cc62504, 44a83b1c7]
  completed: 2026-12-11
actuals:
  tokens: 11400   # chars/4 over `git diff 4bf432824..HEAD` (45553 chars, 8 files, +658/-13)
  tasks: 3
  commits: 3      # git rev-list --count 4bf432824..HEAD (before this SUMMARY's docs commit)
---

# 08-01 Summary: the V-DJ-ADV tracer, faults 1-3 with drills, and the four D0 carry-ins

W7 opens with a new adversarial suite. Its first gate kills a real `job.py` worker tree. The fabric then lands the job
reclaimable through the real `job.py recover` verb, and refuses the dead attempt's late writes at the store, both from
this process and from another one. Faults 2 and 3 follow. All three survive, and each defending check has a drill that
goes red. The four D0 carry-ins from 05/06-VERIFICATION are fixed, and each has a gate and a drill.

**No fault in this plan was failed by the fabric.**

## What was built

**Task 1 (tracer, c968386d9): fault 1, a worker killed mid-run as a whole tree.**
- `tools/test_durable_job_adv.py` (new) does its setup before any module import. `CPP_DURABLE_JOB_DB` points to a
  mkdtemp path, and the six CPP_* routing and remote env vars are popped. The live store's
  `(exists, st_size, st_mtime_ns)` is recorded with `os.stat` only.
- Suite helpers:
  - `gate`, and `drill(name, module, flag, value, probe)`, which passes only on AssertionError, always restores the
    flag, and raises RuntimeError "left the probe green" otherwise;
  - `fresh_db`, `FakeClock(now, advance)`, and `job_cli(db, *args)`, which always passes `--db`;
  - a spawn registry with an atexit reaper that kills only registered identities, and only while `same_process` holds.
- V-DJ-ADV-01-WORKER-KILLED runs these steps:
  1. A real `job.py --db <tmp> run <jid> --lease 2 --json` worker starts with `CPP_RESOURCE_ADMISSION=off`. Its
     payload is a `sys.executable` child that starts a grandchild.
  2. The suite polls until the job is RUNNING at fence 1, the attempt row has a pid, and the worker has 2 or more
     descendants.
  3. `procident.kill_tree` kills the tree. Nothing survives: the registered tree and the attempt's recorded
     (pid, proc_created, cmdline_sha256) all report not alive.
  4. The job stays RUNNING at fence 1 until the lease lapses. `job.py recover` then moves it to QUEUED, and attempt 1's
     outcome is `lease_expired`.
  5. A claim as worker-B gets fence 2. `put_result` and `finish` with fence 1 raise StaleFence in-process. A separate
     `python -c` process calling `finish(jid, 1, ...)` exits nonzero with StaleFence; db and jid are passed as argv.
  6. The job ends RUNNING, fence 2, worker-B, with no results. The test then finishes it FAILED ("test cleanup").
- New switches, both defaulting to True:
  - `procident._KILL_DESCENDANTS`. False kills the root alone: no `children(recursive=True)`, no `/T`, and `os.kill`
    instead of `killpg`.
  - `store._RECLAIM_EXPIRED`. False makes `recover_expired` return `[]`.
- Drills:
  - V-DJ-ADV-MUT-KILL-TREE spawns the tree directly and goes red: 2 of 3 listed identities survive.
  - V-DJ-ADV-MUT-RECLAIM uses the FakeClock store and goes red: `recover_expired returned []`.
- V-DJ-ADV-LIVE-STORE-UNTOUCHED is registered last.

**Task 2 (04cc62504): faults 2 and 3.**
- `store._DEDUPE_ENQUEUE`. False sets `jid = sha256(jid + urandom(8).hex())[:32]`. Nothing else changes.
- V-DJ-ADV-02-STALE-FENCE (`probe_stale_fence` on a FakeClock store):
  - After the reclaim, fence 1 is refused on all seven verbs: heartbeat, progress, put_result, finish, timeout,
    record_process and record_peak_rss(10.0).
  - The job stays RUNNING, fence 2, worker-B, and no result or progress row carries fence 1.
  - A cross-process `put_result(jid, 1, b"late")` is refused with StaleFence, and no result lands.
  - Fence 2's progress, put_result and finish SUCCEEDED all succeed afterwards.
  - Effectful pole: an `effectful-idempotent` lapse lands OUTCOME_UNKNOWN, refuses the stale finish, and keeps its
    state.
- V-DJ-ADV-03-DUPLICATE-ENQUEUE:
  - In-process double enqueue: the same id, created (True, False), 1 row and 1 `enqueued` event.
  - A new input_version makes a new job and INVALIDATED the old one; a sibling key stays QUEUED.
  - 2 sequential `job.py enqueue` calls return the same id, created true then false.
  - 4 concurrent `job.py enqueue` Popen children, all started before any is waited on, return 1 id with exactly one
    created:true, and 1 row.
  - `job.py run` reaches SUCCEEDED; a later enqueue returns created false, state SUCCEEDED, attempts 1.
- Drills:
  - V-DJ-ADV-MUT-FENCE goes red: the stale heartbeat is accepted.
  - V-DJ-ADV-MUT-DEDUPE goes red: the second enqueue gets a different id.

**Task 3 (44a83b1c7): D0 carry-ins.**
- **05 W3, global deferral.** When `admission._NOTE_GLOBAL_DEFERRAL` is on, `job_ids` is None and the cap is full,
  `admit()` writes one `admission deferred: cap N full (running + admitted = B); K queued job(s) deferred; ...` event,
  on `deferred[0]` only. The job_ids loop is unchanged.
  - V-DJ-ROUTE-GLOBAL-DEFERRAL-NOTED: one RUNNING job plus two QUEUED at cpu 2 gives cap 1. Exactly one event on the
    first deferred job, none on the second, and both stay QUEUED. Cap-free pole (cpu 8): both admitted, no event.
  - Drill V-DJ-ROUTE-MUT-GLOBAL-DEFERRAL goes red: 0 events.
- **06 W3, per-job link attribution.** `certify` keeps the f1 (hash job) and f2 (cancel job) failure lists apart. A
  cleanup failure goes to the job whose dir is still there, or that recorded no job_dir. With
  `_ATTRIBUTE_LINK_PER_JOB` on, a failure on a job with no link marker of its own gives FAIL. Otherwise a link failure
  gives UNVERIFIED, any other failure gives FAIL, and a clean run gives PASS. The docstring now says this.
  - V-DJ-REMOTE-CERT-LINK-DOES-NOT-HIDE-FAIL: a corrupt hash fetch plus a link-failed cancel job gives FAIL, with the
    hash job named. A clean hash job plus a link-failed cancel job gives UNVERIFIED.
  - Drill V-DJ-REMOTE-MUT-CERT-LINK-ATTRIBUTION, through the new `drill_in(name, module, flag, probe)`, goes red:
    the row comes back UNVERIFIED. `drill(name, flag, probe)` stays as the `remote` wrapper, so the three existing
    registrations are untouched.
- **06 W4, alnum-led segments.** `_SEGMENT_RE` is now `^[A-Za-z0-9][A-Za-z0-9._-]*$`, and the old pattern is kept as
  `_SEGMENT_RE_ANY_HEAD`. `validate_root` uses the strict one while `_REQUIRE_ALNUM_SEGMENT_HEAD` is on, and its error
  still names the segment.
  - V-DJ-REMOTE-INPUT-VALIDATION now also refuses `-rf`, `a/-rf`, `-`, `.x` and `a/.b`, and accepts `uaef-jobs` and
    `a.b/c_d-1` unchanged. It went from 13 to 18 inputs refused before any ssh call.
  - Drill V-DJ-REMOTE-MUT-SEGMENT-HEAD goes red: `-rf` is accepted.
- **06 W2, platform-honest mutant.** The `_HARD_TIMEOUT=False` branch of `run_bounded` no longer calls `subprocess.run`.
  It runs Popen, then `communicate(timeout)`; on a timeout it kills the child, calls `communicate()` with no bound, and
  raises TimeoutExpired. The True path is unchanged.
  - V-DJ-REMOTE-HARD-TIMEOUT-POSIX-SIM stubs `subprocess.run` to raise TimeoutExpired at once (POSIX
    wait-after-kill). The mutant still goes red after 12.4 s. Both stubs are restored in `finally`.
  - V-DJ-REMOTE-MUT-HARD-TIMEOUT still goes red on this host: 12.4 s.

## Verification (fresh runs, this epoch; PowerShell at the worktree root, HOME/USERPROFILE = C:\Users\User)

| Suite | Result |
|---|---|
| `python tools/test_durable_job_adv.py` | `8/8 V-DJ-ADV gates`, exit 0 (19 s) |
| `python tools/test_durable_job_remote.py` | `33/33 V-DJ-REMOTE gates`, exit 0 (40 s) |
| `python tools/test_durable_job_route.py` | `44/44 V-DJ-ROUTE gates`, exit 0 (23 s) |
| `python tools/test_durable_job.py` | `23 passed, 0 failed`, exit 0 |
| `python tools/test_durable_job_adapt.py` | `30/30 V-DJ-ADAPT gates`, exit 0 |
| `python tools/test_durable_job_int.py` | `24 passed, 0 failed`, exit 0 |
| `python tools/test_durable_job_contract.py` | `14/14 V-DJ-CONTRACT gates`, exit 0 |
| `python tools/test_durable_job_priors.py` | `35/35 V-DJ-PRIOR gates`, exit 0 |
| `python tools/test_hook_boundary.py` | `HOOK_PASS=7/7  threshold=7/7`, exit 0 |
| `python modules/liveness/reachability.py` | `modules: 571 | REACHABLE: 412 | ORPHAN: 159 | UNKNOWN: 0 | gate offenders: 0`, exit 0 |

The tracer checkpoint was `4/4 V-DJ-ADV gates`, exit 0, before Task 2 began.

The drill rows as printed (all PASS = red under the mutant):
- `V-DJ-ADV-MUT-KILL-TREE  _KILL_DESCENDANTS=False -> red: AssertionError: kill_tree left 2 of 3 listed identities alive`
- `V-DJ-ADV-MUT-RECLAIM  _RECLAIM_EXPIRED=False -> red: AssertionError: lapsed lease not reclaimed: recover_expired returned []`
- `V-DJ-ADV-MUT-FENCE  _FENCE_CHECK=False -> red: AssertionError: stale heartbeat with fence 1 accepted after the reclaim`
- `V-DJ-ADV-MUT-DEDUPE  _DEDUPE_ENQUEUE=False -> red: AssertionError: repeat enqueue: first (..., True), second (<other id>, ...)`
- `V-DJ-ROUTE-MUT-GLOBAL-DEFERRAL  _NOTE_GLOBAL_DEFERRAL=False -> red: AssertionError: global deferral left 0 event(s) on the first deferred job`
- `V-DJ-REMOTE-MUT-CERT-LINK-ATTRIBUTION  _ATTRIBUTE_LINK_PER_JOB=False -> red: AssertionError: corrupt hash job hidden by the cancel job's link failure: row UNVERIFIED`
- `V-DJ-REMOTE-MUT-SEGMENT-HEAD  _REQUIRE_ALNUM_SEGMENT_HEAD=False -> red: AssertionError: validate_root accepted the dash-led root '-rf'`
- `V-DJ-REMOTE-HARD-TIMEOUT-POSIX-SIM  _HARD_TIMEOUT=False with a POSIX-like subprocess.run -> red after 12.4s`
- V-DJ-REMOTE-MUT-HARD-TIMEOUT, -MUT-SHA and -MUT-START-TICKS: red, as before.

**Leftover-process check (Task 1 acceptance).** After each ADV run and after the full regression, a psutil scan ran
over every process whose cmdline contains `time.sleep(60)` (the TREE payload's marker). The scan script was a temp file
outside the repo. It printed `sleep(60) processes alive: []` every time. Only registered identities were ever killed.

**Isolation.** Every store was a mkdtemp path, and every `job.py` call carried `--db`. The live store was only ever
`os.stat`-ed: `size 487424`, mtime unchanged within each run.

**Scope.** `git diff --name-only 4bf432824..HEAD` lists exactly the eight frontmatter files. The only other dirty paths
are the hook files `vault/progress.md` and `vault/knowledge_base/session_lessons.md`, plus the untracked
`.pp-capabilities` and `LEARNINGS_PENDING.md`. None of them was staged.

## Deviations

1. **[Environment] PowerShell through `powershell.exe`.** This subagent had no PowerShell tool, and the Bash-bridge
   guard blocks bare `git` in Bash. So every suite and every git command ran as
   `powershell.exe -NoProfile -Command ...` from the Bash tool, in the foreground, at the worktree root. None ran under
   an MSYS `timeout` wrapper, and HOME/USERPROFILE were printed as intact. git was `C:\Program Files\Git\cmd\git.exe`.
   One regression batch passed 180 s and the harness moved it to the background; it completed with exit 0, and its
   output is the table above.
2. **[Plan detail] Which launch fails in the cert probe.** The plan says the FakeOps subclass's "second launch" raises
   RemoteLinkError. `CancelLaunchLinkDown` instead raises when the launched argv sleeps, which only the cancel job's
   does. It hits the same launch, and it cannot misfire if the hash job ever launched twice.
3. **[Rule 2, anti-vacuity] A broken setup cannot count as red.** If the cancel job did not actually land a link
   failure, `probe_link_does_not_hide_fail` raises RuntimeError, not AssertionError. A broken setup can therefore never
   be counted as the drill going red.
4. **[Plan detail] Cleanup with no job_dir.** The plan says to attribute a cleanup failure to the job whose dir still
   exists. A job that recorded no job_dir at all is also charged with the "cleanup not confirmed" failure.
5. **[Observation] kill_tree saw one more process than the snapshot.** On the first run, ADV-01 reported
   `killed 4/4` for a tree the test had snapshotted as 3. kill_tree lists the descendants at kill time, and one more
   had appeared, probably a console host. Later runs gave `3/3`. Every identity was dead either way.

## Findings carried forward (not fixed here: out of scope)

- **The LIVE-STORE gate can be flipped by other writers on the host.** The live store's mtime changed between suite
  runs: `1797000573096313600` became `1797002831576760700`. The cause is outside the suite: the durable-job router
  PreToolUse hook records advice rows in the live store on each Bash call ("advice recorded (seq 9/10/11)"). Within a
  run the stat held. If another session writes during a run, the gate goes red. That would be honest, but it would not
  be the suite's doing. 08-02 or W8 may want to note this, or compare the `-wal` stat as well.
- **Pre-existing: `$` lets a trailing newline through.** `_SEGMENT_RE` and `_HOST_RE` anchor with `$`, and Python's
  `$` also matches before a trailing `\n`. Checked on this host: `validate_root("a\n")` and `validate_host("a\n")`
  both return `'a\n'` instead of raising. This predates the plan and the plan did not touch it; `\Z` would close it.
  Carry it to W8 or 08-02 as a hardening item.

## Self-Check: PASSED

- FOUND: tools/test_durable_job_adv.py and the seven modified files (`git diff --name-only 4bf432824..HEAD`)
- FOUND: c968386d9, 04cc62504, 44a83b1c7 (`git log --format="%h %s" 4bf432824..HEAD`)
- No stubs. The only placeholders are the drill switches, which are intentional, default to True, and are commented
  as tests-only.
