# Architecture Spec -- `tools/test_gsd_mission_baseline.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-BASE-* gates for the launch-time baseline resolver (ce-presence U6a).

**Files:** 1  ·  **LOC:** 173  ·  **Public symbols:** 5

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_gsd_mission_baseline.py`)
- `arg(argv, flag)` (function, `tools/test_gsd_mission_baseline.py`)
- `mission(mid, cmd='/gsd-autonomous --ws wsx', **fields)` (function, `tools/test_gsd_mission_baseline.py`)
- `launch(mid, mode=None)` (function, `tools/test_gsd_mission_baseline.py`)
- `main()` (function, `tools/test_gsd_mission_baseline.py`)

### Dependencies
`__future__`, `os`, `sys`, `tempfile`, `pathlib`, `types`, `gsd_mission`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
