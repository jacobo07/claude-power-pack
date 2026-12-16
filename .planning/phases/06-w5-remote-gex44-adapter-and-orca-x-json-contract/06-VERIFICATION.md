---
phase: 06-w5-remote-gex44-adapter-and-orca-x-json-contract
verified: 2026-12-11T13:30:00Z
status: passed
score: 19/19 must-haves verified
covered_files:
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-01-PLAN.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-01-SUMMARY.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-02-PLAN.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-02-SUMMARY.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-03-PLAN.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-03-SUMMARY.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-CONTEXT.md
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-remote-live-run3-pass.json
  - .planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-remote-live.json
  - modules/durable_job/adapters/__init__.py
  - modules/durable_job/adapters/remote.py
  - modules/durable_job/admission.py
  - modules/durable_job/contract/__init__.py
  - modules/durable_job/contract/checker.py
  - modules/durable_job/contract/job_v1.schema.json
  - tools/durable_job_remote_cert.py
  - tools/job.py
  - tools/test_durable_job_contract.py
  - tools/test_durable_job_remote.py
  - vault/liveness/reachability_registry.json
  - vault/plans/deferred-backlog.md
covered_digest: "v1:sha256:b3e70e289f36184a877143f39914df320e086bd46363b5d080b606fafb6f971a"
behavior_unverified: 0
overrides_applied: 0
re_verified: 2026-12-11T15:00:00Z
---

# Phase 6: W5 Remote GEX44 adapter and Orca X JSON contract -- Verification Report

**Phase goal:** a `remote` adapter on the W3 contract that runs a job on GEX44 over direct ssh and lands every
outcome through the fenced store. It checks result integrity with a local sha256, kills only after an identity check,
handles timeout and link loss by job class, and reports its capability as PASS or UNVERIFIED, never BLOCKED. Plus a
frozen `uaef.job.v1` JSON contract for Orca X on `tools/job.py status|list|cancel|results --json`.
Done-gate (campaign plan line 123): the contract test with negative controls, and live remote run evidence (PASS) or
an UNVERIFIED record with probe evidence.
**Verified:** 2026-12-11
**Status:** passed (with 4 non-blocking warnings and some info items, below)
**Re-verification:** No (initial)

## Commands run and results

The verifier ran every command itself, from the repo root, at HEAD 28f6d47cb. No SUMMARY counts were reused. Nothing
contacted GEX44 or any network host: the cert tool ran only with `--help`, and every V-DJ-REMOTE gate uses FakeOps or
a recording runner.

| Command | Exit | Last line / result |
| --- | --- | --- |
| `python tools/test_durable_job_contract.py` | 0 | `14/14 V-DJ-CONTRACT gates`. The 4 negative controls name `state`/`fence`; MUT-EMITTER patches the real emitter |
| `python tools/test_durable_job_remote.py` | 0 | `28/28 V-DJ-REMOTE gates`. All 3 drills go red under their mutant: MUT-SHA `('pure','SUCCEEDED')`, MUT-START-TICKS "kill_group sent to a recycled pid", MUT-HARD-TIMEOUT "1 s timeout took 13.0s" |
| `python tools/test_durable_job.py` | 0 | `23 passed, 0 failed` |
| `python tools/test_durable_job_adapt.py` | 0 | `30/30 V-DJ-ADAPT gates` |
| `python tools/test_durable_job_int.py` | 0 | `24 passed, 0 failed` |
| `python tools/test_durable_job_route.py` | 0 | `40/40 V-DJ-ROUTE gates`. All 6 route drills, MUT-CAP included, still go red |
| `python tools/test_hook_boundary.py` | 0 | `HOOK_PASS=7/7  threshold=7/7` |
| `python modules/liveness/reachability.py` | 0 | `570 modules, 411 REACHABLE, 159 ORPHAN, 0 UNKNOWN, gate offenders: 0`. No `durable_job/*` unit and no `durable_job_remote_cert` in the ORPHAN list. The last table row printed is `tower/evidence ORPHAN` |
| `python tools/job.py run --help` | 0 | lists `--adapter {inline,remote}`; last line `--json` |
| `python tools/durable_job_remote_cert.py --help` | 0 | epilog `exit codes: 0 PASS, 2 UNVERIFIED (...), 1 FAIL (host reached, adapter misbehaved: fix remote.py)` |
| 06-03-PLAN Task 2 `<automated>` evidence check | 0 | `EVIDENCE UNVERIFIED OK` |
| Expected-hash recompute (`sha256(sha256(b'uaef-w5-live').hexdigest()+'\n')`) | 0 | `d0ffb482...7077512`, equal to run 3's `expected_sha256`, `local_sha256`, `remote_sha256` and `result_sha256` |
| Schema BOM check (first 3 bytes of job_v1.schema.json) | 0 | `7b 0a 20`: no BOM |
| `git ls-files` of the phase dir | 0 | both evidence JSONs are tracked; 06-remote-live.json was added in 28f6d47cb |
| Debt-marker scan (the GSD Step 7 marker set, plus the 06-02 Task 1 placeholder raises) over all phase code and tests | 1 (no match) | none: the 06-02 Task 1 placeholder branches were all replaced |
| `verification.cjs::computeCoveredDigest` over covered_files | 0 | covered_digest above |

