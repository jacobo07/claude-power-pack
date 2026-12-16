# Phase 8: W7 Adversarial certification, historical incident replay, benchmark X-prime versus X - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning
**Mode:** Unattended smart discuss (workflow.skip_discuss=true; worker epoch 16). Every answer is the recommended
option, derived from the approved plan `vault/plans/uaef-campaign-20261210.md` (W7 row, line 125; architecture,
lines 64-110; authorization, lines 165-177), the launch findings `vault/plans/uaef-launch-findings-20261210.md`
(Owner directive), and the warnings carried by 05/06/07-VERIFICATION. Reversible: `/gsd-discuss-phase 8` rewrites it.

<domain>
## Phase Boundary

W7 attacks what W1-W6 built and compares the fabric to the pre-fabric machinery. Three deliverables:
1. **Adversarial certification:** a V-DJ-ADV-* suite that injects each locally applicable fault into processes the
   tests themselves spawn, and shows the fabric lands in the declared state.
2. **Historical incident replay:** each recorded incident class is replayed against the fabric, and a replay report
   says per case whether the fabric now prevents or detects it.
3. **Benchmark X-prime vs X:** the W0 instrument `tools/uaef_baseline.py`, rerun UNCHANGED with the router as
   chooser, against `vault/programs/uaef/baseline-X.json`. n >= 3 trials per workload, and it includes workloads where
   async must NOT be chosen.

Done-gate (plan line 125): V-DJ-ADV-* covers the locally applicable fault list; a replay report exists; a benchmark
report with n >= 3 per workload, including must-not-async workloads, exists. All three are honest: a fault the fabric
does not survive is reported FAIL and becomes a fix or a named gap, never a softened gate.

Not in W7: UKDL entries, tower baseline, inheritance test, `tools/uaef_donegate.py` (all W8). Live Messages-API and
Managed-Agents rows stay BLOCKED (no credential), never PASS.
</domain>

<decisions>
## Implementation Decisions

### D0 Carry-ins fixed first (wave 1; hardening deferred here by 05/06/07-VERIFICATION)
- **05 W3:** a cap-full deferral in a global `admit()` writes no event. Note the first deferred job in the global
  case too, with a gate.
- **06 W3:** in `tools/durable_job_remote_cert.py`, a link failure on one job overrides a real failure on the other
  (UNVERIFIED hides a FAIL). Fix: FAIL when any failure is not explained by a link marker on the SAME job. Add an
  offline gate pairing a corrupt fetch with a link failure.
- **06 W4:** `validate_root` (remote.py `_SEGMENT_RE`) accepts a `-`-led segment. Reject it with a ValueError and a
  gate.
- **06 W2:** V-DJ-REMOTE-MUT-HARD-TIMEOUT is only correct on Windows (POSIX `subprocess.run` waits after the kill).
  Make the drill platform-honest: on POSIX use a mutant that actually hangs, or report the drill UNVERIFIED there.
  Never let it pass vacuously.
- **Deferred to W8:** 05 W2 (registered hook points at the worktree; re-point or shim before merge or deletion), 07 W1
  (suites need HOME/USERPROFILE; the donegate must pass them through), 07 W4 (read-only `priors eval` recheck on the
  live store, when the Owner allows opening it).

### D1 Fault list for V-DJ-ADV-* (derived, recorded)
The brief's own fault list is not persisted in the repo; only the plan is. So the list is derived from the plan's
architecture items 1-7 and the async-tools rules (plan lines 17-33). Decision recorded in STATE. Each fault is
injected only into test-spawned processes or temp stores (plan line 170), never the live store
`~/.claude/state/durable_jobs.sqlite3`:
1. Worker killed mid-run (whole tree): lease expires, job reclaimable; the stale attempt's late write is rejected by
   the fence.
2. Stale fence: an old attempt writes progress, result or terminal after a reclaim -> rejected at the store.
3. Duplicate enqueue / repeat call: same (mission, kind, idempotency_key, input_version) returns the same job.
4. PID recycling: a recorded (pid, creation time, cmdline hash) never matches a new process with the same pid.
5. Timeout on an effectful class -> OUTCOME_UNKNOWN, never FAILED; `effectful-unsafe` is never auto-retried.
6. Cancel race: `cancel_requested` vs a terminal that lands first; cancel never rewrites a terminal.
7. Torn or corrupt result: content sha mismatch is refused; an artifact manifest mismatch is detected.
8. Input change mid-run: the result is INVALIDATED, never presented as current; siblings untouched.
9. Concurrent writers: N processes hammer the same store (`BEGIN IMMEDIATE`); no lost update, no duplicate claim.
10. Dependency faults: cycle refused at enqueue; a failed dependency cascades; an invalidated dependency re-blocks.
    **Amended 2026-12-11 (08-PLAN-CHECK W1):** "a failed dependency cascades" contradicts the W4 decision
    (05-CONTEXT.md:52): FAILED or OUTCOME_UNKNOWN leaves dependents WAITING_DEP, named by `blocking_deps`; only
    CANCELLED cascades. Fault 10 certifies the W4 behaviour. Carried to W8 as a design note.
