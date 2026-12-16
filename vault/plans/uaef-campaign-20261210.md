## PHASES (GSD milestone source, one per wave)

W0: Reality scan persisted, baseline benchmark X recorded, mission launched and acknowledged
W1: Certified Durable Job Primitive store with fencing, lifecycle, job classes, results and acks, process identity, job CLI; fix F1 F2 F3
W2: CPP integration of durable jobs into obligations, gsd_epoch child hold, rehydration card, carriers; fresh-agent resume proven
W3: Execution adapters local, claude carrier, Messages API async tools loop, Managed Agents detection
W4: Async router, dependency DAG, invalidation, backpressure, PreToolUse advisory hook reached in ordinary work
W5: Remote GEX44 adapter and Orca X JSON contract
W6: Compounding execution intelligence priors feeding the router with provenance and rollback
W7: Adversarial certification, historical incident replay, benchmark X-prime versus X
W8: Institutional promotion UKDL, tower constitutive baseline with detector, inheritance test, uaef_donegate, handoff

# UAEF campaign: Universal Async Execution Fabric and the Certified Durable Job Primitive

## Context

Anthropic shipped **async tools** on 2026-12-09. They are GA on the Messages API for Opus 4.8 and later models, and in beta on Managed Agents. Sources: [Async tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools), [Make tool calls async](https://platform.claude.com/docs/en/agents-and-tools/tool-use/make-tool-calls-async), [Manage async tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-async-tool-calls), [Async tools with other features](https://platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools-with-other-features).

The protocol has four parts:
- **Running result.** The first `tool_result` can carry `status:"running"`, which keeps the call open.
- **Late results.** More results for the same `tool_use_id` can follow, with status `running`, `completed` or `failed`. Each one must come after a response from Claude.
- **Wait tool.** The `wait_20261101` tool must be declared from the first request onward. The client answers its calls with "A result arrived." / "No news…" / "No call is running."
- **Ending early.** A call is ended with a `failed` result: "…stopped before it finished. Its outcome is unknown."

The docs also say: "**The API keeps no connection open, measures no timeout, and doesn't report which calls are running. Your application runs the work, keeps track of the running calls, does the waiting, and sends each result.**" They also ask clients to make repeat calls idempotent.

That client-side job registry is exactly what CPP lacks as a reusable primitive. The goal is one certified durable-job capability that every CPP surface uses and every future project inherits.

**Execution boundaries that are not supported (checked):**
- Batches.
- On-demand compaction while an async call is in `messages`.
- The SDK tool runner.
- Message threads can outlive a call and return a 404.

## Reality Scan: findings at HEAD `5b136558b`, branch `feature/knowledge-acquisition`, Claude Code 2.1.341

**Who owns what today.** O means read at the cited line.

| Responsibility | Owner | State |
|---|---|---|
| Mission identity and lifecycle | `tools/gsd_mission.py` (`transition()` CAS on epoch and seq; `_write` fsync + `os.replace` under a lock) | solid (O) |
| Mission ledger | `gsd_long_run.ledger_append`: append with no fsync; seq-gap check runs afterwards | weak durability (O) |
| Worker fencing | mission epoch/seq only. `modules/lease/store.py` `LeaseStore` (fenced, fsynced journal) is **only ever built in its own test** | built, never wired (O) |
| Background children | `gsd_epoch.decide_turn_end` reads pending children **from the worker transcript**, holds them 30 min (`CHILD_WAIT_S`), then marks them **EXPIRED/lost**. Obligations are saved as `state/obligations/<mid>/<tool_use_id>.md` prompts and settled by `.planning` artifacts | not durable past the session (O, gsd_epoch.py:454-462) |
| Job state-machine precedent | `modules/knowledge_acquisition/store.py`: SQLite WAL, `BEGIN IMMEDIATE`, leases, event table, backoff | best precedent, **but** `transition()` (store.py:306-320) does not check `lease_owner`, so an expired worker can complete a job that was re-claimed. No fencing, no heartbeat renew | defect F1 (O) |
| Carriers | `agent_carrier_run` uses `subprocess.run(timeout=)`. Result goes only to a returned dict or `--out`, plus a telemetry signal | prior claim "no timeout" is **retracted**. The real gaps are a hard harness kill and the Windows pipe hang (O) |
| Result delivery | `continuation_transport.py`: exact-session delivery **on Orca only** (every other host gets `EXACT_SESSION_ROUTING_UNSUPPORTED`). `write_job` writes temp + rename with **no fsync** | defect F2 (O) |
| `hooks/async_wrapper.js` | header says it writes the payload; the code discards it. Unregistered, untested | defect F3, dead code (O) |
| Resource admission | `tools/resource_admission.py` (RAM floor, fail-closed), `mission_topup`, three breakers in `gsd_mission` | reuse (O) |
| Evidence and done | `tools/evidence_bundle.py` (sha-bound receipts), `tools/done_gate.py` (`vault/done_gate/receipts.jsonl`) | reuse (O) |
| Constitutive baseline | `modules/tower/{baselines,families,ratchet,select,checks,donegate}.py`: immutable `vault/tower/baselines/<family>/B<n>.json` | promotion target (O) |
| Mission machinery health | sweep task Running, heartbeat live. Census: 681 missions, 438 context rotations, 39 CONTINUATION_FAILED, 40 epochs never acknowledged. **50 non-terminal missions** (PREPARED / ORPHANED / RUNNING-DEAD) | works, with hygiene debt (O) |

**Host capabilities (observed on 2.1.341):**
- `claude --bg`, `--resume <sid>`, `agents`, `attach`, `logs`, `respawn`, `stop`.
- `run_in_background` and Monitor, SendMessage, `<task-notification>`, ScheduleWakeup.
- Hooks: PreToolUse, PostToolUse, Stop, SessionStart.
- CPP **cannot** intercept every tool. It can advise through hooks and route its own CLIs.

**Not available:**
- No Anthropic API credential: `ANTHROPIC_API_KEY` is unset and `ant` is not installed. The `anthropic` SDK 2.10.0 is installed.
- So a **live Messages-API or Managed-Agents certification is BLOCKED** on an Owner credential and spend authorization.

## Architecture decision (resolved once; no Ultra-Plan needed beyond this)

**ADOPT + EXTEND, not a parallel stack.** One new owner is justified because no existing module owns *generic* job identity across sessions. That owner is **`modules/durable_job/`**, the Certified Durable Job Primitive. It is built by generalizing the proven knowledge_acquisition store pattern (SQLite WAL, `BEGIN IMMEDIATE`, event table) and adding what that pattern lacks:

1. **Identity.**
   - `job_id` is derived as a hash of (mission_id, kind, idempotency_key, input_version). Repeat calls therefore return the existing job, as the async-tools docs require.
   - `attempt_id` comes with a **monotonic fence token**. Every mutation (progress, result, terminal, artifact) is a single SQL statement guarded by `WHERE fence = ?`. A stale attempt is rejected at the store, which is the resource boundary.
2. **Lifecycle.**
   - States: QUEUED → ADMITTED → RUNNING → {SUCCEEDED, FAILED, CANCELLED, OUTCOME_UNKNOWN}, plus WAITING_DEP, BLOCKED_AUTH and INVALIDATED.
   - Distinct facts: `cancel_requested` ≠ cancelled; `timeout` → OUTCOME_UNKNOWN, never FAILED, for effectful job classes; a process exiting 0 ≠ objective verified.
3. **Job classes** with declared retry semantics:
   - `pure` (idempotent: safe restart);
   - `checkpointable` (resume from a checkpoint);
   - `effectful-idempotent` (dedupe by effect key);
   - `effectful-unsafe` (UNKNOWN goes to reconciliation or the Owner, never an automatic retry).
4. **Results.**
   - Each result is an immutable row with `result_id`, a content sha256, an artifact manifest and the `input_version` it was computed from.
   - **Delivery** and **consumption** are separate acks by `consumer_id`.
   - A result whose input_version is stale is marked INVALIDATED and never presented as current.
5. **Process identity.** Workers are recorded as (pid, creation time, command-line hash). A recycled pid is never "the same process". Worker trees are killed as a whole on timeout or cancel; on Windows that is a Job Object via `taskkill /T` fallback.
6. **Dependencies.** A DAG lives in the same DB. Cycle detection runs at enqueue. A terminal success unlocks dependents. An input change invalidates only its transitive closure.
7. **Admission.** Admission calls the existing `resource_admission.py` and the mission budget breakers, so there is no second budget authority. Queue time, run time, dependency wait and recovery are recorded separately.

**Convergence edges (CONNECT and MERGE):**
- `gsd_mission._save_child_obligations` / `mission_binding.capture_obligations` also register a durable job.
- `gsd_epoch.child_work` consults the job store: a pending or unconsumed durable result HOLDs, and an EXPIRED child becomes a **recoverable job**, not "lost".
- The successor's rehydration card lists outstanding and unconsumed results, so a fresh agent resumes without the conversation.
- `LeaseStore` is **retired from the ledger of "built" capabilities**, or wired in, whichever the liveness gate shows is cheaper (decided in W1, recorded).
- knowledge_acquisition gets the fencing fix (F1) now. Migrating it onto `durable_job` goes to the backlog unless it costs ≤1 phase.

**Adapters** share one contract with capability detection, and keep their differences rather than flattening them:

| Adapter | What it does | Status |
|---|---|---|
| `local` | deterministic subprocess | certified live |
| `claude_carrier` | wraps `agent_carrier_run` / `claude --bg` | certified live |
| `messages_async` | the full running/late/final/wait/end-early client loop over the job store, using the SDK only | contract-certified against a recorded transport. **Live = BLOCKED (credential)** |
| `managed_agents` | capability detection + contract | live = BLOCKED |
| `remote` (GEX44 over the existing ssh/job-runner) | remote execution | certified live only if the existing gex44 runner is reachable. Otherwise UNVERIFIED |

**Routing (honest scope).** `modules/durable_job/router.py` is a deterministic, explainable modality choice: sync, `run_in_background`, or durable job. Its inputs are the measured duration history per command class, side-effect class, idempotency and dependency criticality. It is reached in ordinary work by two paths:
- (a) a PreToolUse **advisory** on Bash for known-long command classes (test suites, builds, audits). It cannot force anything; it says so and records non-action.
- (b) CPP's own entrypoints call it directly (`/cpp-gsd-long` workers, carriers, `tools/job.py run`).

It has an override through `CPP_DURABLE_JOB=off` and per-class settings. No universal-interception claim is made.

**Orca X.** CPP ships a read-only and control **JSON contract**: `tools/job.py status|list|cancel --json` plus a contract test. Orca-side adoption goes to the canonical backlog. Orca is not mutated and not claimed as certified.

## Execution waves

The GSD milestone has one phase per wave. A wave's commits are its micro-commits.

| Wave | Delivers | Proof (done-gate) |
|---|---|---|
| W0 | This plan persisted to `vault/plans/uaef-campaign-20261210.md`; worktree `.claude/worktrees/uaef` on `uaef/v1`; ROADMAP; `RESUMPTION_FILE.md`; **baseline benchmark X** recorded | plan + baseline JSON exist; mission RUNNING evidenced by the ledger row `worker_acked` |
| W1 | `modules/durable_job/` store, fencing, lifecycle, classes, results/acks, process identity, `tools/job.py` CLI; fixes F1, F2, F3 | `tools/test_durable_job.py` (V-DJ-*), including mutation drills: removing the fence check, the input_version check or the ack separation each turns a test red |
| W2 | CPP integration: obligations → jobs, `gsd_epoch` child HOLD from the store, card section, carrier and background-verifier registration | `test_gsd_epoch.py`, `test_mission_continuity.py`, `test_gsd_mission.py` stay green; new V-DJ-INT-* includes a **fresh-agent resume** test from the store alone |
| W3 | Adapters: local, carrier, messages_async (recorded transport, every rule in the async-tools docs as a test), managed_agents detection | V-DJ-ADAPT-*; live API rows marked BLOCKED, never PASS |
| W4 | Router, DAG, invalidation, backpressure (concurrency cap derived from measured RAM/CPU), PreToolUse advisory hook registered | V-DJ-ROUTE-*; hook-boundary test (node → python) on the real registered hook; reachability shows the router reached from ordinary paths |
| W5 | Remote (GEX44) adapter over the existing runner; Orca JSON contract | live remote run evidence or an UNVERIFIED record; contract test |
| W6 | Compounding: per-job telemetry → duration/resource priors that feed the router, with provenance and rollback. Learned priors never override authority or safety | prior predicts a held-out set better than the static default, or the result is reported as not better |
| W7 | Adversarial certification + historical replay (armed-never-started, lost children at EXPIRED, wrong-terminal delivery, green-but-dead) + **benchmark X′ vs X** | V-DJ-ADV-* covers the fault list in the brief that applies locally; replay report; benchmark report with n≥3 trials per workload, including workloads where async must NOT be chosen |
| W8 | Institutional: UKDL HR/PR/Trap entries for F1–F3 and every new finding; tower baseline B<n+1> for applicable families with a **detector** that fails a deliberately deficient future project; fresh-agent inheritance test; liveness gate; meta-analysis; handoff | `python tools/uaef_donegate.py` exit 0 (below) |

**Final executable done-gate: `tools/uaef_donegate.py`.** It runs every suite above plus:
- `modules/liveness/reachability.py`;
- `tools/prompt_antipattern_lint.py` on new instruction text;
- the tower ratchet negative control;
- a commit/branch reconciliation.

It prints a per-row status: PASS / BLOCKED / UNVERIFIED / FAIL. It exits 0 **only** when every mandatory row is PASS. Live-provider rows are mandatory only if a credential exists, so with none the campaign ends **"COMPLETE EXCEPT BLOCKED: live API certification"** and is never reported as fully proven.

## Budget (processed tokens; the mission's own meter, `mission_spend`)

History:
- A comparable 4-phase CPP mission (m-74f5c958bfc6) processed **39.4M** tokens.
- The repo's own heuristic (`mission_topup suggest`) is 40M per open phase.
- Your proposed **12M ceiling covers roughly W0–W2 only.**

| | Forecast (processed) |
|---|---|
| W0 | 2M |
| W1 | 8M |
| W2 | 7M |
| W3 | 6M |
| W4 | 6M |
| W5 | 4M |
| W6 | 4M |
| W7 (verification) | 8M |
| W8 (institutional + handoff) | 5M |
| **Total** | **50M**, of which **13M (26%) is a verification reserve** in W7–W8 |

**Proposed authority:**
- Start at **12M**, as you proposed, with **3 auto top-ups of 12M each**, for a hard ceiling of **48M**.
- A top-up is granted only when the mission parks on authority AND has committed outside `.planning/` since the last grant (existing `mission_topup` policy).
- If 48M runs out before W8, the mission HALTS with a handoff; it never runs past the ceiling.
- Billable dollars are **unmeasurable** on this plan (subscription), so they are reported as such.
- No paid API spend, no new infrastructure, no production mutation.

Mission limits: `--max-cycles 12 --max-hours 24 --permission-mode auto`. The workers are Ralph-relayed `claude --bg` sessions. Subagents in the worker are capped at 2 in parallel and are accounted for by the mission meter.

## Authorization boundaries

**Authorized when you approve this plan:**
- Commits on `uaef/v1` in the new worktree.
- Registering one PreToolUse advisory hook in `~/.claude/settings.json`. This is an HR-001 class change: it is written through the existing installer path, and the diff is shown in the handoff.
- Local test fault injection, scoped to processes that the tests themselves spawn.

**Not authorized** without asking again:
- Merging or pushing to `main`.
- Any paid API call.
- Touching other panes' dirty files in the main tree.
- Mutating the Orca or other repos.
- Killing any process the campaign did not start.

## Launch steps (after approval)

1. `git worktree add .claude/worktrees/uaef -b uaef/v1 5b136558b`.
2. Write the plan copy, ROADMAP (W0–W8), `RESUMPTION_FILE.md`, and commit.
3. `gsd_mission.py arm --cwd .claude/worktrees/uaef --command "/gsd-autonomous" --max-cycles 12 --max-hours 24`.
4. `mission_topup.py budget --mission <id> --authority 12M --topups 3 --step 12M --reason "Owner approved UAEF plan 2026-12-10"`.
5. Verify **arming ≠ launch ≠ ack** separately:
   - the mission record exists;
   - the host lists the worker id;
   - the ledger has `worker_acked`, through `gsd_mission.py status` and `topology`.

   If any step fails, repairing `/cpp-gsd-long` becomes the task, per your brief.
6. This pane then stops writing to the roadmap; the worker owns it. This pane reports the mission id and live evidence.

## Verification

- Each wave ends with its suite green, output pasted into the phase SUMMARY, and the commit hash checked with `git log -1`.
- Final: `python tools/uaef_donegate.py` (rows above) and `python modules/liveness/reachability.py`.
- The mission's own done-gate set: `test_gsd_mission.py`, `test_mission_continuity.py`, `test_gsd_epoch.py`, `test_cpp_gsd_long_routing.py`.
