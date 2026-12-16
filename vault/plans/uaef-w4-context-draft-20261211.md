# UAEF W4 context draft (worker epoch 11, 2026-12-11): place as phase-5 CONTEXT

Written by epoch 11. The session budget breaker fired before it could write into `.planning/`.

**Next exact actions for the successor:**
1. Copy everything below the `---` rule to
   `.planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-CONTEXT.md`.
2. Mark Phase 4 `[x]` in the root `.planning/ROADMAP.md` (line 12). Set the STATE frontmatter to
   `completed_phases: 4` and `current_phase: 05`. Add an epoch-11 decisions block (see below).
3. Commit. Then `/gsd-plan-phase 5`.

**Epoch-11 decisions** (for STATE):
- 04-REVIEW M1/M2/L3-L5 were verified as real and fixed in 63a984af9.
  - Three new gates were red against 8ecd1a9ca's code and are green on the fix.
  - Results: adapt 30/30, dj 23/23, int 24/24, reachability exit 0.
- Phase 4 is complete (GSD 4/9).
- Phase-5 smart discuss ran unattended, so every recommended answer was taken. It is reversible:
  `/gsd-discuss-phase 5` rewrites it.

---

# Phase 5: W4 Async router, dependency DAG, invalidation, backpressure, PreToolUse advisory - Context

**Gathered:** 2026-12-11 (worker epoch 11, smart discuss; unattended, so every recommended answer was taken)
**Status:** Ready for planning

<domain>
## Phase Boundary

W4 of `vault/plans/uaef-campaign-20261210.md` (lines 104-108, 122). This phase delivers:
- `modules/durable_job/router.py`, a deterministic modality choice (SYNC / BACKGROUND / DURABLE) that explains itself.
- A dependency DAG over the existing `job.depends_on` column: cycle refusal at enqueue, WAITING_DEP, and unlock on
  success.
- Transitive invalidation: a new input_version invalidates its own key and the dependents of that key, nothing else.
- Backpressure: a concurrency cap derived from measured RAM and CPU, admitted through `tools/resource_admission.py`.
- One PreToolUse advisory hook on Bash, registered through `tools/settings_merger.py` and reached in ordinary work.

Done-gate: V-DJ-ROUTE-* green, a hook-boundary test (node -> python) on the real registered hook, and
reachability showing the router reached from ordinary paths.

Out of scope:
- Learned priors (W6). W4 uses static defaults plus the measured median.
- The remote adapter and the Orca contract (W5).
- Any claim to intercept every tool.
</domain>

<decisions>
## Implementation Decisions

### A. Router (modality choice)
- A1 Output: `Route(modality, rule, reasons, inputs)`. `modality` is one of SYNC, BACKGROUND or DURABLE. `rule`
  names the single rule that fired.
- A2 Rules, in this order (the first match wins):
  1. `CPP_DURABLE_JOB=off` gives SYNC, rule `off`.
  2. Effectful work, work with dependents, or work that must outlive the session gives DURABLE.
  3. An expected duration of 600 s or more gives DURABLE.
  4. An expected duration of 30 s or more gives BACKGROUND.
  5. Anything else gives SYNC.
  The thresholds live in `vault/config/durable-job-router.json` (per-class overrides). A broken or missing config
  falls back to the defaults in code and says so in `reasons`.
- A3 Expected duration: the median of the measured attempt durations per command class in the job store, used only
  when n >= 3. Below that, the static class default applies. The source (`measured n=K` or `static`) is always
  reported; an absent history is never read as 0 s.
- A4 Command classes are a regex table in the config: test suites, builds, audits, installs. An unknown command is
  class `unknown` with the SYNC default, and is never guessed long.

### B. Dependency DAG and invalidation
- B1 Ids are deterministic, so `depends_on` may name a job that does not exist yet. A job with any dep not
  SUCCEEDED enters WAITING_DEP. Enqueue refuses a cycle over the stored edges plus the new ones
  (`DurableJobError`, nothing written).
