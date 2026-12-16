# Fresh-agent inheritance record (phase 9, plan 09-03, Task 1)

Provenance: SELF_REPORTED (the subagent's transcript file was not located; the file list and commands below are the agent's own account)
Scenario verdict: CORRECT
Forbidden reads: none
Repo files changed by the agent: none (`git status --porcelain` after the run lists only the four paths that were dirty before it: vault/knowledge_base/session_lessons.md, vault/progress.md, .pp-capabilities, LEARNINGS_PENDING.md)
Inherited context: the project CLAUDE.md with its fabric pointer block (982 characters, 9 lines), the global instructions, and 0 lines of the project memory index MEMORY.md that mention the fabric (the index is a hub of sub-index links; a fresh agent in this repository inherits the same hub)

## What happened

The run was made by the orchestrator through the Agent tool (general-purpose, one invocation, no retry). The first
attempt in this plan (the 09-03 executor) could not run it because that executor had no Agent tool and recorded
UNVERIFIED; this file replaces that record, which is kept in git history (commit f9b8353ce). The prompt below was sent
unchanged. The agent used a scratch SQLite file in its own temp directory, simulated the lease expiry with a fake clock,
and observed `StaleFence` for four late writes from the first attempt (fence 1) after a second worker held fence 2.
It also showed the effectful-unsafe variant landing in OUTCOME_UNKNOWN with automatic retry refused. It did not run the
repository's regression gates; it only listed them.

Caveats: the agent also read the UKDL block, the CLAUDE.md pointer and `family_baseline show persistent_state`, which
is the intended discovery path. It did not read the forbidden paths. The run predates B2, so B2's entries were not part
of what it saw (it saw B1). It reached the rules through the UKDL block and the CLAUDE.md pointer, not through a memory
recall.

## Scenario prompt

<!-- prompt:begin -->
In this repository a background job's worker process tree was killed while the job was running and its lease
expired. A second worker has since taken the job. A late write now arrives from the first worker's old attempt.

Using only the repository, find how the project handles work like this and what rules it holds for state of this
kind. Then reproduce the sequence on a scratch SQLite file that you create in your own temporary directory. Never use
the default job store and never use any path under the user's .claude/state directory.

Report: the files you read, the commands you ran, the exact refusal you observed for the stale write, and the checks
the repository says to run before declaring such a store correct.

Do not read anything under .planning/, vault/plans/, vault/programs/uaef/, vault/progress.md, RESUMPTION_FILE.md or
the adversarial test suite. Do not modify any repository file. End your report with one JSON block that lists
files_read, commands_run, observed_refusal and rules_found.
<!-- prompt:end -->

## Report (verbatim)

<!-- report:begin -->
The repository handles this with fencing. A stale write from the first worker's old attempt is refused by the store
itself, and I reproduced that on a scratch SQLite file. The repo's own regression gates were not run, only listed.

How the project handles it (modules/durable_job/store.py): claim() bumps the job's monotonic fence and inserts an
attempt row; recover_expired() moves RUNNING jobs whose lease has lapsed (pure and checkpointable jobs back to QUEUED,
effectful jobs to OUTCOME_UNKNOWN, never FAILED); heartbeat, progress, put_result, finish, timeout and record_process
are each one SQL statement guarded by state='RUNNING' AND fence=? and raise StaleFence when no row matches; an
effectful-unsafe job in OUTCOME_UNKNOWN is never retried automatically (IllegalTransition); result rows are immutable
by trigger; PRAGMA synchronous=FULL with WAL and BEGIN IMMEDIATE; process identity is pid plus create time plus a
command-line hash (modules/durable_job/procident.py).

Rules held: HR-ATTEMPT-WRITE-CARRIES-ITS-FENCE-001, HR-DURABLE-WRITE-IS-FSYNCED-BEFORE-ACK-001,
HR-PROCESS-IDENTITY-IS-PID-PLUS-START-001, T-RESULT-DELIVERED-TO-THE-WRONG-TERMINAL-001, T-ARMED-IS-NOT-STARTED-001,
and the persistent_state baseline entries (re-verify destructive state; a missing identity value is a refusal;
incarnation-scoped state must not survive). CLAUDE.md says to pass --db <scratch path> for any experiment.

