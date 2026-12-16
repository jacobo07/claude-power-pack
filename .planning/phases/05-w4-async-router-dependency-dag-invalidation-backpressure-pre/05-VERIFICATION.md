---
phase: 05-w4-async-router-dependency-dag-invalidation-backpressure-pre
verified: 2026-12-11T00:00:00Z
status: passed
score: 15/15 must-haves verified
covered_files:
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-01-PLAN.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-01-SUMMARY.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-02-PLAN.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-02-SUMMARY.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-03-PLAN.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-03-SUMMARY.md
  - .planning/phases/05-w4-async-router-dependency-dag-invalidation-backpressure-pre/05-CONTEXT.md
  - commands/cpp-gsd-long.md
  - hooks/durable_job_route_advisory.js
  - modules/durable_job/admission.py
  - modules/durable_job/router.py
  - modules/durable_job/store.py
  - tools/job.py
  - tools/test_durable_job_route.py
  - vault/config/durable-job-router.json
  - vault/liveness/reachability_registry.json
covered_digest: "v1:sha256:5639c5ed6cb99631b5855b11e7ad5fd53d3c32da3fa7c186652269fb8d07fb32"
re_verified: 2026-12-11T15:00:00Z
behavior_unverified: 0
overrides_applied: 0
---

# Phase 5: W4 async router, dependency DAG, invalidation, backpressure, PreToolUse advisory -- Verification Report

**Phase goal:** a deterministic, self-explaining router (SYNC / BACKGROUND / DURABLE); a dependency DAG (cycle refusal,
WAITING_DEP, unlock on success, cancel cascade); transitive invalidation that leaves siblings untouched; backpressure
from measured RAM and CPU through `tools/resource_admission.py`; one PreToolUse(Bash) advisory hook registered through
`tools/settings_merger.py`. Done-gate: V-DJ-ROUTE-* green, a node->python boundary test on the REAL registered hook,
reachability showing the router reached from ordinary paths.
**Verified:** 2026-12-11
**Status:** passed (with 3 non-blocking warnings, below)
**Re-verification:** No (initial)

## Commands run and results

All suites were run by the verifier in its own process (PowerShell `Start-Process python <file> -Wait`, from the repo
root, HEAD 2f1f1fd10). No SUMMARY counts were reused.

| Command | Exit | Result |
| --- | --- | --- |
| `python tools/test_durable_job_route.py` | 0 | **40/40 V-DJ-ROUTE gates** (incl. 6 mutation drills, all red under their mutant) |
| `python tools/test_durable_job.py` | 0 | 23 passed, 0 failed (W1 regression) |
| `python tools/test_durable_job_int.py` | 0 | 24 passed, 0 failed (W2 regression) |
| `python tools/test_durable_job_adapt.py` | 0 | 30/30 V-DJ-ADAPT gates (W3 regression) |
| `python tools/test_hook_boundary.py` | 0 | HOOK_PASS=7/7 |
| `python tools/test_reachability.py` | 0 | REACHABILITY_PASS=15/15 |
| `python modules/liveness/reachability.py` | 0 | 567 modules, 405 REACHABLE, 162 ORPHAN, 0 UNKNOWN, **gate offenders: 0**; no `durable_job/*` unit in the ORPHAN list |
| settings.json read-only probe (python json load, temp script) | 0 | 23 PreToolUse groups; **exactly 1** entry names `durable_job_route_advisory.js`, matcher `Bash`, timeout 10; script path exists = True |
| Exact registered command string, run under Git Bash with a temp `CPP_DURABLE_JOB_DB`, payload `python -m pytest -q SECRET_TOKEN_abc123` | 0 | additionalContext: "class test-suite, expected 120 s (static) ... advises BACKGROUND (rule background-duration) ... This hook cannot force it; advice recorded (seq 1)." No command text in the context |
| sqlite read of that temp DB (all tables) | 0 | advice columns = seq, at, cls, cmd_sha256, modality, rule, already_background, expected_s, expected_source; **no table holds `SECRET_TOKEN_abc123`** |
| Live harness probe: Bash call `echo npm audit live-hook-probe` | 0 | The real Claude Code harness injected `[durable-job router] This Bash call is class audit, expected 60 s (static) ... advises BACKGROUND ... advice recorded (seq 1)`: the registered hook fires in ordinary work |
| `gsd-tools query verification.fingerprint` | 0 | covered_digest above |

