# Architecture Spec -- `tools/session_titles_sweep.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> session_titles_sweep.py -- keep every /resume entry descriptively titled, forever.

**Files:** 1  ·  **LOC:** 211  ·  **Public symbols:** 6

### Public interface
- `temp_dir()` (function, `tools/session_titles_sweep.py`)
- `live_session_ids()` (function, `tools/session_titles_sweep.py`)
- `recently_written_session_ids()` (function, `tools/session_titles_sweep.py`)
- `build_argv(skip: set[str], dry_run: bool)` (function, `tools/session_titles_sweep.py`)
- `log(line: str)` (function, `tools/session_titles_sweep.py`)
- `main()` (function, `tools/session_titles_sweep.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `time`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
