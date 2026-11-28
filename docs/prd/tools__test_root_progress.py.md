# PRD (Tier 1 -- Standard Task) -- `tools/test_root_progress.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-PROG-* gates: progress v1 per root (plan s12 commit 7, RCA s17).

**Files:** 1  ·  **LOC:** 151  ·  **Public symbols:** 10

### Public interface
- `ok(gate, cond, ev)` (function, `tools/test_root_progress.py`)
- `iso(h)` (function, `tools/test_root_progress.py`)
- `git(repo: Path, *args, at_h: float | None=None)` (function, `tools/test_root_progress.py`)
- `line(o: dict)` (function, `tools/test_root_progress.py`)
- `prompt(pid, h, cwd)` (function, `tools/test_root_progress.py`)
- `tool(mid, h, cwd, uses)` (function, `tools/test_root_progress.py`)
- `result(h, pid, tuid, text, err=False)` (function, `tools/test_root_progress.py`)
- `write(tid, path)` (function, `tools/test_root_progress.py`)
- `bash(tid, cmd)` (function, `tools/test_root_progress.py`)
- `main()` (function, `tools/test_root_progress.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `datetime`, `pathlib`, `root_progress`, `usage_index`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