## Goal Achievement

### Observable truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | (06-01) `status <id> --json` prints one object with `schema_version` "uaef.job.v1" and the D4 key set, exit 0 | VERIFIED | `_print` puts schema_version first in every JSON dict (job.py:48-52). `cmd_status` builds the object through `contract.job_view` (job.py:80-90). V-DJ-CONTRACT-TRACER runs a real subprocess and validates the output against the checked-in schema |
| 2 | (06-01) `list --json` has `jobs` of status-shaped elements; `cancel --json` has job_id/outcome/state; `results` has the status set plus `results` | VERIFIED | job.py:93-121; V-DJ-CONTRACT-LIST, -CANCEL (three poles cancelled/requested/already_terminal), -RESULTS |
| 3 | (06-01) unknown job_id on status/results/cancel with --json prints JSON `error` and exits non-zero | VERIFIED | `_not_found` (job.py:71-77) and main's DurableJobError path (job.py:280-284, `getattr(a,"json",False)`); V-DJ-CONTRACT-ERROR-STATUS/-RESULTS/-CANCEL |
| 4 | (06-01) drop key, rename `state`, type change turn the suite red; added key stays green | VERIFIED | MUT-DROP-KEY, MUT-RENAME-STATE (status and list), MUT-TYPE (fence as str, cancel_requested as 1), MUT-EMITTER (a broken `job_view` called through the real `job.main`). ADDITIVE-OK is the positive pole. The checker rejects a bool as an integer (checker.py:16) |
| 5 | (06-01) schema is a checked-in JSON file validated by an in-repo stdlib checker; no new dependency | VERIFIED | `contract/job_v1.schema.json` has no BOM, and checker.py imports nothing outside stdlib. SCHEMA-PINS-D4 pins the required set; STATE-ENUM-SYNC pins the enums to store.STATES/JOB_CLASSES |
| 6 | (06-01) Orca not edited; adoption is one backlog item | VERIFIED | `## D49 -- Orca X adopts the uaef.job.v1 JSON contract` at deferred-backlog.md:2071, after D48; no Orca path in git status |
| 7 | (06-02) a pure job through RemoteAdapter (fake ops) goes enqueue, fenced claim, launch, poll, fetch, local sha == remote sha, put_result, SUCCEEDED; `job.py run --adapter remote` reaches the same path | VERIFIED | remote.py:441-480, 532-627. job.py:142-166 resolves the adapter through `ADAPTERS["remote"]` (adapters/__init__.py:9). V-DJ-REMOTE-TRACER, -CLI-ADAPTER |
| 8 | (06-02) a sha mismatch is never SUCCEEDED and stores no result row: pure FAILED `integrity:`, effectful OUTCOME_UNKNOWN | VERIFIED | remote.py:611-618 calls finish before any put_result. V-DJ-REMOTE-SHA-MISMATCH asserts `results == []` and the reason prefix for both classes; drill MUT-SHA goes red |
| 9 | (06-02) cancel kills the group only when the recorded (pid, start_ticks) match the live process; a recycled pid gets no kill | VERIFIED | `_stop` checks locally (remote.py:499-514); kill_script re-checks on the remote before `kill -- -PGID` (remote.py:328-340). V-DJ-REMOTE-CANCEL-MATCH: exactly one kill, with the recorded ticks. -CANCEL-PID-REUSE: 0 kills and a "kill refused" note. Drill MUT-START-TICKS goes red |
| 10 | (06-02) a timeout or lost link on an effectful job -> OUTCOME_UNKNOWN, never FAILED; a pure job on a lost link stays reclaimable, and its stale attempt is rejected at the store | VERIFIED | remote.py:559-586. Gates V-DJ-REMOTE-TIMEOUT-EFFECTFUL/-PURE, -LINK-LOST-EFFECTFUL and -STALE-FENCE. -LINK-LOST-PURE-RECLAIM: recover_expired moves the job to QUEUED, fence 2 is claimed, a fence-1 landing raises StaleFence, rows unchanged |
| 11 | (06-02) `remote_exec` is PASS only when the bounded BatchMode probe exits 0; missing ssh or key, unreachable, auth refused and timeout are UNVERIFIED with a class; never BLOCKED | VERIFIED | `SshOps.probe` (remote.py:217-235) and `capabilities` (remote.py:432-436) can only produce PASS or UNVERIFIED. V-DJ-REMOTE-UNREACHABLE-UNVERIFIED (6 classes, count_pass 1), -NEVER-BLOCKED |
| 12 | (06-02) every ssh call is argv-only with BatchMode, ConnectTimeout, the key and a hard local timeout; stdin is DEVNULL (probe) or a no-BOM LF script file; no test touches the network | VERIFIED | `_argv` remote.py:207-215, `script` remote.py:237-263, `run_bounded` remote.py:52-75. V-DJ-REMOTE-SSH-ARGV: 7 calls, every timeout above the connect budget, no shell. -SCRIPT-HYGIENE. -HARD-TIMEOUT: a 1 s timeout with a pipe-holding grandchild raised after 6.1 s. See W2 |
| 13 | (06-02) removing the sha compare or the start_ticks check turns the suite red | VERIFIED | Drills MUT-SHA and MUT-START-TICKS (test_durable_job_remote.py:63-74, 765-766). Each probe is green with its switch on (the SHA-MISMATCH and CANCEL-PID-REUSE gates) and red with it off, so each drill goes red only by its own switch |
| 14 | (06-03) `06-remote-live.json` exists, is committed, and its row is PASS or UNVERIFIED | VERIFIED | tracked, commit 28f6d47cb; row `UNVERIFIED`; the plan's Task 2 evidence check prints `EVIDENCE UNVERIFIED OK`, exit 0 |
| 15 | (06-03) the row is PASS only if all hold: the probe reached the host; the hash job SUCCEEDED with result == local == remote == expected sha; it was acked delivered then consumed; the cancel kill matched identity and the process is gone; both dirs were cleaned | VERIFIED | `certify` (durable_job_remote_cert.py:237-278), with `_hash_job` (158-187) and `_cancel_job` (190-234). Every unmet criterion is appended to `failures`; PASS needs an empty list and no link marker. V-DJ-REMOTE-CERT-PASS-SHAPE; -CERT-NOT-PASS-ON-CORRUPT requires FAIL exactly. The run-3 file meets every criterion, and its sha matches the verifier's own recompute |
| 16 | (06-03) an UNVERIFIED row carries the probe rc, class, scrubbed stderr head and reason, and is never counted by count_pass | VERIFIED | canonical file: rc 255, class unreachable, stderr_head (banner abort), reason `probe unreachable: remote_exec UNVERIFIED`, `count_pass: 0`. V-DJ-REMOTE-CERT-UNVERIFIED (main exit 2, no launch), -CERT-SCRUB |
| 17 | (06-03) the live run spawned only ssh to the alias, wrote only under ~/uaef-jobs/, used no dispatcher or mission slot, and killed only its own process | VERIFIED (by code construction plus evidence) | SshOps spawns only `ssh_path` (remote.py:212-215). Every script does `cd "$HOME"` and uses only the validated `<root>/<32-hex>/<int>` dir (remote.py:275-354). A kill comes only after both identity checks. Run-3 evidence: `spawned: ["ssh.EXE"]`, `dispatcher_used: false`, `identity_match: true`, `calls: 1`. See Info: the spawned field cannot detect other spawns |
| 18 | (06-03) the certification logic is gated offline: an unreachable fake gives UNVERIFIED with exit 2; a corrupt fetch never gives PASS | VERIFIED | V-DJ-REMOTE-CERT-UNVERIFIED (rc 2), -CERT-NOT-PASS-ON-CORRUPT (row FAIL). -CERT-LINK-UNVERIFIED: a link failure gives UNVERIFIED, and an integrity reason is not read as a link failure |
| 19 | (ROADMAP SC 1, campaign done-gate) the contract test has negative controls, AND the live run is PASS or an UNVERIFIED record with probe evidence, with the evidence committed | VERIFIED | Truths 1-6: 14/14 gates, including 4 MUT gates. Truths 14-16: a committed UNVERIFIED row with rc, class and stderr. The live row is UNVERIFIED and is NOT counted as PASS anywhere: 06-03-SUMMARY:21 and STATE.md:22 and :111 all say UNVERIFIED |

