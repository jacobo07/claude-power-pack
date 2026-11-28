# Architecture Spec -- `tools/test_hook_registration_integrity.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Hook registration integrity gate (incident 2026-09-16 20:02 -> 2026-09-18 13:55).

**Files:** 1  ·  **LOC:** 272  ·  **Public symbols:** 6

### Public interface
- `argv_of(h: dict)` (function, `tools/test_hook_registration_integrity.py`)
- `dispatcher_meta()` (function, `tools/test_hook_registration_integrity.py`)
- `judge(settings: dict, meta: dict)` (function, `tools/test_hook_registration_integrity.py`)
- `incident_transform(d: dict)` (function, `tools/test_hook_registration_integrity.py`)
- `mutate(d: dict, fn)` (function, `tools/test_hook_registration_integrity.py`)
- `main()` (function, `tools/test_hook_registration_integrity.py`)

### Dependencies
`__future__`, `copy`, `json`, `os`, `re`, `subprocess`, `sys`, `tempfile`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
