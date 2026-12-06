---
phase: 01-cpp-contract-and-applicability-hf-01-04-capability-contract
plan: 03
subsystem: capability_runtime / cdio / verification
tags: [hfpe, mutation-testing, owner-matrix, cdio-07, liveness]
requires: ["01-01", "01-02"]
provides:
  - "Mutation harness inside tools/test_human_first_value.py: 8 planted mutants, positive control, SHA-256 restore, exactly-once anchors, concurrent-writer refusal"
  - "vault/specs/hfpe-owner-matrix.md: HF-01 owner matrix pinned to 5726eae11, executable premise gate"
  - "CDIO-07 section 6.1 (value: contract) and section 8.4 (lexical activity guard limit)"
  - "DESIGN.md.template commented value: block (inert)"
affects: [tools/test_human_first_value.py]
key-files:
  created:
    - vault/specs/hfpe-owner-matrix.md
  modified:
    - tools/test_human_first_value.py
    - vault/knowledge_base/cdio/CDIO-07-experience-contract.md
    - modules/design-md/DESIGN.md.template
key-decisions:
  - "No edit to vault/liveness/reachability_registry.json: neither new module is flagged at this revision (both REACHABLE via tools/design_gate.py)"
  - "The two Tower stop scripts are UNKNOWN: absent at HEAD; the revisions that hold them (bb4db9f45, a9db1d434, 4597c444c) are NOT ancestors of HEAD"
status: complete
commits: 4
plan_head_before: 5f188f508
actuals:
  tokens: 21000
  tasks: 3
  commits: 4
duration: ~1h
completed: 2026-12-04
---

# Phase 1 Plan 03: Mutation proof, owner matrix, value: documentation Summary

Eight planted defects in five production files each fail the V-HF suite by a named gate (after two survivors on the first run were closed by new gates), the HF-01 owner matrix is pinned and re-checked against the repository on every run, and CDIO-07 plus the template now document the value: contract with a repeatable parse gate.

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 (tracer) | 5726eae11 | harness: run_mutant, positive control, restore hash, anchor-exactly-once, concurrent-writer refusal, crash-is-not-catch; tracer mutant |
| 2 | 4aabbbfb8 | owner matrix, CDIO-07 6.1 and 8.4, template comment block, matrix/doc/template gates |
| 3 | 340302262 | eight mutants, V-HF-MUT-ALL-CAUGHT, plus V-HF-FILTER-DIRECT and V-HF-VALUE-NESTED-NOT-HOISTED |
| 3 | b01dbb0cb | V-HF-LIVENESS-NEW-MODULES |

`commits: 4` is measured with `git rev-list --count 5f188f508..HEAD` (before this SUMMARY commit). The per-plan ledger file could not be written from inside the worktree (same as plan 01-01), so the base 5f188f508 named in the task was used.

## Observed results

Done-gate: `python3 -B tools/test_human_first_value.py` -> `HF_PASS=71/71  threshold=71/71`, rc 0. The unmutated child run (positive control) reports `HF_PASS=49/49`, rc 0.

### Mutants (per-mutant, from the final run)

| Mutant | Target | Anchor | Result | Failing gates |
|---|---|---|---|---|
| engine-surface-gate-short-circuit-removed (tracer) | applicability.py | `if state == "applicable" and evidence:` -> `if True:` | CAUGHT | V-HF-TRACER-CONTROL, V-HF-KILL-SWITCH, V-HF-CHANGED-FILES, V-HF-UNKNOWN-NOT-APPLICABLE, V-HF-TIER-PASSTHROUGH, V-HF-TIER-INVARIANT |
| surface-classifier-calls-headless-applicable | human_first.py | `if head_ev:` arm returns APPLICABLE | CAUGHT | V-HF-VALUE-NON-APPLICABLE-UNASSESSED, V-HF-TRACER-CONTROL, V-HF-NEGATIVES, V-HF-CHANGED-FILES, V-HF-CONTRADICTION-UNKNOWN, V-HF-TIER-INVARIANT |
| scorer-filter-passes-an-undeclared-end-user-surface | scorer.py | `if value is None:` arm `passed=True` | CAUGHT | V-HF-FILTER-DIRECT |
| value-required-field-check-removed | design_gate.py | `if not str(value.get(key, "")).strip():` -> `if False:` | CAUGHT | V-HF-VALUE-REQUIRED-FIELDS |
| engine-maps-unknown-surface-to-applicable | applicability.py | `label = "unknown" if state == "unknown" ...` preceded by a forced `_SurfaceHit` | CAUGHT | V-HF-UNKNOWN-NOT-APPLICABLE |
| receipt-duplicate-key-accepted | value_receipt.py | `seen_ok = receipt["idempotency_key"] not in seen_keys` -> `True` | CAUGHT | V-HF-RECEIPT-DUPLICATE |
| kill-switch-ignores-CPP_HF_VALUE | human_first.py | `enabled()` returns `True` | CAUGHT | V-HF-VALUE-TRACER, V-HF-VALUE-KILLSWITCH-IDENTICAL, V-HF-VALUE-ISOLATION, V-HF-KILL-SWITCH |
| parse-value-hoists-nested-keys | design_gate.py | `continue` -> `pass` on indent mismatch | CAUGHT | V-HF-VALUE-NESTED-NOT-HOISTED |

`V-HF-MUT-ALL-CAUGHT: 8/8 mutants CAUGHT by a named gate across 5 files; every file restored; dirty set unchanged`. `V-HF-MUT-RESTORE-HASH`: 5 files byte-identical (sha256) after the run.