## Goal Achievement

### Observable truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Router returns `Route(modality, rule, reasons, inputs)`, rules in A2 order, first match wins | VERIFIED | `router.py:200-233` implements off -> durable-required -> durable-duration -> background-duration -> sync-default; gates V-DJ-ROUTE-SYNC/BACKGROUND/DURABLE-REQUIRED/DURABLE-DURATION/EXPLAINS pass |
| 2 | `CPP_DURABLE_JOB=off` gives SYNC rule `off`, read at call time | VERIFIED | `_off(env)` reads `os.environ` per call (router.py:86); V-DJ-ROUTE-OFF passes; drill V-DJ-ROUTE-MUT-OFF-SWITCH goes red (`('DURABLE','durable-required')`) |
| 3 | Expected duration = measured median only when n>=3, else static; source always reported; absent history never 0 s | VERIFIED | router.py:167-197 (`measured n=K` / `static`, unreadable store -> static with reason); V-DJ-ROUTE-MEASURED-VS-STATIC; drill V-DJ-ROUTE-MUT-MIN-SAMPLES red |
| 4 | Unknown command -> class `unknown`, SYNC default, never guessed long; broken/missing config -> in-code defaults and says so | VERIFIED | router.py:115-147, 171-173; V-DJ-ROUTE-UNKNOWN-CLASS, V-DJ-ROUTE-CONFIG-FALLBACK pass. See WARNING W1 on class-regex precision |
| 5 | Enqueue refuses a cycle over stored + new edges, `DurableJobError`, nothing written | VERIFIED | `_refuse_cycle` (store.py:313-327) runs inside the enqueue transaction before INSERT; V-DJ-ROUTE-DAG-CYCLE; drill V-DJ-ROUTE-MUT-CYCLE red ("a refused self-dependency wrote rows") |
| 6 | Any dep not SUCCEEDED (incl. not yet existing) -> WAITING_DEP; last dep SUCCEEDED -> QUEUED in same transaction | VERIFIED | `_initial_state` (store.py:330-346, MISSING named); `finish()` calls `_unlock_dependents` inside the same `_tx` (store.py:581-582); V-DJ-ROUTE-DAG-WAITING, V-DJ-ROUTE-DAG-UNLOCK |
| 7 | CANCELLED dep cascades CANCELLED transitively with reason naming the dep; FAILED/OUTCOME_UNKNOWN holds dependents; `job.py status` names the blocking dep | VERIFIED | `_cascade_cancel` called from `finish`, `transition`, `request_cancel`, `enqueue` (store.py:296, 460, 471, 584); `blocking_deps` (383-391); V-DJ-ROUTE-DAG-CANCEL-CASCADE, V-DJ-ROUTE-DAG-FAILED-HOLDS, V-DJ-ROUTE-CLI-STATUS-BLOCKING |
| 8 | New input_version invalidates its key plus the transitive dependent closure, siblings untouched | VERIFIED | `_invalidate_closure` BFS (store.py:370-381) only follows `_dependents`; V-DJ-ROUTE-INVALIDATE-CLOSURE + V-DJ-ROUTE-INVALIDATE-SIBLING; drill V-DJ-ROUTE-MUT-CLOSURE red with the sibling control staying green |
| 9 | A result whose job is INVALIDATED reads INVALIDATED even when its key's input is current (B4) | VERIFIED | `_result_status` store.py:230-238; V-DJ-ROUTE-RESULT-INVALIDATED |
| 10 | cap = max(0, min(cpu-1, floor((avail-floor)/per_job))) from `resource_admission.read_available_mb`; unreadable -> 0; `CPP_RESOURCE_ADMISSION=off` skips RAM only | VERIFIED | admission.py:38-68 (single RAM reader via `_ra().read_available_mb`, no second reader); V-DJ-ROUTE-CAP-FORMULA, V-DJ-ROUTE-ADMIT-OFF-RAM-ONLY |
| 11 | `admit()` moves QUEUED->ADMITTED in created order while busy < cap, calls `refusal()` per admission, a refusal leaves an event | VERIFIED | admission.py:84-121 (`store.note` names verdict, available_mb, floor_mb); V-DJ-ROUTE-ADMIT-CAP, V-DJ-ROUTE-ADMIT-REFUSAL-RECORDED, V-DJ-ROUTE-ADMIT-STALE-RESERVATION, V-DJ-ROUTE-CLI-RUN-ADMITS; drill V-DJ-ROUTE-MUT-CAP red. See WARNING W3 |
| 12 | Queue / dep-wait / run / recovery times derived from events, in `job.py status --json`; never-entered phase is null | VERIFIED | `phase_timings` store.py:393-423; V-DJ-ROUTE-TIMINGS asserts exact `{dep_wait 10, queue 5, run 23, recovery 7}` and nulls |
| 13 | PreToolUse(Bash) hook: node pre-filter (no Python on no match), router on match, additionalContext, never deny/ask, exit 0, fail-open | VERIFIED | durable_job_route_advisory.js:53-71, 84-99; V-DJ-ROUTE-HOOK-MATCH-ADVISES, -NO-MATCH-NO-SPAWN (sitecustomize marker, both poles), -SYNC-SILENT, -FAIL-OPEN, -REGEX-PARITY (4x16, 11 matches, python==js). See WARNING W2 on the deleted-worktree case |
| 14 | Non-action recorded: advice row (class, sha256, modality, rule, already_background); foreground non-SYNC text says hook cannot force it; raw command never in rows or context | VERIFIED | `record_advice` schema has no command column (store.py:426-434); `advise()` text built only from class/expected/modality/rule; verifier's own probe with a secret-looking token: zero tables contain it, context does not quote it; V-DJ-ROUTE-HOOK-ALREADY-BACKGROUND; drill V-DJ-ROUTE-MUT-ADVICE red |
| 15 | Done-gate: registered exactly once via settings_merger, boundary test on the REAL registered path, router reachable from ordinary paths | VERIFIED | settings.json: 1 entry, matcher Bash, script exists; command form matches `settings_merger.NODE_CMD` (settings_merger.py:42); backup `~/.claude/settings.json.bak-1796984735` exists; V-DJ-ROUTE-HOOK-REGISTERED-REAL parses the path from live settings and drives it; verifier ran the exact registered string and saw the live harness inject router advice; V-DJ-ROUTE-REACH (router via the hook, admission via tools/job.py) and liveness gate 0 offenders; `tools/job.py route` verb (job.py:158-166) and `/cpp-gsd-long` route line (commands/cpp-gsd-long.md:98-105) |