**Score:** 19/19 truths verified (0 present-but-behavior-unverified). Each behavior-dependent truth is exercised by a
named passing gate: sha integrity, the identity-checked kill, class-aware timeout and link loss, the stale fence, the
hard timeout and the cert verdict. The integrity, identity and hard-timeout checks each also have a drill that goes
red under its mutant.

### Honesty of the live record (06-03)

- The canonical row is the latest run (run 4): UNVERIFIED, written by `certify()`. Its fields match the code path
  for a probe failure (`_finish` at cert:251): empty job blocks, `cleanup.confirmed false`, `count_pass 0`.
- 06-03-SUMMARY lists all four runs, each with its exit code and the change made before the next run, as the plan
  requires. Run 4 came after a code change (51abc951f, normcase of the spawned name), so the rule "re-run only after
  a code fix" was kept. Nothing was re-run after the UNVERIFIED result, which is the opposite of re-running until
  the row agrees.
- Run 3 (`06-remote-live-run3-pass.json`) is presented only as supporting evidence: SUMMARY:23-26, STATE.md:118-119
  and the commit message all say so. It would fail the plan's evidence check itself (`spawned: ["ssh.EXE"]` is
  outside `{ssh, ssh.exe}`), so it cannot stand in for the row. Its numbers are internally consistent, and its
  expected sha matches the verifier's recompute.
