---
phase: 01-cpp-contract-and-applicability-hf-01-04-capability-contract
plan: 01
subsystem: capability_runtime
tags: [hfpe, applicability, surface-classifier, capability-contract]
requires: []
provides:
  - "human_first_value capability contract selected by the real applicability engine (HF-02)"
  - "modules/capability_runtime/human_first.py classify() and enabled() (CPP_HF_VALUE kill switch)"
  - "CapabilityContract.surface_gate, MissionContext.changed_files / declared_kind"
  - "tools/test_human_first_value.py V-HF gate runner (19 gates), extended by plans 01-02 and 01-03"
affects: [modules/capability_runtime, modules/gsd_x]
tech-stack:
  added: []
  patterns: ["contract-owned relevance question via dotted surface_gate path", "three-state classifier (applicable / not_applicable / unknown) mapped onto a two-state verdict with the state kept visible"]
key-files:
  created:
    - modules/capability_runtime/human_first.py
    - vault/capability_runtime/contracts/human_first_value.json
    - tools/test_human_first_value.py
  modified:
    - modules/capability_runtime/applicability.py
    - modules/capability_runtime/contract.py
    - modules/gsd_x/tier.py
key-decisions:
  - "Gated contracts skip gate 1.5 (keyword triggers) and score relevance 1.0; ungated contracts take the original path unchanged"
  - "unknown, absent, unavailable and unrecognised gate states all map to NOT_APPLICABLE with the state in reason and factors; applicable without evidence is refused as unknown"
  - "Any unreadable input (non-text prompt, non-list changed_files, non-path entry) makes the classifier answer unknown; None is absent, not unreadable"
  - "Only modules.* dotted paths are resolved for surface_gate (T-01-01)"
status: complete
commits: 3
plan_head_before: 41f39933f
actuals:
  tokens: 10500
  tasks: 3
  commits: 3
duration: ~50 min
completed: 2026-12-04
---

# Phase 1 Plan 01: Human-first-value capability selection Summary

Ordinary EN/ES prompts and changed files now select the human_first_value capability through the real capability_runtime engine, while headless, library, CLI, migration and cron work abstains and contradictory or unreadable input is reported as unknown (never applicable).

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 (tracer) | 61f884037 | surface_gate on the contract, changed_files on MissionContext, engine step, contract JSON, classifier with a tracer lexicon, 4 gates |
| 2 | 16e5f060c | full EN/ES lexicon, NFKD accent folding, changed-file rules, contradiction / unreadable -> unknown, 11 more gates |
| 3 | b3b03d0d1 | classify_prompt changed_files pass-through, tier / existing-contract / retirement invariance gates |

`commits: 3` is measured with `git rev-list --count 41f39933f..HEAD` (before this SUMMARY commit). The per-plan ledger file under the worktree git dir could not be written from inside the isolated worktree, so the base commit 41f39933f (the hfpe/run tip named in the task) was used directly.

## Observed results

Gate runner: `python3 -B tools/test_human_first_value.py` -> `HF_PASS=19/19  threshold=19/19`, exit 0.

RED was observed before production code for Task 1 (FAIL V-HF-CONTRACT-LOADED plus a `TypeError: MissionContext.__init__() got an unexpected keyword argument 'changed_files'`, exit 1) and for Task 2 (`HF_PASS=8/15`, exit 1, with the tracer-level classifier). Task 3's tier.py edit was written before its gates were first run, so RED was not separately observed for Task 3; its gates include positive controls that fail if the pass-through or the contract were inert (the applicable control moves tier LIGHT -> STANDARD).

Existing engine-consuming suites, run one at a time, none edited (observed):

