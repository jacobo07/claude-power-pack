# Architecture Spec -- `tools/test_rollover_custody.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-CUSTODY-* gates: safe-to-forget refuses when the session's OWN written paths are uncommitted in

**Files:** 1  ·  **LOC:** 119  ·  **Public symbols:** 5

### Public interface
- `ok(gate, cond, ev='')` (function, `tools/test_rollover_custody.py`)
- `repo(d: Path)` (function, `tools/test_rollover_custody.py`)
- `custody_missing(fo: dict)` (function, `tools/test_rollover_custody.py`)
- `shell_gates(tmp: Path, home: Path, other: Path)` (function, `tools/test_rollover_custody.py`)
- `main()` (function, `tools/test_rollover_custody.py`)

### Dependencies
`__future__`, `sys`, `tempfile`, `pathlib`, `rollover`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
