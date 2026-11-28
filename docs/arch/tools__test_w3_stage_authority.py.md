# Architecture Spec -- `tools/test_w3_stage_authority.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-W3B-* gates: stage tag over mission authority (gsd_mission.set_authority).

**Files:** 1  ·  **LOC:** 125  ·  **Public symbols:** 5

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_w3_stage_authority.py`)
- `transcript()` (function, `tools/test_w3_stage_authority.py`)
- `fresh(mid)` (function, `tools/test_w3_stage_authority.py`)
- `raises(fn)` (function, `tools/test_w3_stage_authority.py`)
- `main(set_authority=None)` (function, `tools/test_w3_stage_authority.py`)

### Dependencies
`__future__`, `json`, `os`, `sys`, `tempfile`, `pathlib`, `gsd_mission`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
