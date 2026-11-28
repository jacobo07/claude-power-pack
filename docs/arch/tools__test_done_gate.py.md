# Architecture Spec -- `tools/test_done_gate.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DONEGATE-*: the ctx-rent-x done-gate must be able to return the other answer (mutation drill).

**Files:** 1  ·  **LOC:** 117  ·  **Public symbols:** 8

### Public interface
- `check(name, cond, ev='')` (function, `tools/test_done_gate.py`)
- `fresh()` (function, `tools/test_done_gate.py`)
- `status(root)` (function, `tools/test_done_gate.py`)
- `run(arm, proc, **kw)` (function, `tools/test_done_gate.py`)
- `qfile(runs)` (function, `tools/test_done_gate.py`)
- `rfile(doc)` (function, `tools/test_done_gate.py`)
- `gfile(succ, k29)` (function, `tools/test_done_gate.py`)
- `l2file(ctrl, trt, cor, n, budget=False, src=None)` (function, `tools/test_done_gate.py`)

### Dependencies
`copy`, `importlib`, `json`, `os`, `shutil`, `sys`, `tempfile`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