**Score:** 15/15 truths verified (0 present-but-behavior-unverified). Every behavior-dependent truth (DAG transitions,
cascade, closure, admission, fail-open) is exercised by a named passing gate, and 6 mutation drills show the gates can fail.

### Required artifacts

| Artifact | Status | Details |
| --- | --- | --- |
| `modules/durable_job/router.py` | VERIFIED | 299 lines, substantive, imported by admission.py, tools/job.py, spawned by the hook |
| `modules/durable_job/admission.py` | VERIFIED | 122 lines; called from `tools/job.py run` and `admit` |
| `modules/durable_job/store.py` (DAG section) | VERIFIED | cycle, initial state, unlock, cascade, closure, blocking_deps, phase_timings, advice table |
| `hooks/durable_job_route_advisory.js` | VERIFIED | registered and observed firing live |
| `vault/config/durable-job-router.json` | VERIFIED | read by both node and python; parity gate green |
| `tools/job.py route` / `admit` verbs | VERIFIED | job.py:9-15, 153-166, 207-222 |

### Key links

| From | To | Via | Status |
| --- | --- | --- | --- |
| Claude Code PreToolUse(Bash) | hook js | settings.json entry 22 | WIRED (live injection observed) |
| hook js | router.py | `spawnSync(python -m modules.durable_job.router --advise --json)` | WIRED |
| router.advise | store.advice | `record_advice` | WIRED |
| tools/job.py run | admission.admit | job.py:120 | WIRED |
| admission.cap | tools/resource_admission | `read_available_mb`, `floor_mb`, `refusal`, `switch_off` | WIRED |
| store.finish / transition / request_cancel | DAG unlock / cascade | same `_tx` | WIRED |

