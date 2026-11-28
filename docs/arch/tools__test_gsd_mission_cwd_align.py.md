# Architecture Spec -- `tools/test_gsd_mission_cwd_align.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MCA-* gates for gsd_mission.align_cwd and its call in supervise().

**Files:** 1  ·  **LOC:** 308  ·  **Public symbols:** 6

### Public interface
- `git(path, *args)` (function, `tools/test_gsd_mission_cwd_align.py`)
- `commit(path, name, text)` (function, `tools/test_gsd_mission_cwd_align.py`)
- `repo(root: Path)` (function, `tools/test_gsd_mission_cwd_align.py`)
- `head(path)` (function, `tools/test_gsd_mission_cwd_align.py`)
- `check(gate, cond, msg)` (function, `tools/test_gsd_mission_cwd_align.py`)
- `main()` (function, `tools/test_gsd_mission_cwd_align.py`)

### Dependencies
`__future__`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `gsd_long_run`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
