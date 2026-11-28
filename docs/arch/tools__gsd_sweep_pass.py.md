# Architecture Spec -- `tools/gsd_sweep_pass.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> gsd_sweep_pass.py -- the sweep pass contract (T7) as a portable Python entry point.

**Files:** 1  ·  **LOC:** 158  ·  **Public symbols:** 2

### Public interface
- `run_stage(name: str, py: str, tools: Path, timeout_s: int)` (function, `tools/gsd_sweep_pass.py`)
- `main(argv=None)` (function, `tools/gsd_sweep_pass.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `signal`, `subprocess`, `sys`, `tempfile`, `time`, `datetime`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