| Suite | Result | Baseline | Failing set |
|-------|--------|----------|-------------|
| tools/test_gsd_x.py | 13/14, exit 1 | 13/14 | V-GSDX-HOOK only (node path of a Windows host) |
| tools/test_usea_cross_domain_benchmark.py | 27/27, exit 0 | 27/27 | none |
| tools/test_capability_invocation.py | 13/13, exit 0 | 13/13 | none |
| tools/test_capability_runtime.py | 29/29, exit 0 | 29/29 | none |
| tools/test_capability_consumption.py | 11/11, exit 0 | 11/11 | none |
| tools/test_surface_architecture.py | 35/36, exit 1 | 35/36 | V-SA-NO-DERIVATIVE-IN-CONTRACTS only |
| tools/test_uceimr_residues.py | 39/42, exit 1 | 39/42 | V-UCEIMR-G5-FAILOPEN, V-UCEIMR-G2-COVERAGE, V-UCEIMR-G3-SCOPE (same set) |

V-UCEIMR-G2-COVERAGE unaccounted list: `['cdicf-installer', 'reconstruction_parity', 'surface_architecture', 'surface_architecture_design_md']`; human_first_value is not in it (never-retirement accounted), and V-HF-RETIREMENT-COVERED proves a non-never control would be listed. The stray untracked `Z:` directory created by V-UCEIMR-G5-FAILOPEN was removed (contents were only `Z:/nope/nowhere/deep/https_x.txt`); `git status` was then clean of untracked paths.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Code review of the tracer changeset (governance ceiling gate required a quality-skill review before the 4-source-file commit)**
- **Found during:** Task 1 commit
- **Issue:** `_run_surface_gate` joined `surface.evidence` outside its try block, so a gate returning non-string evidence would raise from `evaluate`; an unrecognised state string was labelled "surface not_applicable".
- **Fix:** evidence coerced to `str` inside the try; an unrecognised state is reported as `unknown`.
- **Files modified:** modules/capability_runtime/applicability.py
- **Commit:** 61f884037

**2. [Rule 3 - Blocking] `MissionContext.declared_kind` added**
- **Issue:** the plan gives the engine step "any declared kind" but names only `changed_files` as a new MissionContext field; without a field, `classify`'s declared_kind argument would be unreachable through the engine.
- **Fix:** added `declared_kind: str = ""` (additive, default empty) beside `changed_files`.
- **Commit:** 61f884037

**3. [Rule 3 - Environment] Branch fast-forward**
- The worktree started at 17a761a47, not 41f39933f; it was an ancestor, so `git merge --ff-only 41f39933f` brought it to the required base before any work.

## Deferred Issues

- **Liveness ledger flags `capability_runtime/human_first` as ORPHAN** (`python3 -B modules/liveness/reachability.py`, exit 1, 69 orphan lines total). The module IS reached at runtime (every V-HF engine gate enters it through `surface_gate` and `importlib`), but the static ledger does not follow a dotted path stored in a contract JSON. Per the Liveness Standard the module should be declared in `vault/liveness/reachability_registry.json`; that file is outside this plan's files_modified and shared with parallel plans, so it was not edited. Needs an Owner/orchestrator decision on the class to declare (it is not LIBRARY in the usual sense).
- Pre-existing failures listed above are baseline and untouched.

## Known Stubs

None. No placeholder, mock or empty-return path ships: every applicable result carries evidence tokens, and the kill switch, unavailable-gate and unknown paths are all gated.

## Threat Flags

None beyond the plan's threat model. T-01-01 (only `modules.*` paths resolved; hostile, missing and raising paths give "surface gate unavailable") is asserted by V-HF-GATE-PATH-SAFE; T-01-02 by V-HF-DECLARED-KIND; T-01-03 by V-HF-ROBUST (500000-char prompt, 5000 files); T-01-04 by V-HF-UNKNOWN-NOT-APPLICABLE and V-HF-ABSENCE.

## Self-Check: PASSED

Files present: modules/capability_runtime/human_first.py, vault/capability_runtime/contracts/human_first_value.json, tools/test_human_first_value.py. Commits 61f884037, 16e5f060c, b3b03d0d1 present in `git log`.
