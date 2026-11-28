# Architecture Spec -- `wiki/tools/cbr_probe.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> CBR probe: drives the REAL Constitutive Baseline Ratchet (modules/tower) to reproduce the

**Files:** 1  ·  **LOC:** 194  ·  **Public symbols:** 9

### Public interface
- `section(t)` (function, `wiki/tools/cbr_probe.py`)
- `real_data()` (function, `wiki/tools/cbr_probe.py`)
- `classify()` (function, `wiki/tools/cbr_probe.py`)
- `tmp_family()` (function, `wiki/tools/cbr_probe.py`)
- `load(root, n)` (function, `wiki/tools/cbr_probe.py`)
- `child_with(root, mutate, changes=None)` (function, `wiki/tools/cbr_probe.py`)
- `ratchet_cases()` (function, `wiki/tools/cbr_probe.py`)
- `promote_cases()` (function, `wiki/tools/cbr_probe.py`)
- `donegate_cases()` (function, `wiki/tools/cbr_probe.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `sys`, `tempfile`, `collections`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
