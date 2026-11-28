# Architecture Spec -- `tools/test_family_injection.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-FINJ-* -- family baselines reach the prompt (spec 2026-09-24 slice S4).

**Files:** 1  ·  **LOC:** 195  ·  **Public symbols:** 5

### Public interface
- `check(gate: str, cond, evidence)` (function, `tools/test_family_injection.py`)
- `header(fid: str)` (function, `tools/test_family_injection.py`)
- `run_main(payload: dict)` (function, `tools/test_family_injection.py`)
- `Counting` (class, `tools/test_family_injection.py`)
- `main()` (function, `tools/test_family_injection.py`)

### Dependencies
`__future__`, `io`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `tools`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