### Stub / anti-pattern scan

No debt-marker comments and no stand-in text in router.py, admission.py, the hook, or the DAG section of store.py.
Broad excepts present are all annotated and fail toward a stated outcome, not silent success: router.py:184
(unreadable store -> static, with reason), router.py:290 (advice store unavailable -> route still returned, reason
appended), admission.py:56 (raising reader -> cap 0), hook js catch blocks (fail-open by D1 design). No gate found that
cannot fail: each rule family has a drill that turns it red, and the closure drill carries a sibling negative control.

### Requirements coverage

| Requirement | Plans | Status | Evidence |
| --- | --- | --- | --- |
| UAEF-W4 | 05-01, 05-02, 05-03 | SATISFIED | truths 1-15 above |

## Warnings (non-blocking)

**W1 -- class regex matches a tool name anywhere after whitespace (advisory false positives).** The patterns anchor on
`(^|[\s\\/"'])`, so `echo npm audit ...` was classified `audit` and advised BACKGROUND in the live probe; by the same
pattern `grep -r pytest .` or `echo make` would be advised as test-suite/build. Effect: a needless Python spawn and a
wrong advice row, never a block. It does not break A4 (A4 is about unknown commands), but it pollutes the advice data
W6 will learn from. Fix: anchor class patterns to the command head (start of the command or after `&&`, `;`, `|`), add
`echo npm audit`, `grep -r pytest .` and `echo make` as negative cases to V-DJ-ROUTE-REGEX-PARITY and a SYNC/no-match
assertion.

**W2 -- deleted worktree is harmless but not silent.** CONTEXT D3 says "fail-open keeps a deleted worktree harmless";
plan 05-03 accepts (T-05-12) that node cannot load a missing script and exits non-zero, which Claude Code shows as a
non-blocking hook error on every Bash call. Harmless (exit 1, not 2) but noisy once this worktree is removed. Fix:
before the worktree is deleted or merged, re-point the registration at the main tree through `settings_merger`, or
register a small stable shim in `~/.claude/hooks/` that `require`s the worktree script inside try/catch.

**W3 -- a cap-full deferral in a global `admit()` writes no event.** When `busy >= cap` and `refusal()` returns None,
deferred jobs get a `store.note` only when `job_ids` was passed (admission.py:105-109). The deferral is returned in the
`admit` result (printed by `job.py admit`), so it is reported, and C2's "refusal never silent" holds for RAM verdicts.
Fix if wanted: note the first deferred job in the global case too.

## Human verification

None required. The one item normally left to a human (does the registered hook fire in the real harness) was observed
directly by the verifier.

## Gaps summary

No gaps. All roadmap/CONTEXT goals and all plan must-haves hold in code and are proven by gates the verifier ran,
including six drills that turn red under their mutants. Three warnings above are quality items, not goal failures.

---

_Verified: 2026-12-11_
_Verifier: Claude (gsd-verifier)_

## Re-verification (2026-12-11, epoch 14)

