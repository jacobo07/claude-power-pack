# Architecture Spec -- `tools/test_mission_cycle_extension.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-CYC-* gates: the iteration cap extends itself on a progressing, funded mission (spec mission-cycle-extension).

**Files:** 1  ·  **LOC:** 145  ·  **Public symbols:** 8

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_cycle_extension.py`)
- `mission(*, iterations=12, cap=12, auth=AUTH, fp='fp-new', stalls=0, measured=True, exts=None, state=None)` (function, `tools/test_mission_cycle_extension.py`)
- `spent(n)` (function, `tools/test_mission_cycle_extension.py`)
- `run(rec, spend=25510000)` (function, `tools/test_mission_cycle_extension.py`)
- `halts(rec)` (function, `tools/test_mission_cycle_extension.py`)
- `unchanged(gate, rec, **kw)` (function, `tools/test_mission_cycle_extension.py`)
- `main()` (function, `tools/test_mission_cycle_extension.py`)
- `drills()` (function, `tools/test_mission_cycle_extension.py`)

### Dependencies
`__future__`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
