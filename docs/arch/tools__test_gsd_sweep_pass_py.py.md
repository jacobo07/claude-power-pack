# Architecture Spec -- `tools/test_gsd_sweep_pass_py.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-SWEEPPY-* gates for tools/gsd_sweep_pass.py -- the T7 pass contract, portable twin.

**Files:** 1  ·  **LOC:** 150  ·  **Public symbols:** 4

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_gsd_sweep_pass_py.py`)
- `pid_alive(pid: int)` (function, `tools/test_gsd_sweep_pass_py.py`)
- `wait_for(pred, secs=30)` (function, `tools/test_gsd_sweep_pass_py.py`)
- `main()` (function, `tools/test_gsd_sweep_pass_py.py`)

### Dependencies
`__future__`, `json`, `os`, `signal`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