- One deviation is disclosed. After run 2 scored FAIL, the cert's scoring rule was changed so that link failures read
  as UNVERIFIED (`LINK_MARKERS`, cert:61). This came together with a real adapter fix (`run_bounded`). It is
  defensible:
  - the plan's UNVERIFIED clause covers "an environment cause on GEX44", and a dropped ssh link fits that;
  - gate CERT-LINK-UNVERIFIED pins the new rule;
  - the change can only move a row from FAIL to UNVERIFIED, never to PASS.

  See W3 for a caveat on precedence.
- Runs 1 and 2 left no evidence files, because the cert overwrites `--out`. Their details and the read-only post-run
  `ls ~/uaef-jobs` (reported empty) exist only in the SUMMARY and cannot be re-checked offline. That is acceptable,
  because the plan asks only that the SUMMARY list them.

### Required artifacts

| Artifact | Status | Details |
| --- | --- | --- |
| `modules/durable_job/contract/{__init__,checker}.py`, `job_v1.schema.json` | VERIFIED | stdlib only; imported by name from tools/job.py:38; reachable |
| `modules/durable_job/adapters/remote.py` | VERIFIED | 642 lines; RemoteConfig, RemoteOps, SshOps, RemoteAdapter, run_bounded, 3 drill switches; no placeholder branches left |
| `modules/durable_job/adapters/__init__.py` | VERIFIED | `ADAPTERS = {local, remote}` |
| `modules/durable_job/admission.py` | VERIFIED | RUNNING jobs with a `remote:` worker are excluded from the local busy count (93-95). See W1 |
| `tools/job.py` | VERIFIED | schema_version, JSON errors, `run --adapter {inline,remote}`, the `_remote_ops_factory` seam |
| `tools/test_durable_job_contract.py`, `tools/test_durable_job_remote.py` | VERIFIED | 14 and 28 gates, run by the verifier |
| `tools/durable_job_remote_cert.py` | VERIFIED | certify / write_evidence / main, exit 0/2/1 |
| `06-remote-live.json` | VERIFIED | committed, `uaef.remote-live/1`, row UNVERIFIED with probe evidence |
| `vault/liveness/reachability_registry.json` | VERIFIED | The PLANNED entries for adapters `__init__/base/local` are gone. `carrier`, `messages_async` and `managed_agents` stay PLANNED (lines 386-397). Reachability: 0 offenders |

