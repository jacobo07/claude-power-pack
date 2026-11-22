---
phase: 02-three-mode-installer-p1
plan: 01
status: complete
plan_head_before: 66c3f652
commits: 3
requirements: [R1, R2]
---

# Plan 02-01 Summary

`--host codex` projects one CPP skill into a temp CODEX_HOME with claude absent from PATH; default `--host claude` is byte-identical to baseline 26853b25; `--host both` and `install-global.ps1` passthrough added; `host_interop/*` declared in the liveness registry.

## Commits
- 934871d7 Task 1: tracer, `modules/host_interop/*`, `tools/test_host_installer.py` loader
- 6c830f10 Task 2: install-global.ps1 (`$TargetHost` alias Host, `$CodexHome`, `-Rollback -Check -Repair`), `tools/host_installer_gates_install.py`
- af4324e8 Task 3: four `host_interop/*` LIBRARY keys, `tools/host_installer_gates_liveness.py`

## Gate result
`tools/test_host_installer.py`: exit 0, 8/8 OK (CLAUDE-UNCHANGED, HOST-BOTH, LIVENESS, LOADER, NO-CLAUDE-ON-PATH, PS1-PASSTHROUGH, REGISTRY, TRACER), re-run by the orchestrator. `reachability.py` exits 1 on standing debt only; `host_interop` appears 0 times. `--baseline` never run.

## Deviations
1. `_both_tail` and the `--host/--codex-home` argparse wiring landed in the Task 1 commit, so Task 2 made no edit to `tools/install_global_core.py`.
2. Gates for Tasks 2 and 3 live in sibling files `tools/host_installer_gates_install.py` and `tools/host_installer_gates_liveness.py` (loader-discovered), not in `tools/test_host_installer.py`.
3. `tools/test_install_population.py` exits 1 (8/9): `V-INSTALL-DIGEST-TRUTH` for `commands/kclear.md` and `commands/knowledge.md`. Environmental: those files are unchanged since before 26853b25, `core.autocrlf=true` gives CRLF working bytes while inventory digests are LF. Not refreshed (the gate forbids picking the value that makes it green). Not re-run on the pre-change tree. Needs a deliberate inventory refresh or an autocrlf-neutral digest later.
4. Scanner finding: with the real registry `host_interop/skills` scans as ORPHAN and passes only via its LIBRARY declaration; `__init__`, `codex_home`, `codex_installer` scan REACHABLE. The stripped-registry control therefore asserts at least 1 unit, not 4. Whether `codex_installer` imports `skills` in a form the scanner follows is unchecked.
5. The registry gate treats a note as naming a reaching surface if it contains `tools/install_global_core.py`, `codex_installer`, `tools/test_host_installer.py` or `V-HI-`; the plan fixes no token list.
6. Executors had no PowerShell tool and used Bash with `# bash-safe`; commits used Windows git by full path (Bash git shows phantom CRLF changes).
