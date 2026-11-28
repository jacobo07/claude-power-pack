# Architecture Spec -- `tools/test_design_route_origin.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DRO-*: the design route classifies what the Owner wrote, never machine-originated turns.

**Files:** 1  ·  **LOC:** 79  ·  **Public symbols:** 4

### Public interface
- `ok(name: str, cond: bool, detail: str='')` (function, `tools/test_design_route_origin.py`)
- `route(sid: str, prompt: str)` (function, `tools/test_design_route_origin.py`)
- `kinds(sid: str)` (function, `tools/test_design_route_origin.py`)
- `main()` (function, `tools/test_design_route_origin.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