### Key links

| From | To | Via | Status |
| --- | --- | --- | --- |
| tools/job.py status/list/results/cancel/main | contract `job_view` / `cancel_view` / `error_view` | job.py:74, 84, 96, 107, 120, 283 | WIRED (MUT-EMITTER proves the suite sees the real emitter path) |
| test_durable_job_contract.py | job_v1.schema.json | `checker.validate` on every subprocess output | WIRED |
| remote.py | store.py | every mutation fenced: `claim(worker=remote:<host>)`, `record_process`, `progress`, `heartbeat`, `put_result`, `finish`, `timeout` | WIRED |
| tools/job.py `run --adapter remote` | RemoteAdapter.start + wait | job.py:145-150 through `ADAPTERS` | WIRED |
| adapters/__init__.py | remote.py | import + ADAPTERS map | WIRED |
| durable_job_remote_cert.py | RemoteAdapter (capabilities/submit/start/cancel/wait) + SshOps | cert:127-129, 244, 163, 193, 211-212, 297-299 | WIRED |
| 06-remote-live.json | W8 `tools/uaef_donegate.py` | `row` field | NOT YET CONSUMED (W8 is a later phase; the file has the shape the W8 row reads) |

### Stub / anti-pattern scan

No debt markers and no leftover placeholder raises in any phase file. Every broad except is annotated and leads to a
stated outcome:
- In `cancel` and `wait`, a `RemoteLinkError` is either deferred to the waiter or counted toward `link_retries`.
- `_cleanup` writes a note naming the failure.
- In `run_bounded`, the abandoned drain is deliberate and documented.

### Requirements coverage

| Requirement | Plans | Status | Evidence |
| --- | --- | --- | --- |
| UAEF-W5 | 06-01, 06-02, 06-03 | SATISFIED | truths 1-19 above |

## Warnings (non-blocking)

**W1 -- a local job can escape the local cap by naming its worker `remote:...`.** `admission.admit` skips every
RUNNING job whose `worker` starts with `remote:` (admission.py:93-95). On the inline path, `job.py run` takes a free
`--worker` string (job.py:248) and claims with it after admission (job.py:176). So `python tools/job.py run <id>
--worker remote:x` runs locally, stops counting toward `busy` once it is RUNNING, and later admits can push local work
past the cap. It needs a misleading caller-supplied name, so honest callers are unaffected, and MUT-CAP stays red.
Fix:
- In `cmd_run`, refuse a `remote:` worker on the inline path, or mark remote attempts with something the inline path
  cannot set (for example a flag the adapter writes on the attempt row).
