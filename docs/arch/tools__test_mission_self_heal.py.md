# Architecture Spec -- `tools/test_mission_self_heal.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MSH-* gates for spec vault/specs/mission-self-heal.md (tools/mission_remedies.py + its gsd_mission wiring).

**Files:** 1  ·  **LOC:** 192  ·  **Public symbols:** 5

### Public interface
- `check(gate: str, cond: bool, msg: str)` (function, `tools/test_mission_self_heal.py`)
- `git(path, *args)` (function, `tools/test_mission_self_heal.py`)
- `phantom_repo(touch_in_work: bool=False)` (function, `tools/test_mission_self_heal.py`)
- `reset_cfg()` (function, `tools/test_mission_self_heal.py`)
- `proj(cwd_path)` (function, `tools/test_mission_self_heal.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `gsd_long_run`, `mission_remedies`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
