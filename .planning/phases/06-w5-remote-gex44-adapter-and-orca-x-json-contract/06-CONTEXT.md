# Phase 6: W5 Remote GEX44 adapter and Orca X JSON contract - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning
**Mode:** Unattended smart discuss (workflow.skip_discuss=true; worker epoch 13). Every answer is the recommended
option, derived from the approved plan `vault/plans/uaef-campaign-20261210.md` (W5 row, line 123; adapter table,
line 102; Orca X, line 110; authorization boundaries, lines 165-177). Reversible: `/gsd-discuss-phase 6` rewrites it.

<domain>
## Phase Boundary

W5 delivers two things and nothing else:
1. `modules/durable_job/adapters/remote.py`: a `remote` adapter on the W3 contract (`adapters/base.py`) that runs a job
   on GEX44 over the existing ssh path and lands every outcome through the fenced durable-job store.
2. A frozen JSON contract for Orca X: `tools/job.py status|list|cancel|results --json` carry a `schema_version`
   and a fixed key set. A contract test pins the shape with negative controls.

Done-gate (plan line 123): either live remote-run evidence, or an UNVERIFIED record that says why, plus a contract
test. Orca itself is not touched (plan line 176) and is not claimed as certified. Adopting the contract on the Orca
side goes to the canonical backlog.
</domain>

<decisions>
## Implementation Decisions

### D1 Transport
- The adapter uses direct `ssh` to the `gex44` host alias with the key `~/.ssh/kobicraft_gex44`. It never uses the
  VPS dispatcher queue, because the dispatcher spends Owner-granted slots and has its own OUT=/verdict.json
  contract. The Owner waived RULE-090 for ssh reads and mission ops (memory
  `feedback-gex44-ssh-rule090-not-a-blocker`). Slots stay the Owner's decision, and W5 spends none.
- ssh is always invoked as an argv list (no shell on the local side): `-o BatchMode=yes -o ConnectTimeout=<n>`,
  stdin from the null device, and a hard local timeout. The remote command is one `bash -s` script fed as a
  no-BOM LF file on stdin (global CLAUDE.md: never pipe a PowerShell here-string).
- The host alias, key path and remote root are configuration, with `CPP_REMOTE_HOST` / `CPP_REMOTE_ROOT`
  overrides. The tests inject a fake transport. No test needs the network.

### D2 Remote job lifecycle
- The job dir is `~/uaef-jobs/<job_id>/<attempt_id>/`. The runner is started with `nohup` + `setsid`, so it survives
  the ssh session, and it writes `pid`, `pgid`, `start_ticks` (from /proc/<pid>/stat), `stdout`, `stderr`,
  `exit_code` and `result.sha256`. These are the procident triple from W1, recorded remotely.
- Submit goes through `store.enqueue` -> `claim` (fenced) -> `mark_running`. Poll reads the remote files and lands
  progress, result and terminal through the fenced verbs. A stale attempt is rejected at the store, as in W1.
- Result bytes are fetched and stored as an immutable result row. The sha256 is computed locally and compared
  with the remote one. A mismatch is never SUCCEEDED; it is recorded as a failed integrity check.
- Cancel calls `request_cancel` in the store, then kills the remote process group, but only when the pid,
  start_ticks pair matches what was recorded. A recycled pid is never killed.
- A timeout or a lost ssh link on an effectful job class goes to OUTCOME_UNKNOWN, never FAILED (plan line 73).
  `pure` jobs may be re-claimed.

### D3 Capability detection and the live row
- `capabilities()` probes `ssh -o BatchMode=yes gex44 true` within a bound. Reachable -> `remote_exec` PASS.
  ssh binary or key missing -> UNVERIFIED. Host unreachable or auth refused -> UNVERIFIED, with the probe's exit
  and the stderr class. This is never BLOCKED: no credential is missing that the Owner has to grant.
- The live certification runs one harmless deterministic job on GEX44, `python3 -c` hashing a fixed string, end to
  end through the store: submit, poll to SUCCEEDED, result sha matches the expected value, ack. A second job checks
  cancel. Evidence goes to `.planning/phases/06-.../06-remote-live.json`, with the host facts and timings.
