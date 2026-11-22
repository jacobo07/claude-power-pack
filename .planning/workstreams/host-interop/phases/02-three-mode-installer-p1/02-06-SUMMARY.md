---
phase: 02-three-mode-installer-p1
plan: 06
subsystem: host-interop live proof
tags: [codex, live-home, run-cap, evidence]
requires: [02-01, 02-02, 02-03, 02-04, 02-05]
provides: [V-HI-LIVE-HOME, V-HI-LIVE-GUARD, V-HI-LIVE-RUNS, 02-EVIDENCE.md]
affects: [03]
key-files:
  created: [tools/host_installer_gates_live.py, tools/host_installer_live_runs.py, .planning/workstreams/host-interop/phases/02-three-mode-installer-p1/02-EVIDENCE.md]
  modified: [tools/host_installer_gates_runcap.py, .planning/workstreams/host-interop/codex-run-ledger.jsonl]
decisions:
  - "Run B used a per-invocation model override (-c model=gpt-6-astra) because config.toml pins gpt-5.5, which the account rejects; config.toml was not edited (R16). Recorded as a deviation."
  - "Run A is BLOCKED, not failed: no model ran, so no skill-use claim is made. The phase budget (2) is spent, so no retry."
  - "The 02-05 gates assumed an empty real ledger; they now assert within-cap and unchanged-size (31973b2b)."
  - "Receipt hash corrected from sha256(whole file) to the installer's body-sha12 token; both kept in the verdict files."
  - "OWNER step for the real --host both Claude-half apply is written in 02-EVIDENCE.md and not performed (HR-001)."
status: complete-with-caveats
actuals:
  real_codex_runs: 2
  mock_ledger_rows: 12
---

# Phase 2 Plan 06: Live proof and phase evidence Summary

The Codex half was applied to the real `~/.codex` with dry-run, check, rollback, re-apply and a no-op third apply (identical tree hash, rollback byte-equal to the pre-snapshot, `config.toml` and `auth.json` untouched). Two counted real runs were spent: Run A (skill use) BLOCKED by the account-rejected `gpt-5.5` model; Run B (AGENTS.md tokens) OBSERVED via context delivery under a model override.

## Gate results

- `python tools/test_host_installer.py` with `HI_MOCK_LEDGER` set: exit 0, every gate OK (after 31973b2b).
- Real run count 2 of 30; phase 02 budget 2 of 2 spent.

## Deviations

- Model override on Run B (not in the plan).
- Two 02-05 assertions changed because the real ledger is legitimately non-empty now.
- V-HI-EVIDENCE (Task 3 gate) not implemented; the evidence was checked by hand against the 01-EVIDENCE.md shape. Carried as debt.

## Open

- Owner question: config.toml model (default pick: keep the file, override per run).
- Owner step: `--host both` Claude-half apply.
- The apply#3 tree remains installed in the real `~/.codex`; undo with `install_global_core.py --host codex --rollback`.
- Phase 1 debt: V-MOCK-TRACER cap, V-INSTALL-DIGEST-TRUTH CRLF drift.