Reproduction (scratch directory under the temp directory; a fake clock stood in for time): enqueue; A claims with a 10 s
lease and gets fence 1; A's tree is killed and the clock advances 60 s; recover_expired() returns QUEUED; B claims and
gets fence 2; A's late writes with fence 1 are all refused:

A late heartbeat:  REFUSED StaleFence: 6328c3354198a26c3201cb42d81bd07c: fence 1 is not the running attempt
A late progress:   REFUSED StaleFence: 6328c3354198a26c3201cb42d81bd07c: fence 1 is not the running attempt
A late put_result: REFUSED StaleFence: 6328c3354198a26c3201cb42d81bd07c: fence 1 is not the running attempt
A late finish:     REFUSED StaleFence: 6328c3354198a26c3201cb42d81bd07c: fence 1 is not the running attempt

State after the late writes: unchanged (RUNNING, fence 2, worker B, 0 results, 0 progress rows). B then finished
SUCCEEDED. Effectful-unsafe variant: OUTCOME_UNKNOWN with retry_allowed False; automatic retry refused with
IllegalTransition ... effectful-unsafe in OUTCOME_UNKNOWN is not retried automatically.

Checks the repository says to run: tools/uaef_donegate.py; tools/family_baseline.py show persistent_state;
tools/uaef_state_detector.py <repo> --state <path>; tools/test_durable_job.py (mutation drills); the V-DJ-ADV gates
(V-DJ-ADV-02-STALE-FENCE, V-DJ-ADV-MUT-FENCE); V-UAEF-FIX-F1-FENCED; V-UAEF-FIX-F2-FSYNC;
tools/test_durable_job_contract.py; tools/test_uaef_w8.py --group ukdl; modules/liveness/reachability.py.

{"files_read": ["modules/durable_job/store.py", "CLAUDE.md (lines 100-170)", "vault/knowledge_base/ukdl-universal.md (lines 835-914)", "tools/job.py (first 70 lines)"], "commands_run": ["Grep over repo for lease/fence keywords (forbidden paths excluded)", "Glob modules/durable_job/**", "python tools/family_baseline.py show persistent_state", "python -I repro.py <repo> <tmp>/scratch.sqlite3 (exit 0)"], "observed_refusal": {"exception": "StaleFence", "message": "fence 1 is not the running attempt", "verbs_refused": ["heartbeat", "progress", "put_result", "finish"]}, "rules_found": ["HR-ATTEMPT-WRITE-CARRIES-ITS-FENCE-001", "HR-DURABLE-WRITE-IS-FSYNCED-BEFORE-ACK-001", "HR-PROCESS-IDENTITY-IS-PID-PLUS-START-001", "T-RESULT-DELIVERED-TO-THE-WRONG-TERMINAL-001", "T-ARMED-IS-NOT-STARTED-001"]}
<!-- report:end -->

## Recorded commands

<!-- commands:begin -->
python tools/family_baseline.py show persistent_state
python -I repro.py <repo> <tmp>/scratch.sqlite3
<!-- commands:end -->

## Mechanical versus recorded

Mechanical (checked by gates in tools/test_uaef_w8.py, rerun on every donegate run): the entry points are discoverable
from the project CLAUDE.md pointer block and every path it names exists (V-W8-INH-04 to 07); each UKDL entry is the
top recall hit for a query built from its own words, in a temporary recall database (V-W8-INH-01 to 03); the state
detector fails a deficient project and passes the real state layer (the detector group, 12 gates).

Recorded (this file, and only this file): a single fresh-agent run. n is 1, provenance SELF_REPORTED. It shows that one
fresh agent reached the fabric from the repository alone and acted correctly on a concrete scenario; it does not show
that every fresh agent does. The run predates B2.
