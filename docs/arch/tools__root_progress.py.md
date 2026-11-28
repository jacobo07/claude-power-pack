# Architecture Spec -- `tools/root_progress.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> root_progress.py -- progress v1 per root (plan s12 commit 7, RCA s17).

**Files:** 1  ·  **LOC:** 280  ·  **Public symbols:** 6

### Public interface
- `test_verdict(text: str, is_error: bool)` (function, `tools/root_progress.py`)
- `repo_top(cwd)` (function, `tools/root_progress.py`)
- `root_files(con, prompt_id: str)` (function, `tools/root_progress.py`)
- `root_progress(con, prompt_id: str)` (function, `tools/root_progress.py`)
- `top(con, start: float, end: float, n: int=20)` (function, `tools/root_progress.py`)
- `main(argv=None)` (function, `tools/root_progress.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `time`, `collections`, `datetime`, `pathlib`, `fanout_ledger`, `usage_index`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