11. Admission under pressure: a simulated low-RAM reader refuses admission, and the refusal leaves an event.
12. Delivery vs consumption: delivered-but-unconsumed survives a restart and HOLDs a successor; a consumer ack by the
    wrong `consumer_id` does not consume.
13. Async-tools loop (recorded transport): late results after end-early, `wait` with nothing running, repeat call
    idempotency. Live rows BLOCKED.
Every fault gate is driven from both poles: the fabric survives it, AND a mutation drill that removes the defending
check turns the gate red. A fault the fabric fails is reported, fixed in this phase if small, or written up as a
named gap.

### D2 Historical incident replay (report: `vault/programs/uaef/replay-report.json` plus a short `.md`)
Incident cases, each replayed as data against the current code:
- **Plan classes:** armed-never-started (armed mission, worker never acks), lost children at EXPIRED
  (`gsd_epoch` 30-min expiry -> now a recoverable job), wrong-terminal delivery (a result reaching the wrong
  consumer/session), green-but-dead (host says working, no tool call since launch).
- **Launch findings (Owner directive):**
  - `014283a9e` MCP dialog invisible to liveness (green-but-dead);
  - `a68836237` watchdog `/clear` on an unacknowledged worker (identity gap);
  - `7d1603178` rotation wall below the fresh-session floor;
  - `20ff285e4` scaffolder reading a numbered list in prose as phases.
- **Not re-fixed here.** The first three are fixed on `feature/knowledge-acquisition`. Their replay row verifies the
  fixing commit exists as a git object (`git cat-file -e`, read-only) and records `FIXED_ELSEWHERE <sha>`. It never
  claims the fix is on `uaef/v1`. `20ff285e4` is on this branch and is replayed directly.
- **Wall-below-fresh-floor guard** (findings item 2): a pure check function. It refuses a rotation wall below the
  measured fresh-session footprint x 1.5, with gates at both poles. W7 does not edit the envelope code, to avoid a merge
  conflict with `7d1603178`. Wiring it into `envelope --autocompact` goes to the backlog for after the merge.
- **Liveness distinction** (findings item 3): a check separating "host says working" from "worker made a tool call
  since launch", over recorded fixtures. It is a replay detector, not a rewrite of the mission sweep.
- Per case the verdict is one of PREVENTED, DETECTED, FIXED_ELSEWHERE, NOT_COVERED. NOT_COVERED is allowed and
  honest; it goes to W8 as a finding.

### D3 Benchmark X-prime vs X
- Rerun `tools/uaef_baseline.py` unchanged: same instrument sha check (`--check`), same workloads (short_sync,
  long_sleep, repeat_call) and facts (F1, F2, F3, CHILD_WAIT_EXPIRY). Use `--label X-prime --trials 5`, matching X's
  `trials_requested: 5` (floor 3). Use a chooser script that asks `modules/durable_job/router.py`.
- **Must-not-async workloads:** short_sync must be chosen SYNC. A chooser that picks background or durable there
  scores WRONG_ASYNC. Add at least one more must-not-async case if the instrument supports it without changing its
  sha; otherwise record that the instrument covers one.
- Output `vault/programs/uaef/baseline-X-prime.json` plus a comparison report (`benchmark-X-prime-vs-X.md/.json`).
  Per workload it gives medians, caller-blocked ms, modality verdict and the fact flips (F1 UNFENCED->FENCED,
  F2 NO_FSYNC->FSYNC, F3 DISCARDED->WRITTEN or retired, CHILD_WAIT EXPIRED->recoverable).
- **First run is the record:** never re-run until it agrees (the same rule W0 used). Host noise is reported, not tuned
  away. If the instrument cannot express a fabric fact without a code change, change it in a separate commit, re-pin
  its sha, and say so in the report.

### D4 Plans (3 waves)
- 08-01: D0 carry-ins plus the V-DJ-ADV tracer, with the first faults (1, 2, 3) and their drills (wave 1).
- 08-02: the remaining faults 4-13, plus the replay report, the wall guard and the liveness detector (wave 2).
- 08-03: the X-prime run, the comparison report and full regression across every durable-job suite (wave 3).

### Claude's discretion
Gate names beyond the V-DJ-ADV-* prefix, fixture formats, and how the concurrent-writer fault (9) sizes N to stay
inside the RAM floor.
</decisions>

<code_context>
## Existing code
- `modules/durable_job/{store,router,admission,priors,procident}.py`, `adapters/{local,remote,...}`, `contract/`.
- `tools/job.py`, `tools/durable_job_remote_cert.py`, `tools/uaef_baseline.py` (+ `tools/test_uaef_baseline.py`).
- Suites: test_durable_job{,_int,_adapt,_route,_contract,_remote,_priors}.py; all green on 3c43efbaf.
- `vault/programs/uaef/baseline-X.json` (pre-fabric X, git_head 40af1544f, trials 5).
</code_context>

<deferred>
## Deferred
- To W8: 05 W2 hook shim, 07 W1 HOME passthrough, 07 W4 live priors eval, UKDL entries for the replay findings, and
  the uaef_donegate rows for ADV, replay and benchmark.
- Backlog: wire the wall guard into `envelope --autocompact` after `7d1603178` merges.
</deferred>