### Not caught on the first run (gap in the gates, mutants not weakened)

- scorer-filter mutant: NOT CAUGHT (child exited 0). The only caller, `_human_first_value` in design_gate.py, appends a problem before the filter's own `value is None` arm is reached, so no gate exercised that arm. Closed by `V-HF-FILTER-DIRECT`, which drives `check_human_first_value` directly in five states.
- parse-value-nesting mutant: NOT CAUGHT. No gate put a deeper key under `value:` and asked whether it leaked. Closed by `V-HF-VALUE-NESTED-NOT-HOISTED`.

After the two gates were added both mutants were CAUGHT by exactly those gates (the expected gate names for those two rows were updated to them; the other six were written before the first run and were not changed).

### Harness self-tests (all OK)

V-HF-MUT-POSITIVE-CONTROL, V-HF-MUT-ANCHOR-EXACTLY-ONCE (x0 and x2 edit nothing and never start the child), V-HF-MUT-CONCURRENT-WRITER (refused to overwrite, other writer's bytes intact), V-HF-MUT-CRASH-IS-NOT-CATCH (rc=3 crash, a timeout and a child exit 0 are each NOT_CAUGHT_BY_A_GATE; a named FAIL is CAUGHT).

### Owner matrix, documentation, template

- Matrix pinned to 5726eae11184a566269672eeb59a43863a6b7801: 15 rows (10 LIVE, 2 PARTIAL, 1 ORPHAN, 2 UNKNOWN). V-HF-MATRIX-PREMISES, -PIN, -TOWER-UNKNOWN OK; V-HF-MATRIX-CONTROL OK (four planted wrong rows each reported).
- Spec disagreements recorded in the matrix: `hooks/hook-dispatcher.js` has no reference to `family_donegate_stop` or `design_donegate_stop` at HEAD (spec F4 says line 304 and 309); the revisions that hold the scripts are on other branches and are not ancestors of HEAD, so Phase 2 cannot "enforce through the existing stop script" without bringing one in. The spec's `design_gate.py:700` is stale (the unassessed assignment is at :856).
- V-HF-DOC-EXAMPLE-PARSES, V-HF-TEMPLATE-INERT (score 100, APPROVE, is_done True, experience declared, value_state None; base 5726eae11), V-HF-TEMPLATE-UNCOMMENT-PARSES OK.

### Regression (one suite at a time, none edited)

| Suite | Result | Baseline | Failing set |
|---|---|---|---|
| test_gsd_x | 13/14 | 13/14 | V-GSDX-HOOK (node path of a Windows host) |
| test_usea_cross_domain_benchmark | 27/27 | 27/27 | none |
| test_capability_invocation | 13/13 | 13/13 | none |
| test_capability_runtime | 29/29 | 29/29 | none |
| test_capability_consumption | 11/11 | 11/11 | none |
| test_surface_architecture | 35/36 | 35/36 | V-SA-NO-DERIVATIVE-IN-CONTRACTS |
| test_uceimr_residues | 39/42 | 39/42 | V-UCEIMR-G5-FAILOPEN, V-UCEIMR-G2-COVERAGE, V-UCEIMR-G3-SCOPE |
| test_experience_contract | 19/19 | 19/19 | none |
| test_design_gate | 15/15 | 15/15 | none |
| test_motion_grammar | 45/46 | 45/46 | V-MGRAM-HOOK-THROTTLE-PER-PROJECT |
| test_baseline_inheritance | 31/31 | 31/31 | none |
| test_hook_boundary | 7/7 | 7/7 | none |
| test_tower_o4 | 7/7 | 7/7 | none |
| node tools/test_design_hook.js | 12/12 | 12/12 | none |

The uceimr run again left the untracked `Z:/nope/nowhere/deep/https_x.txt`; removed, `git status` is clean.

### Liveness

`python3 -B modules/liveness/reachability.py`: 550 modules, REACHABLE 337, ORPHAN 213, gate offenders 59 (baseline 548 / 213 / 59; exit 1 as before). `capability_runtime/human_first` and `capability_runtime/value_receipt` are both REACHABLE via `tools/design_gate.py` and appear nowhere in the unreachable-and-undeclared table. V-HF-LIVENESS-NEW-MODULES repeats this and its control flags a planted undeclared ORPHAN.

## Deviations from Plan

**1. [Orchestrator scope vs measurement] No registry declaration made.**
The orchestrator expected `human_first.py` (and maybe `value_receipt.py`) to be flagged ORPHAN and asked for declarations. At this HEAD the ledger lists neither (REACHABLE via tools/design_gate.py, which plan 01-02 added). The plan says "Do not declare a module that is not flagged"; `vault/liveness/reachability_registry.json` is unchanged. The ledger-before and ledger-after are the same by construction and the gate proves it.

**2. [Rule 2 - Missing critical functionality] Two gates added to the suite.**
`V-HF-FILTER-DIRECT` and `V-HF-VALUE-NESTED-NOT-HOISTED`, because two mutants survived the first run (see above).

**3. Matrix history wording.** The plan says the stop scripts are "present only in history at" the three revisions; measured, those revisions exist as objects (remote branches) but are not ancestors of HEAD. The matrix says so.

## Known limits

- The harness restores in `finally`; a SIGKILL of the parent mid-mutant would leave a mutated file (the restore hash gate would then fail on the next run). Not mitigated.
- `V-HF-MATRIX-*` and `V-HF-DOC/TEMPLATE-*` gates are skipped in child mode by design, so a mutant is judged only by behavioural gates.

## Self-Check: PASSED
