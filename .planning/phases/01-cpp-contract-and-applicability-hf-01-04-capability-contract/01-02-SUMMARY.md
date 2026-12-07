---
phase: 01-cpp-contract-and-applicability-hf-01-04-capability-contract
plan: 02
subsystem: cdio design gate / capability_runtime
tags: [hfpe, design-gate, value-contract, value-receipt, report-only-filter]
requires: ["01-01"]
provides:
  - "check_human_first_value report-only hard filter (HFV_UNASSESSED / HFV_DECLARED / HFV_BREACHED) and additive review_gate keyword human_first"
  - "tools/design_gate.py parse_value, value_problems, value_warnings, value_state wiring (isolated, kill-switched)"
  - "modules/capability_runtime/value_receipt.py: SCHEMA hfpe.value_receipt/1, pure verify_receipt, is_activity"
  - "27 new V-HF-VALUE-* and V-HF-RECEIPT-* gates in tools/test_human_first_value.py (47 total)"
affects: [tools/design_gate.py, modules/cdio/scorer.py, modules/capability_runtime]
key-files:
  created:
    - modules/capability_runtime/value_receipt.py
  modified:
    - modules/cdio/scorer.py
    - tools/design_gate.py
    - tools/test_human_first_value.py
key-decisions:
  - "The value filter is report-only (passed False, severity empty): is_done is withheld, score and verdict are identical to the run without the axis (measured: 100/APPROVE both ways)"
  - "Classification reads front-matter description, surface_kind and the project-relative surface path only, never body prose"
  - "An applicable surface with no value: block gets an explicit problem string so value_problems is never empty on a breach"
  - "A misplaced value: is detected only inside the experience: block, so an unrelated nested value: key elsewhere in the front matter cannot breach a document"
  - "verify_receipt judges authority last: a malformed receipt is rejected, an otherwise sound receipt with no authority is unknown"
  - "Receipt text fields are length-bounded (2000 chars); found by the ROBUST gate, which first accepted a 1,000,000-char effect field"
status: complete
commits: 3
plan_head_before: e553499e5961c356cd5ec8a1e662d4ccf9949756
actuals:
  tokens: 14800
  tasks: 3
  commits: 3
duration: ~60 min
completed: 2026-12-04
---

# Phase 1 Plan 02: Value contract and value receipt Summary

An end-user DESIGN.md with no `value:` block can no longer certify (is_done False, value_state breached) while its score and verdict stay untouched, and `verify_receipt` defines what evidence of a real first value looks like as a pure, typed, versioned function.

## What was built

- **Task 1 (tracer, ee2976de2):** `check_human_first_value` in `modules/cdio/scorer.py` plus the additive `human_first=None` keyword on `review_gate`. In `tools/design_gate.py` the value path runs before `review_gate`, is wrapped in try/except, and adds `value_state` and a single rendered line only when the state is not unassessed. Goldens for the kill-switched output were captured at base e553499e5 before any edit.
- **Task 2 (b9622f568):** top-level `value:` parsed independently of `experience:`; required fields, enum checks, live-needs-receipt, sample-no-receipt, activity lexical guard (EN+ES), `time_to_value_minutes` needing a basis, unknown keys as warnings, nested `value:` reported as misplaced.
- **Task 3 (bc15097fd):** `verify_receipt` with the ten named negatives plus unknown-for-no-authority.

## Observed results

| Suite | Result | Baseline |
|---|---|---|
| tools/test_human_first_value.py | 47/47 (19 pre-existing plus new gates; the original 19 gates still print OK) | 24/24 after plan 01-01 |
| tools/test_experience_contract.py | 19/19 | 19/19 |
| tools/test_design_gate.py | 15/15 | 15/15 |
| tools/test_baseline_inheritance.py | 31/31 | 31/31 |
| tools/test_hook_boundary.py | 7/7 | 7/7 |
| node tools/test_design_hook.js | 12/12 | 12/12 |
| tools/test_motion_grammar.py | 45/46, single FAIL V-MGRAM-HOOK-THROTTLE-PER-PROJECT | 45/46, same FAIL |

Note: plan 01-01 left the runner at 24 gates (the plan text said 19; the existing set was 24). No baseline suite was edited.

Failing-first evidence: Task 1 gates were run against the unmodified design_gate and scorer (4 of 5 FAIL; KILLSWITCH-IDENTICAL passes on base by construction because the goldens were captured there, and its sensitivity is shown by a paired control). Task 3 gates failed with `AttributeError: no attribute 'SCHEMA'` before the verifier existed. Task 2 gates were written after the Task 1 implementation already contained parts of `value_problems`, so they passed on first run; a mutation drill (activity guard severed; `value_problems` forced empty) then made 3 of them fail, which is the evidence they can fail.

## Deviations from Plan

**1. [Rule 1 - Bug] Receipt field length unbounded.** The ROBUST gate showed a 1,000,000-character `effect` was accepted. Fixed with a 2000-character cap on receipt text fields (T-02-05). Commit bc15097fd.

**2. [Rule 3 - Blocking] Breach reason empty.** First wiring produced `value_state breached` with an empty `value_problems` list for the no-block case. Added an explicit problem string so the rendered line and JSON name the cause.

**3. Plan/runner count.** Plan referred to 19 existing gates; the runner had 24 after 01-01. Reported as observed.

The examples/motion-grammar/device-demo/DESIGN.md onboarding description did not turn any suite red, so the classifier was not narrowed.

## Known limits (for CDIO-07, plan 01-03)

- `is_activity` is a lexical guard: an activity described in other words passes it.
- The `value:` parser is a tolerant front-matter reader, not YAML: flow-style or multi-line scalars are read line by line.
- A declared value is a declaration only; no effect is observed by design_gate. `verify_receipt` has no caller yet and no store (by plan).

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path, file access or schema change; the receipt module is pure.

## Self-Check: PASSED

- value_receipt.py, scorer.py, design_gate.py, test_human_first_value.py exist and are committed (ee2976de2, b9622f568, bc15097fd found in git log).
- `git rev-list --count e553499e5..HEAD` = 3 before this SUMMARY; no deleted files.