- If GEX44 is unreachable this epoch, the live row is recorded UNVERIFIED with the probe output. The phase still
  passes its contract test, and the row is never counted as PASS (base.count_pass).
- The live run touches only `~/uaef-jobs/` on GEX44 and cleans its own job dirs. It starts no Dolphin, no mission and
  no GPU job, and kills no process it did not start.

### D4 Orca X JSON contract
- Every `--json` read verb in `tools/job.py` emits a `schema_version` ("uaef.job.v1"). Fixed key sets:
  - `status` and `results`: job_id, mission_id, kind, state, job_class, attempt, fence, timestamps, cancel_requested,
    result summary.
  - `list`: an array of the status shape.
  - `cancel`: job_id, outcome, state.
- The schema is a checked-in JSON file, `modules/durable_job/contract/job_v1.schema.json`, validated by a small
  in-repo checker. There is no new dependency.
- Adding a key is allowed (forward compatible). Removing or renaming a key, or changing a key's type, fails the
  contract test.
- The contract test `tools/test_durable_job_contract.py` (V-DJ-CONTRACT-*) runs each verb as a real subprocess
  against a temp DB and validates the output. It has negative controls: a mutant that drops a key, and one that
  renames `state`, must turn it red. Error paths (an unknown job_id) also emit JSON with an `error` key and a
  nonzero exit.
- Orca adoption becomes one backlog item in the canonical backlog. Orca is not edited.

### D5 Gates and wiring
- New suite `tools/test_durable_job_remote.py` (V-DJ-REMOTE-*), with the fake transport covering: submit, poll
  landing, sha mismatch, cancel with pid-reuse refusal, timeout -> OUTCOME_UNKNOWN for an effectful class, a stale
  fence rejected, and unreachable -> UNVERIFIED. Mutation drills: removing the sha compare or the start_ticks check
  turns the suite red.
- The adapter is registered in `adapters/__init__.py`. `tools/job.py` gains `--adapter remote` on `run` so the
  module is reached from an ordinary path. Reachability must exit 0.
- The adapt/dj/int/route suites stay green.

### Claude's Discretion
- The exact ssh timeouts and poll cadence, the remote script layout, and whether live evidence is captured by a
  `tools/job.py` subcommand or a small certification script.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `modules/durable_job/adapters/base.py`: the Adapter ABC, Capability (PASS/BLOCKED/UNVERIFIED), count_pass and
  Submission.
- `adapters/local.py` and `adapters/carrier.py`: the submit/claim/mark_running/land pattern to mirror.
- `modules/durable_job/procident.py`: the process identity triple.
- `modules/durable_job/store.py`: the fenced verbs, request_cancel and results/result_body.
- `tools/job.py`: the status/list/cancel/results verbs already have `--json` (line 18 says W5 freezes them).
- `tools/gex44_env_preflight.py`: a read-only GEX44 probe style (argv-only, bounded, three-outcome verdict).

### Established Patterns
- A capability is detected, never assumed. A BLOCKED or UNVERIFIED row is never counted as PASS.
- Suites are `tools/test_*.py` with V-* gate ids and mutation drills that must turn them red.
- Plans run in the main thread, not through gsd-executor (the harness worktree branches from origin/main without
  the uaef work; STATE epoch 11/12).

### Integration Points
- `adapters/__init__.py` registry, `tools/job.py run --adapter`, the liveness reachability registry, and the
  W8 `tools/uaef_donegate.py` rows (remote live = PASS or UNVERIFIED; contract = mandatory PASS).
</code_context>

<specifics>
## Specific Ideas

- Carry-in from the phase 5 verification warnings (STATE, epoch 11/12): (1) the router's class-pattern anchoring
  must be fixed before W6. It is not W5 scope, so it stays in the W6 backlog. (2) The hook path points into this
  worktree. (3) A global admit() with a full cap writes no deferral event. Both stay in the W6/W7 backlog.
- The launch-findings directives fold into W2, W7 and W8, not W5.
</specifics>

<deferred>
## Deferred Ideas

- Orca-side adoption of the uaef.job.v1 contract: canonical backlog, needs Orca repo authority.
- A remote adapter through the VPS dispatcher queue (slot-spending): backlog, Owner decision.
</deferred>