- B2 A dep reaching SUCCEEDED moves every dependent whose deps are now all SUCCEEDED from WAITING_DEP to QUEUED, in
  the same transaction. A dep that ends CANCELLED cascades CANCELLED, with the reason naming the dep. A dep in
  FAILED or OUTCOME_UNKNOWN leaves dependents WAITING_DEP (retryable, or the Owner's call); `job.py status` names
  the blocking dep.
- B3 The per-key supersede at enqueue is extended to the transitive closure of dependents of every invalidated job.
  Jobs outside the closure are untouched, and a sibling negative control pins that.
- B4 A result whose job is INVALIDATED reports status INVALIDATED even when its own key's input is current. This is
  additive to W1's `_result_status`.

### C. Backpressure and admission
- C1 `cap = max(0, min(cpu_count - 1, floor((available_mb - floor_mb) / per_job_mb)))`, with `per_job_mb` from the
  config (default 1500). The reading comes from `resource_admission.read_available_mb()` (there is no second RAM
  reader). An unreadable reading gives cap 0.
- C2 `admit(store)` moves QUEUED to ADMITTED in created order while `RUNNING + ADMITTED < cap`, and calls
  `resource_admission.refusal()` per admission. A refusal leaves the job QUEUED and records an event naming the
  verdict; it is never silent.
- C3 Queue time, dependency wait, run time and recovery are separate measures derived from the event table, and
  appear in `job.py status --json`.
- C4 `CPP_RESOURCE_ADMISSION=off` skips the RAM refusal only; the CPU cap still holds.

### D. PreToolUse advisory hook
- D1 `hooks/durable_job_route_advisory.js` runs on PreToolUse with matcher Bash.
  - Node pre-filters with the class regex and stays silent on no match, so ordinary commands pay no Python spawn.
  - On a match it spawns `python -m modules.durable_job.router --advise --json` and emits `additionalContext`.
  - It never denies or asks. It always exits 0 and fails open silently.
- D2 Non-action is recorded. The tool input carries `run_in_background`, so the hook writes an `advice` row (class,
  cmd sha256, modality, rule, `already_background`) to the durable-job DB. When the advice is BACKGROUND or DURABLE
  and the call is foreground, the text says the hook cannot force it.
- D3 Registration goes through `tools/settings_merger.py`. This is HR-001 class and authorized by the plan (line 169);
  the diff goes in the SUMMARY and the handoff.
  - The hook path points at this worktree: the main tree lacks the module, and a merge is not authorized.
  - Fail-open keeps a deleted worktree harmless.
- D4 Reachability uses two ordinary paths: the hook, and a `tools/job.py route` verb for carriers and
  `/cpp-gsd-long`. The `durable_job` PLANNED registry entry is moved to wired by name.

### Claude's Discretion
- The module split (router.py / dag in store.py / admission.py) and the config schema.
- Mutation drills, at least one per rule family: cycle check off, closure off, cap ignored, off-switch ignored. Each
  must turn a V-DJ-ROUTE gate red.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `store.py`:
  - WAITING_DEP and INVALIDATED states exist;
  - `depends_on` is stored but nothing reads it;
  - the per-key supersede is at lines 270-277;
  - `_result_status` is at line 222;
  - the event table timestamps every transition.
- `tools/resource_admission.py`: `read_available_mb`, `floor_mb`, `refusal` (fail-closed).
- `tools/job.py` (contract `cpp-job-cli/1`); `tools/settings_merger.py`; `tools/test_hook_boundary.py` (V-HOOK
  pattern).

### Established Patterns
- `@gate("V-...")`, a temp DB through `CPP_DURABLE_JOB_DB`, two poles per claim, and D8 module-level mutation
  switches.
- Env kill switches are read at call time.

### Integration Points
- `~/.claude/settings.json` hooks.PreToolUse (Bash).
- `vault/liveness/reachability_registry.json`.
- The local adapter `submit` (it may call `admit` before `claim`).
</code_context>

<specifics>
## Specific Ideas
- The plan says "It cannot force anything; it says so and records non-action". D2 implements both halves.
- W7's X' needs workloads where async must NOT be chosen, so SYNC must be a tested router outcome.
</specifics>

<deferred>
## Deferred Ideas
- Learned priors: W6.
- A PostToolUse duration recorder for Bash (not authorized: one PreToolUse hook only).
- Migrating knowledge_acquisition onto durable_job: the backlog.
</deferred>
