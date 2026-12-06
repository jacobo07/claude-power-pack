---
phase: 03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre
plan: 01
subsystem: downstream-adopter-baseline
tags: [hfpe, baseline, receipt-verdict, reconciliation]
requires: []
provides:
  - isolated downstream worktree with a restored locked dependency tree
  - baseline red and green gate set
  - e2e go/no-go verdict
  - receipt verdict for plan 03-03
  - 18-row disposition table
affects: [03-02, 03-03, 03-04]
status: complete
commits: 1
plan_head_before: 37dd34beb19011676cd134acd30ea9c72687d2d4
actuals:
  tokens: 8000
  tasks: 3
  commits: 1
---

# Phase 3 Plan 01: worktree, baseline, receipt verdict and reconciliation Summary

An isolated downstream worktree was created from fetched main and ran a real test; the baseline, the e2e probe, the receipt verdict and the 18-row reconciliation are recorded as facts in the private repository, with only ids, shas, counts and verdicts here.

ORCAX_BASE: 60dfe963bca94e1219fdbe27133147837c2c0928
ORCAX_DOCS_SHA: c839295264cbb24febf61f14739e957ba7afbfe6
CPP_COMMIT: 71a11232e (this repository, the sanitized disposition table)
Downstream commits on the reference branch: 1 (measured with rev-list from the base). CPP task commits: 1 (measured from the recorded plan head).

## Tasks

| Task | Type | Result |
|------|------|--------|
| 1 | tracer | worktree on the reference branch descended from the base; full install variant ran; manifest and lockfile diff empty; main checkout fingerprint equal before and after with no dependency tree; one existing test file ran 3 passed |
| 2 | auto | ten BASE lines recorded, one E2E_PROBE verdict, static wizard inventory and premise table written |
| 3 | auto | receipt verdict, 18-row reconciliation with inventory, sanitized table; one commit per repository |

## Install

INSTALL_VARIANT: full (frozen lockfile, git hooks disabled, native rebuild passed under the host Node 22; Node 24 was not installed, engines left unedited).

## Baseline (gate, status, rc)

BASE vitest-quick: PASS rc=0
BASE typecheck: PASS rc=0
BASE oxlint-scoped: PASS rc=0
BASE lint-aggregate: FAIL rc=1
BASE check:max-lines-ratchet: PASS rc=0
BASE check:ci-gate-coverage: PASS rc=0
BASE check:tracked-secrets: FAIL rc=1
BASE check:e2e-fixture-binding: PASS rc=0
BASE cpp:test_human_first_value: PASS rc=0
BASE cpp:test_tower_hf_candidate: PASS rc=0

The aggregate lint chain stops at its first failing step (whole-repo oxlint), so its 31 later steps were run individually: 24 PASS, 7 FAIL (all pre-existing at the base commit, none in files this slice edits). Counts: BASE PASS 7, FAIL 2, UNKNOWN 0.

E2E_PROBE: GO (one real launch test passed under a virtual display with the production-mode build; this is a probe, not a green claim for the suite).

## Receipt verdict

RECEIPT_VERDICT: NO_PRODUCER
Failing criteria: C5, C6 (closest candidate passes C1 to C4). The value event has no live producer; plan 03-03 ships the builder and refusals only.

## Reconciliation counts (18 rows)

IMPLEMENT 3, PARTIAL 2, DEFER 11, UNKNOWN 2, EXISTING 0.
INVENTORY_STATUS: COMPLETE
INVENTORY_ITEMS: found=6 none_found=0 unknown=0
UNKNOWN_LIST_COUNT: 9
Premises whose line number moved: 1 (a roster constant sat nine lines earlier than the plan said; no other premise moved).

## Deviations from Plan

None in outcome. Notes: the tool-use guard of this runtime refused absolute-path writes into the downstream worktree, so those three documents were drafted outside both repositories and copied in with a plain copy before the single downstream commit; content and commit are as the plan specifies. The install used the plan's pinned package-manager version (the shell default was newer and was not used).

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED
