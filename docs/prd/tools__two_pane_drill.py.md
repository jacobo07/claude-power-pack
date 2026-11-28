# PRD (Tier 1 -- Standard Task) -- `tools/two_pane_drill.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Live two-pane exactness drill (spec exact-target-continuation.md, Phase 1 Task 1).

**Files:** 1  ·  **LOC:** 403  ·  **Public symbols:** 10

### Public interface
- `run_dir(runid: str)` (function, `tools/two_pane_drill.py`)
- `manifest_path(runid: str)` (function, `tools/two_pane_drill.py`)
- `read_manifest(runid: str)` (function, `tools/two_pane_drill.py`)
- `write_manifest(runid: str, data: dict)` (function, `tools/two_pane_drill.py`)
- `drill_env(runid: str)` (function, `tools/two_pane_drill.py`)
- `probe()` (function, `tools/two_pane_drill.py`)
- `arm(runid: str, pane: str, timeout: float)` (function, `tools/two_pane_drill.py`)
- `fire(runid: str, pane: str, timeout: float)` (function, `tools/two_pane_drill.py`)
- `observe(runid: str, pane: str)` (function, `tools/two_pane_drill.py`)
- `main(argv=None)` (function, `tools/two_pane_drill.py`)

### Dependencies
`__future__`, `argparse`, `importlib`, `json`, `os`, `shutil`, `subprocess`, `sys`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
