# Architecture Spec -- `tools/test_rollover_obligations.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-OBL-* and V-LATEST-KCLEAR gates (vault/specs/interactive-context-rollover.md; defects found by GPF run K4,

**Files:** 1  ·  **LOC:** 104  ·  **Public symbols:** 3

### Public interface
- `check(gate: str, cond: bool, ev)` (function, `tools/test_rollover_obligations.py`)
- `goal_file(d: Path, with_next: bool=True)` (function, `tools/test_rollover_obligations.py`)
- `main()` (function, `tools/test_rollover_obligations.py`)

### Dependencies
`__future__`, `hashlib`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `rollover`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
