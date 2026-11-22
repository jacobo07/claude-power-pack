---
phase: 02-three-mode-installer-p1
plan: 05
subsystem: host-interop run-cap guard
tags: [codex, run-cap, ledger, mock-provider, discovery]
requires: [02-01, 02-02, 02-03, 02-04]
provides: [run_cap, codex-run-ledger.jsonl, 02-mock-exec-ledger.jsonl, V-HI-RUNCAP-LEDGER, V-HI-RUNCAP-REFUSE, V-HI-RUNCAP-WRAP, V-HI-RUNCAP-PATH, V-HI-RUNCAP-PROVIDER, V-HI-RUNCAP-MOCKLEDGER, V-HI-MOCK-DISCOVERY]
affects: [02-06]
key-files:
  created: [modules/host_interop/run_cap.py, tools/host_installer_gates_runcap.py, .planning/workstreams/host-interop/codex-run-ledger.jsonl]
  modified: [vault/liveness/reachability_registry.json, tools/test_host_installer.py]
decisions:
  - "Owner D1 Q1 = NO: loopback mock execs are ledgered separately (counts_against_cap false) and never count against the 30 real codex exec cap."
  - "V-HI-MOCK-DISCOVERY fixture copies agents_md.DOCS_REL and CLAUDE.md as well as the kernel; the compiler reads all three, and the missing two made the unmutated installer exit rc=4. The fixture was fixed, not the assertion."
  - "PHASE_BUDGETS covers phase 02 only (2 real runs); later phases must extend it (fail-closed)."
status: complete
actuals:
  real_codex_runs: 0
  mock_ledger_rows: 4
---

# Phase 2 Plan 05: Run-cap guard and loopback discovery Summary

Every real `codex exec` now goes through `modules/host_interop/run_cap.py`: it reserves a ledger row before spawning, refuses the 31st mission-wide run and the 3rd phase-02 run in code, and wraps the existing `CodexProvider` (no second runner). Zero real runs were spent building it.

## Gate results

- `tools/test_host_installer.py` with `HI_MOCK_LEDGER` set to the phase ledger: rc 0, every gate OK, including V-HI-RUNCAP-LEDGER/REFUSE/WRAP/PATH/PROVIDER/MOCKLEDGER and V-HI-MOCK-DISCOVERY. Mock ledger holds 4 rows (under the 20 limit), all `counts_against_cap false`; the real ledger is empty.
- `tools/test_ccr_compat_observe.py`: 5 OK, 0 FAIL, 0 UNMEASURED.
- `tools/test_codex_mock_provider.py` (Phase 1 script): V-MOCK-LOOPBACK, SSE, ROWS, CLASSIFY OK; V-MOCK-TRACER OK on a scratch ledger (`HIP_MOCK_LEDGER`). Against the committed Phase 1 ledger, V-MOCK-TRACER cannot pass: that ledger is at its 20-row hard cap and the gate appends rows by design. V-MOCK-REPORT passes against the real ledger (20 rows) and fails against a scratch one, because the report cites rows 1-20. Pre-existing Phase 1 property, not a regression; the Phase 1 gate should be rerun only with a fresh ledger if ever needed.

## Deviations

- The wip commit e8f2a8ed was left NOT GREEN on V-HI-MOCK-DISCOVERY (rc=4). Root cause was the fixture (see decisions), fixed in this plan's completion commit.
- Note the two env names: `HI_MOCK_LEDGER` (Phase 2 gates) and `HIP_MOCK_LEDGER` (Phase 1 script).

## Next

02-06: real `~/.codex` apply/rollback and the two counted real runs. It is large; split it across workers (apply/rollback proof, then each counted run, then 02-EVIDENCE.md).
