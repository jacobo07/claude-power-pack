---
phase: 06-w5-remote-gex44-adapter-and-orca-x-json-contract
plan: 02
status: complete
requirements: [UAEF-W5]
commits: [b62da3f10]
plan_start_sha: 973a83e6c
---

# 06-02 SUMMARY: remote GEX44 adapter over direct ssh

## What was built
- `modules/durable_job/adapters/remote.py` (new, written in epoch 13, tested and committed in epoch 14):
  - `RemoteConfig`: host `gex44`, key `~/.ssh/kobicraft_gex44`, root `uaef-jobs`. Host and root are validated at
    construction, including from `CPP_REMOTE_HOST` and `CPP_REMOTE_ROOT`.
  - `SshOps`: the argv-only transport, with bash scripts sent on stdin. It runs launch (nohup + setsid, runner
    writes pid/pgid/start_ticks), read_state, fetch, kill_group (re-checks start_ticks on the remote side), exact-dir
    cleanup and facts.
  - `RemoteAdapter`: submit, start, wait and cancel on top of the fenced store.
  - The `_CHECK_SHA` and `_CHECK_START_TICKS` drill switches.
- `modules/durable_job/adapters/__init__.py`: the `ADAPTERS` map (`local`, `remote`). `tools/job.py` resolves the
  remote adapter through it.
- `modules/durable_job/admission.py`: `REMOTE_WORKER_PREFIX`. A RUNNING job whose worker is `remote:<host>` no
  longer counts toward the local cap (checker W1).
- `tools/job.py`: `run --adapter {inline,remote}` (default inline), plus `_remote_ops_factory` (the seam tests
  replace) and `_run_remote`. A remote run skips local admission and says so: `admission: "skipped: remote"`.
- `tools/test_durable_job_remote.py`: 21 V-DJ-REMOTE gates. They run against an in-file FakeOps and a recording ssh
  runner, so no gate touches the network.
- `vault/liveness/reachability_registry.json`: the PLANNED entries for `durable_job/adapters/{__init__,base,local}`
  are removed. All three are now reached by name through `tools/job.py` -> `ADAPTERS` (plan T3; `remote` never had
  an entry).

## Evidence (run 2026-12-11, this host, from the repo root)
```
python tools/test_durable_job_remote.py
PASS  V-DJ-REMOTE-TRACER                  SUCCEEDED sha 1e2a45e23bbe worker remote:gex44 launches 1 cleanups 1
PASS  V-DJ-REMOTE-CLI-ADAPTER             rc 0, SUCCEEDED, admission 'skipped: remote', schema uaef.job.v1
PASS  V-DJ-REMOTE-SHA-MISMATCH            pure -> FAILED, effectful-idempotent -> OUTCOME_UNKNOWN; reason integrity:, no result row
PASS  V-DJ-REMOTE-CANCEL-MATCH            one kill_group(pid, pid, ticks); pure -> CANCELLED, effectful-unsafe -> OUTCOME_UNKNOWN
PASS  V-DJ-REMOTE-CANCEL-PID-REUSE        0 kills, 'kill refused' noted, landed CANCELLED
PASS  V-DJ-REMOTE-TIMEOUT-EFFECTFUL       OUTCOME_UNKNOWN, 1 kill, wall 0.09s (fake clock)
PASS  V-DJ-REMOTE-TIMEOUT-PURE            FAILED, 1 kill, cleanup after a confirmed kill, wall 0.11s
PASS  V-DJ-REMOTE-LINK-LOST-EFFECTFUL     OUTCOME_UNKNOWN after 3 failed polls, reason 'link lost'
PASS  V-DJ-REMOTE-LINK-LOST-PURE-RECLAIM  link lost -> RUNNING; lease lapses -> QUEUED; fence 2 claimed; fence-1 landing -> StaleFence, rows unchanged
PASS  V-DJ-REMOTE-STALE-FENCE             second landing of a SUCCEEDED attempt -> StaleFence; one result
PASS  V-DJ-REMOTE-IDEMPOTENT              same key -> created False, state SUCCEEDED, 1 launch
PASS  V-DJ-REMOTE-CLEANUP-SCOPE           exact dir only, foreign dir kept, no wildcard, 5 bad paths refused
PASS  V-DJ-REMOTE-NO-LOCAL-SLOT           cap 1: remote RUNNING -> local job ADMITTED; local RUNNING -> QUEUED
PASS  V-DJ-REMOTE-UNREACHABLE-UNVERIFIED  6 classes; only ok is PASS; count_pass 1
PASS  V-DJ-REMOTE-NEVER-BLOCKED           no class maps to BLOCKED (no Owner credential is missing, D3)
PASS  V-DJ-REMOTE-SSH-ARGV                7 argv-only calls: BatchMode, ConnectTimeout=10, -i key, host, no -t, timeout, no shell; probe stdin DEVNULL
PASS  V-DJ-REMOTE-SCRIPT-HYGIENE          6 scripts LF, no BOM, trailing LF; hostile argv round-trips; newline/NUL refused
PASS  V-DJ-REMOTE-INPUT-VALIDATION        13 inputs refused before any ssh call
PASS  V-DJ-REMOTE-REACH                   reachability exit 0
PASS  V-DJ-REMOTE-MUT-SHA                 _CHECK_SHA=False -> red: AssertionError: ('pure', 'SUCCEEDED')
PASS  V-DJ-REMOTE-MUT-START-TICKS         _CHECK_START_TICKS=False -> red: AssertionError: kill_group sent to a recycled pid
21/21 V-DJ-REMOTE gates   (exit 0)
```

Regression, all exit 0:
- `test_durable_job.py`: 23 passed.
- `test_durable_job_adapt.py`: 30/30.
- `test_durable_job_int.py`: 24 passed.
- `test_durable_job_contract.py`: 14/14.
- `test_durable_job_route.py`: 40/40.
- `test_hook_boundary.py`: 7/7.
- `modules/liveness/reachability.py`: exit 0 after the registry edit, with no adapter module listed unreachable.
- `python tools/job.py run --help` lists `--adapter {inline,remote}`.

## Design choices and deviations
- **Checker I5:** campaign line 102 says the remote run goes through the "existing runner". D1 instead built a NEW
  direct-ssh runner, `SshOps`. It never uses the VPS dispatcher and never spends a mission or Dolphin slot.
- **Timeouts:**
  - ssh ConnectTimeout is 10 s, the probe timeout is ConnectTimeout + 5 s, each script call has 30 s and fetch has
    60 s;
  - the poll interval is 2 s, and 3 consecutive failed polls count as a lost link;
  - the result cap is 16 MiB.
- **`proc_created` for a remote attempt holds remote clock ticks:** field 22 of `/proc/<pid>/stat`, counted from the
  remote boot, not local epoch seconds. It is compared only for equality with the live remote value.
- **No-local-slot gate:** it uses `st.claim(..., worker)` (public) to make a RUNNING job, not `st.transition`. The
  store refuses `transition` into RUNNING by design.
- **Gate helper fix:** `last_reason` reads the last state-changing event. `_cleanup` adds a same-state note after
  every landing, so the last raw event is the cleanup note. The first run went red on this; it was a test-side fix,
  and the adapter was not changed.
- **Phase 5 report:** the registry is one of phase 5's covered files, so its digest was refreshed again after this
  commit (05-VERIFICATION.md; phase 5 reads `passed`).

## Not done / handed on
- No live GEX44 run yet: that is 06-03 (cert script, live run, `06-remote-live.json` PASS or UNVERIFIED).