Trigger: GSD read this report as `stale`. Its covered digest includes `tools/job.py` and
`modules/durable_job/admission.py`. 06-01 changed `tools/job.py` (commit abf424389: schema_version + JSON errors), and the
06-02 work in the tree changes both files: `run --adapter remote`, plus admission no longer counting `remote:<host>`
RUNNING workers toward the local cap (06-PLAN-CHECK W1).

Re-run on the current tree:
- `python tools/test_durable_job_route.py` -> exit 0, `40/40 V-DJ-ROUTE gates`. All six mutation drills still go red
  (OFF-SWITCH, MIN-SAMPLES, CYCLE, CLOSURE, CAP, ADVICE).
- `python tools/test_hook_boundary.py` -> exit 0, `HOOK_PASS=7/7`. The advisory hook is still registered on 2 surfaces.

Result: phase 5 still passes, with no new gaps. The admission change narrows the busy count to local work only.
V-DJ-ROUTE-MUT-CAP stays red under `_ENFORCE_CAP=False`, so the cap is still enforced for local jobs. The digest was
recomputed (after the 06-02 registry edit, commit b62da3f10) over the same covered_files set with `verification.cjs::computeCoveredDigest`.

## Re-verification, worker epoch 16 (2026-12-11)

GSD reported this verification `stale`: six covered files changed after commit de22fe55b, all in phase 7 (W6)
commits 0d4324cbe, a285b6623 and 5786ce5b2 (`router.py`, `store.py`, `admission.py`, `tools/job.py`,
`tools/test_durable_job_route.py`, `vault/config/durable-job-router.json`).

What changed, against the must-haves above:
- **Must-have 3 (expected duration).** The source order is now measured median (n >= 3), then the active learned
  prior (only when its held-out verdict is BETTER than static; `CPP_DURABLE_JOB_PRIORS=off` ignores it), then static.
  The original contract still holds: measured wins with n >= 3, the source is always reported, an absent or unreadable
  history is never read as 0 s, and with no active prior the behaviour is exactly the one verified above. The prior
  step is phase 7's must-have, verified there.
- **Must-have 4 / warning W1 (class-regex precision).** Class patterns are now anchored to a command segment head
  (`SEGMENT_HEAD`), so `echo npm audit` or a commit message that names a tool is `unknown`. This closes W1. Its
  known limit is documented in the module and in the config `_doc`: a separator inside a quoted string still counts.
  The JS hook compiles the same strings, which V-DJ-ROUTE still checks across the node->python boundary.
- **Admission.** `per_job_mb = max(configured, learned)`: a learned value can only tighten admission, never loosen
  it (phase 7 drill MUT-LOOSEN).
- The off switch, the durable-required rule, the thresholds and cycle refusal are untouched.

Gates re-run on HEAD 1dca42776, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 42/42 V-DJ-ROUTE (40/40 at the original verification; W6 added 2) |
| `python tools/test_durable_job.py` | 23 passed, 0 failed |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |

Verdict: **passed**, still 15/15. `covered_digest` recomputed over the same `covered_files` with GSD's own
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

## Re-verification addendum (2026-12-11, HEAD faa68367f)

GSD reported this verification `stale`: covered files changed after the previous re-verification, namely
`modules/durable_job/store.py` (acks `ORDER BY at, rowid` tie-break fix) and ADV hardening in
`tools/test_durable_job_adv.py`. No must-have changed; the fix removes an ordering ambiguity and adds checks.

Gates re-run on HEAD faa68367f, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/uaef_donegate.py --only dj_core,dj_int,dj_route,dj_adapt,dj_priors,dj_remote,dj_contract,hook_boundary,dj_adv,uaef_baseline,gsd_epoch` | 11/11 PASS (dj_core 23/23, dj_int 24/24, dj_route 44/44, dj_adapt 30/30, dj_priors 35/35, dj_remote 33/33, dj_contract 14/14, dj_adv 45/45, hook_boundary 7/7, uaef_baseline 31/31, gsd_epoch 111/111) |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.
