---
phase: 02-w1-certified-durable-job-primitive
plan: 01
subsystem: uaef-fixes
tags: [uaef, F1, F2, F3, lease-fence, fsync, async-wrapper]
requires: [01-02]
provides: [StaleLease fence in knowledge_acquisition Store, fsync in continuation_transport.write_job, payload delivery in hooks/async_wrapper.js]
key-files:
  created: [tools/test_uaef_fixes.py]
  modified: [modules/knowledge_acquisition/store.py, tools/continuation_transport.py, hooks/async_wrapper.js, tests/test_knowledge_acquisition_store.py, tools/test_uaef_baseline.py]
metrics:
  commit: 70d5d740c
  completed: 2026-12-10
---

# Phase 2 Plan 01: F1/F2/F3 fixed in place - Summary

The three reality-scan defects are fixed where they live, and the baseline instrument now reads the opposite pole on each.
Committed in `70d5d740c` (worker epoch 5); this summary was written by epoch 6 after re-running the gates.

## Evidence (re-run by epoch 6, 2026-12-10)

- `python tools/test_uaef_fixes.py` -> `8 passed, 0 failed`, exit 0:
  V-UAEF-FIX-F1-FENCED, -F1-HOLDER-OK, -F1-OWNER-OK, -F2-FSYNC, -F2-ROUNDTRIP, -F3-WRITTEN,
  -F3-DELIVERED (a real node run: the wrapped python child reads `PP_HOOK_PAYLOAD_FILE` and echoes it), -BASELINE-UNTOUCHED.
- `python -m pytest -q tests/test_knowledge_acquisition_store.py` -> `21 passed`.
- `python tools/test_uaef_baseline.py` -> `31 passed, 0 failed`.
- `vault/programs/uaef/baseline-X.json` unchanged since 9d4f9a6e8.

## Deviations

- `tests/test_knowledge_acquisition_store.py`: 6 legacy tests transitioned a claimed (RUNNING) job with no actor. They now pass `actor="w1"`, the lease holder, as the fence requires. The commit records KA tests 143/143 and continuation_transport 28/28.
- The launch findings (014283a9e, a68836237, 7d1603178 on feature/knowledge-acquisition) were not re-fixed here, per the Owner directive. They are staged for W2/W7/W8.

## Self-Check: PASSED