- Add a V-DJ-REMOTE-NO-LOCAL-SLOT pole: an inline `run --worker remote:x` is refused, or still counted.

**W2 -- drill V-DJ-REMOTE-MUT-HARD-TIMEOUT only works on Windows.** The mutant is plain `subprocess.run`
(remote.py:59-60). On POSIX, CPython's `subprocess.run` calls `process.wait()` after the kill instead of draining the
pipes, so the mutant returns in about 1 s. The probe then stays green, and the drill fails with "left the probe green",
which turns the suite red on Linux (test_durable_job_remote.py:741-753, 764). On this Windows host it is correct: the
drill went red at 13.0 s. The HARD-TIMEOUT gate itself holds on both platforms. Fix: skip or retarget the drill when
`os.name != "nt"`, for example with a mutant that drains with no bound.

**W3 -- in the cert verdict, a link failure overrides a real failure.** `certify` checks the two job reasons for
`LINK_MARKERS` before it looks at `failures` (durable_job_remote_cert.py:271-277). Suppose one job lands on a link
failure while the other shows a real adapter defect, such as a sha mismatch. The row then reads UNVERIFIED instead of
FAIL, which hides the defect. It can never inflate a row to PASS. Fix:
- Return FAIL when any failure is not explained by a link marker on the same job.
- Add an offline gate that pairs a corrupt fetch with a link failure in the cancel job.

**W4 -- `validate_root` accepts a segment that starts with `-`.** `_SEGMENT_RE` (remote.py:78) allows `-rf`. Then
`mkdir -p "$D"` (remote.py:284) and `stat -c %s "$F"` (remote.py:323) read the path as options. This fails safe:
- the launch errors out;
- `rm -rf --` and `rmdir --` are guarded, so nothing is destroyed.

But a bad `CPP_REMOTE_ROOT` gives a confusing launch failure instead of a ValueError, and
V-DJ-REMOTE-INPUT-VALIDATION does not cover the case. Fix: require each segment to start with an alphanumeric
character, and add `-rf` to the refused roots.

## Info

- `spawned` and `dispatcher_used` in the evidence are tautological. SshOps records only its own `ssh_path`
  (remote.py:212), so the field cannot detect any other spawn. "ssh only" rests on code construction (truth 17), not
  on observation.
- On cancel, `cancel()` calls `_stop`, and the waiter calls `_stop` again on its first poll (remote.py:516-529,
  550-555). With the identity checks on, the second call costs one read_state and is refused (a "kill refused" note),
  so there is still exactly one kill. Under the START-TICKS mutant, two kills are recorded.
- `wait()` polls without end when the job has no `timeout_s` (remote.py:544). So `job.py run --adapter remote` on such
  a job blocks the CLI until the remote process exits or the link is lost.
- `job.py run --json` with an unknown id or an empty argv prints a stderr line, not JSON (job.py:157-164). This is
  outside D4, which covers status/list/cancel/results.
- The committed `stderr_head` contains the GEX44 public IP. The IP already appears in 13+ other tracked files, so this
  is no new exposure.
- `06-remote-live-run3-pass.json` matches a `06-remote-live*.json` glob. W8's donegate must read the exact canonical
  path.
- The ROADMAP still shows 06-01..06-03 unchecked and the phase table at `0/0 Not started`. The orchestrator updates
  these.

## Human verification

