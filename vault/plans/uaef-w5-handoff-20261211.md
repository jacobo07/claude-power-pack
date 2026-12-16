# UAEF W5 handoff (worker epoch 13, 2026-12-11), stopped by the SESSION BUDGET BREAKER

## State at stop
- GSD: 5/9 complete. Phase 6 (W5) has context (9776b28a1), plans and check (a469a7c25), and 06-01 DONE
  (abf424389, 0c1ae3d87, summary 973a83e6c: V-DJ-CONTRACT 14/14; dj/adapt/int/route green; reachability exit 0).
- 06-02 is IN PROGRESS. Its code is written in the worktree but UNCOMMITTED and UNTESTED:
  - `modules/durable_job/adapters/remote.py` (new): RemoteConfig, SshOps, RemoteAdapter, the drill switches.
  - `modules/durable_job/adapters/__init__.py`: the ADAPTERS map, exporting LocalAdapter and RemoteAdapter.
  - `modules/durable_job/admission.py`: REMOTE_WORKER_PREFIX; the busy count excludes `remote:` RUNNING jobs
    (checker W1).
  - `tools/job.py`: `_remote_ops_factory`, `_run_remote`, and `run --adapter {inline,remote}`.
- `tools/test_durable_job_remote.py` was NOT written: the breaker refused the Write. Its full draft is below.
- GEX44 probe this epoch: ssh exit 0 in 1.5 s, Python 3.12.3, and no `~/uaef-jobs` yet.

## Next exact action
1. Write the draft below to `tools/test_durable_job_remote.py`, then run `python tools/test_durable_job_remote.py`
   and fix it until green. Watch: the circular import in adapters/__init__ (it imports local and remote, both of
   which import adapters.base), `st.transition` being public in the NO-LOCAL-SLOT gate, and the CLI gate (the
   store already open in main while the adapter opens its own connections).
2. Regression: run dj, adapt, int, route, contract, hook_boundary and reachability. Remove the PLANNED registry
   entries for `durable_job/adapters/{__init__,base,remote}` now reached through tools/job.py (plan 06-02 T3).
3. Commit, then write 06-02-SUMMARY. It must record:
   - checker I5: campaign line 102 says "existing runner", but D1 built a new direct-ssh runner;
   - the timeouts: 10/30/60 s, poll 2 s, 3 retries, 16 MiB cap;
   - that `proc_created` holds remote clock ticks.
4. Then do 06-03: the cert script and the live GEX44 run (its authority is already recorded in 06-03 T2 and STATE).
5. Add a STATE.md "epoch 13" line for the 06-01 completion and this stop. STATE was not writable under the breaker.

## Draft: tools/test_durable_job_remote.py

The full content was composed in session 9a7431e2 (epoch 13). This is the gate list to rebuild it from. Each
gate drives an in-file FakeOps (files dict, procs pid->start_ticks, calls log, knobs never_exit / link_down /
corrupt_fetch / unreachable) or a recording `runner` for SshOps.

Gates:
- **Tracer:**
  - TRACER: SUCCEEDED, local sha == remote sha, worker `remote:gex44`, 1 launch, 1 cleanup.
  - CLI-ADAPTER: patch `job_cli._remote_ops_factory`; `main([... run jid --adapter remote --json])` returns
    rc 0, SUCCEEDED, `admission "skipped: remote"`, schema_version.
- **Lifecycle:**
  - SHA-MISMATCH: pure -> FAILED, effectful-idempotent -> OUTCOME_UNKNOWN. Both have reason `integrity:` and
    no result row.
  - CANCEL-MATCH: one kill_group(pid, pid, ticks). pure -> CANCELLED, effectful-unsafe -> OUTCOME_UNKNOWN.
  - CANCEL-PID-REUSE: set `procs[pid]` to other ticks. Expect 0 kills, the progress note "kill refused", and
    never SUCCEEDED.
  - TIMEOUT-EFFECTFUL / TIMEOUT-PURE: fake Clock, timeout_s 10. Expect OUTCOME_UNKNOWN / FAILED, one kill, and
    under 5 s of wall time.
  - LINK-LOST-EFFECTFUL: OUTCOME_UNKNOWN, reason `link lost`.
  - LINK-LOST-PURE-RECLAIM:
    - wait returns RUNNING with link_lost;
    - `DurableJobStore(DB, clock=lambda: time.time()+3600).recover_expired()` returns QUEUED;
    - start claims fence 2;
    - `_land_exit(st, jid, 1, ...)` raises StaleFence, and the rows are unchanged.
  - STALE-FENCE: `_land_exit` after SUCCEEDED raises StaleFence, leaving one result.
  - IDEMPOTENT: the same key gives created False and 1 launch.
  - CLEANUP-SCOPE: the exact jdir is cleaned and the foreign dir survives. `cleanup_script` has no `*` and refuses
    bad paths.
  - NO-LOCAL-SLOT: floor = `tools.resource_admission.floor_mb(None)`, reader -> floor + 100000, cpu_count 2,
    config `{per_job_mb: 1500, admitted_ttl_s: 300}`. A remote RUNNING job leaves the local job admitted; a
    local RUNNING job defers it.
- **Transport:**
  - UNREACHABLE-UNVERIFIED: classes ok / unreachable / auth_refused / no_ssh / no_key / probe_timeout, with
    count_pass == 1.
  - NEVER-BLOCKED.
  - SSH-ARGV: 7 calls; each argv is a list starting with ssh, with BatchMode, ConnectTimeout=10, `-i` key, the
    host, no `-t`, a timeout kw and no shell. The probe's stdin is DEVNULL; scripts get stdin mode "rb" and
    `bash -s`.
  - SCRIPT-HYGIENE: no CR, no BOM, a trailing LF. The quoted argv round-trips `$(id)`, quotes, `;` and spaces,
    and a newline argv element is refused.
  - INPUT-VALIDATION: refuses the host `-oProxyCommand=x`, the roots `../etc`, `/tmp/x` and `a/../b`, the
    job_id `../../x`, fence 0, a fetch name outside stdout/stderr, and the env host. No runner call happens.
  - REACH: the reachability subprocess exits 0.
- **Drills:**
  - MUT-SHA: `_CHECK_SHA=False` runs the SHA-MISMATCH probe.
  - MUT-START-TICKS: `_CHECK_START_TICKS=False` runs the PID-REUSE probe.
  - Each passes only on AssertionError.
