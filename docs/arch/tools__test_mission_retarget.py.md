# Architecture Spec -- `tools/test_mission_retarget.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-RETARGET-* gates for `gsd_mission.py retarget` (spec vault/specs/mission-retarget.md).

**Files:** 1  ·  **LOC:** 157  ·  **Public symbols:** 5

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_retarget.py`)
- `refused(mid, cmd, reason='next generation')` (function, `tools/test_mission_retarget.py`)
- `running(mid, cmd=OLD)` (function, `tools/test_mission_retarget.py`)
- `main()` (function, `tools/test_mission_retarget.py`)
- `drills()` (function, `tools/test_mission_retarget.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `gsd_long_run`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
