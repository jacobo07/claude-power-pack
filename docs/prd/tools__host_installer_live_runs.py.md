# PRD (Tier 1 -- Standard Task) -- `tools/host_installer_live_runs.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Plan 02-06 Task 2 driver: the two counted real `codex exec` runs, ONLY through modules/host_interop/run_cap.py.

**Files:** 1  ·  **LOC:** 199  ·  **Public symbols:** 10

### Public interface
- `now()` (function, `tools/host_installer_live_runs.py`)
- `first_projected_skill()` (function, `tools/host_installer_live_runs.py`)
- `body_sha12(path: Path)` (function, `tools/host_installer_live_runs.py`)
- `codex_processes(kind: str='exec')` (function, `tools/host_installer_live_runs.py`)
- `write_receipt(name: str, data: dict)` (function, `tools/host_installer_live_runs.py`)
- `preflight()` (function, `tools/host_installer_live_runs.py`)
- `sessions_snapshot()` (function, `tools/host_installer_live_runs.py`)
- `redact(text: str)` (function, `tools/host_installer_live_runs.py`)
- `run(which: str)` (function, `tools/host_installer_live_runs.py`)
- `main(argv)` (function, `tools/host_installer_live_runs.py`)

### Dependencies
`__future__`, `hashlib`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `time`, `datetime`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
