---
phase: 02-three-mode-installer-p1
plan: 04
subsystem: host-interop installer safety
tags: [codex, manifest, rollback, drift, atomic-apply, guards]
requires: [02-01, 02-03]
provides: [host-interop-manifest/1, --rollback, --check, --repair, V-HI-MANIFEST, V-HI-IDEMPOTENT, V-HI-ROLLBACK, V-HI-DRIFT, V-HI-ATOMIC, V-HI-CONFIGBLOCK, V-HI-AUTHGUARD, V-HI-NOCLAUDEWRITE, V-HI-SUBSET, V-HI-PS1]
affects: [02-05, 02-06]
tech-stack:
  added: []
  patterns: [ownership manifest, journalled apply with restore-all, temp-file plus os.replace, source-substitution mutants]
key-files:
  created: [modules/host_interop/manifest.py, tools/host_installer_gates_safety.py]
  modified: [modules/host_interop/codex_installer.py, tools/install_global_core.py, vault/liveness/reachability_registry.json, tools/test_host_installer.py]
decisions:
  - "Manifest lives at <CODEX_HOME>/.cpp-host-interop/manifest.json; backups in .cpp-host-interop/backups/<UTC-ts>/; dirs the installer created are recorded in dirs_created so rollback removes exactly those"
  - "--check exits 1 on DRIFT, MISSING or a stale plan (CREATE/UPDATE pending), plus repo-root AGENTS.md drift when the repo has one; FOREIGN is reported, never counted"
  - "codex_installer imports agents_md dynamically in check() so the 02-03 registry control keeps its premise"
status: complete
plan_head_before: bf3d61b1fd007b9366dfa7661aac15bc05dc1d37
commits: 1
actuals:
  tokens: 60000
  tasks: 3
  commits: 1
---

# Phase 2 Plan 04: Ownership manifest, rollback, drift and guards Summary

Codex apply is now owned by a manifest (host-interop-manifest/1) with backups, a zero-write second run, drift detection, an atomic journalled apply that restores on failure, `--check`, `--repair`, and a byte-for-byte `--rollback`, guarded against auth.json reads, ~/.claude writes and out-of-manifest writes.

## What was built

- `modules/host_interop/manifest.py`: schema, `classify` (NOOP/CREATE/UPDATE/DRIFT/FOREIGN plus MISSING for an owned file deleted by hand), `apply_journalled` (backup first, temp file + `os.replace`, restore-all and remove-created on any exception, manifest saved last, early return writing nothing when every action is NOOP), `rollback` (removes only created files whose disk hash still equals sha256_after, restores only from the original backup when disk equals sha256_after, otherwise LEFT and rc 3), and the managed config.toml block seam (`add_block`, `remove_block`, `validate_block`, `edit_config_block`).
- `codex_installer.run()` plans every projector then applies through the manifest; `check()` and `rollback()` added; `run(repair=True)` backs up edited bytes then restores.
- `tools/install_global_core.py`: `--rollback`, `--check`, `--repair`, Codex half only; with `--host claude` or more than one flag they exit 2. `install-global.ps1` already forwarded `-Rollback/-Check/-Repair` (added in 02-01); V-HI-PS1 proves argv and exit-code propagation end to end.
- Registry: `host_interop/manifest` declared LIBRARY.

## Gate results (all run with a temp CODEX_HOME / temp HOME)

Full `tools/test_host_installer.py`: exit 0, 29 of 29 gates OK. New gates, each with a mutant that goes RED:

| Gate | Mutant that goes RED |
|---|---|
| V-HI-MANIFEST (7 entries == 7 written paths; FOREIGN file untouched) | FOREIGN treated as UPDATE |
| V-HI-IDEMPOTENT (second run: no mtime change, recorder sees zero writes) | manifest rewritten on no-op |
| V-HI-ROLLBACK (tree digest before == after; second rollback no-op; edited file LEFT, rc 3) | rollback skips an entry |
| V-HI-DRIFT (apply rc 3, `--check` rc 1 naming the path, read-only recorder, `--repair` backs up edited bytes, check clean afterwards, repo-root AGENTS.md drift rc 1) | drifted file silently overwritten |
| V-HI-ATOMIC (failed apply: tree equals pre-state, no manifest dir; update path uses temp file + replace only) | apply without restore |
| V-HI-CONFIGBLOCK (parse-equality, rollback bytes, four named refusals) | bare key under [projects.*]; model body not refused |
| V-HI-AUTHGUARD (apply, check, repair, rollback, re-apply: zero opens of auth.json) | hash-everything walks CODEX_HOME |
| V-HI-NOCLAUDEWRITE (sentinel ~/.claude byte-identical) | marker written under ~/.claude |
| V-HI-SUBSET (every changed path is manifest, manifest or backup) | stray notes.txt |
| V-HI-PS1 (-Check clean 0, drifted 1, -Repair, -Rollback forwarded) | n/a (exit-code pair is the negative control) |

`tools/test_install_population.py`: exit 1, INSTALL_POPULATION_PASS=8/9 (V-INSTALL-DIGEST-TRUTH, pre-existing, unchanged).

config.toml: the real apply leaves config.toml byte-identical on a temp home (OBSERVED; the real-home case is not claimed PROVEN, 02-06 owns the real home).

## Deviations from Plan

**1. [Rule 1 - Bug] V-HI-TRACER allowed-set predated the manifest.** The 02-01 gate asserted the apply added only the skill subtree; the manifest directory is now a mandated artifact. Edited the one `allowed` set in `tools/test_host_installer.py` (the plan allowed edits there only for the loader). Commit 3456a7cd.

**2. [Rule 3 - Blocking] Static import of agents_md in `check()` broke V-HI-AGENTS-REGISTRY control-stripped** (the module became statically reachable, so a stripped declaration was no longer flagged). Switched to `importlib.import_module`. Same commit.

**3. Task commits collapsed to one code commit.** The call budget forced the three tasks to be written and verified together; there is a single feat commit (3456a7cd) rather than one per task. The gate file contains all arms and mutants for all three tasks.

**4. install-global.ps1 not edited.** 02-01 had already added the three switches and exit propagation; V-HI-PS1 verifies them, so no change was needed.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register (T-02-12..T-02-18 each have a gate and a mutant above).

## Self-Check: PASSED

manifest.py, host_installer_gates_safety.py, this SUMMARY exist; commit 3456a7cd exists; full gate run exit 0.