None required. The live row is UNVERIFIED, and the campaign done-gate accepts that explicitly ("or an UNVERIFIED
record"), with probe evidence. If the Owner wants a PASS row, re-certify with `python tools/durable_job_remote_cert.py`
once GEX44 accepts ssh, under W7/W8, as 06-03-SUMMARY hands on.

## Gaps summary

No gaps. Both halves of the done-gate hold in code and in fresh runs:
- The `uaef.job.v1` contract is pinned by 14 gates, including four negative controls and an emitter mutant.
- The remote adapter's D2 lifecycle is proven by 28 offline gates. Its 3 drills each go red only under their own
  switch.
- A committed UNVERIFIED live record, computed honestly, carries the probe evidence. The run-3 PASS file is kept as
  supporting evidence only.

The four warnings are hardening items for W7, not goal failures.

---

_Verified: 2026-12-11_
_Verifier: Claude (gsd-verifier)_

## Re-verification, worker epoch 16 (2026-12-11)

GSD reported this verification `stale`: covered files changed after commit 59e3b06c9, all in phase 7 (W6) commits:
`modules/durable_job/admission.py`, `tools/job.py` and `tools/test_durable_job_remote.py` (plus `adapters/local.py`,
which is outside this phase's covered set).

What changed, against the must-haves above:
- **Admission.** Phase 7 adds a learned resource prior: `per_job_mb = max(configured, learned)`. It can only tighten
  admission, never loosen it (phase 7 drill MUT-LOOSEN). The remote adapter's admission path and its refusal rows
  are unchanged.
- **`tools/job.py`.** Adds the `priors build|show|eval|rollback` subcommands. The remote and contract subcommands are
  untouched.
- **`tools/test_durable_job_remote.py`.** Gains the peak-RSS rows from 07-03. The live GEX44 certificate rows were not
  re-run: they need the remote host. This re-verification covers the local gates only, and the recorded live run
  (`06-remote-live.json`, `06-remote-live-run3-pass.json`) is unchanged.

Gates re-run on HEAD 1dca42776, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_remote.py` | 29/29 V-DJ-REMOTE |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT |
| `python tools/test_durable_job_route.py` | 42/42 V-DJ-ROUTE |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |

Verdict: **passed**, still 19/19. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.

## Re-verification addendum (epoch 17, 2026-12-11, after plan 08-01)

Plan 08-01 (commits c968386d9, 04cc62504, 44a83b1c7) changed covered code, which turned this report `stale`:
`modules/durable_job/store.py` (+6), `modules/durable_job/admission.py` (+7), `modules/durable_job/procident.py`,
`modules/durable_job/adapters/remote.py` (alnum-led root segments), `tools/durable_job_remote_cert.py`,
`tools/test_durable_job_remote.py` (+V-DJ-REMOTE-MUT-SEGMENT-HEAD and siblings) and `tools/test_durable_job_route.py`
(+V-DJ-ROUTE global-deferral gates). The changes add a global deferral event, per-job cert-link attribution and a
stricter remote-root grammar; none removes or weakens a gate this phase relies on.

Gates re-run on HEAD 0f0fe7286, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 44/44 V-DJ-ROUTE |
| `python tools/test_durable_job.py` | 23 passed, 0 failed |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |
| `python tools/test_durable_job_remote.py` | 33/33 V-DJ-REMOTE |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 |
| `python tools/test_durable_job_adv.py` | 8/8 V-DJ-ADV |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.

## Re-verification addendum 2 (epoch 17, 2026-12-11, after plans 08-02 and 08-03)

Plans 08-02 (d2fb2bac0..95094fe02) and 08-03 (9ad35d43c..1687639cf) changed covered code again:
`modules/durable_job/store.py` (CORRUPT result status, `verify_result`), `procident.py`, `admission.py`,
`adapters/messages_async.py`, `adapters/remote.py` (validators anchored with `\Z`) and the durable-job suites. These add
refusals and detection; none removes or weakens a gate this phase relies on.

Gates re-run on HEAD 1687639cf, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 44/44 V-DJ-ROUTE |
| `python tools/test_durable_job.py` | 23 passed, 0 failed |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |
| `python tools/test_durable_job_remote.py` | 33/33 V-DJ-REMOTE |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 |
| `python tools/test_durable_job_adv.py` | 43/43 V-DJ-ADV |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.
