# Architecture Spec -- `tools/test_rollover_horizon_wiring.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-HW-* gates: the live callers feed decide() measured remaining-work evidence (plan ccp-s16 §16.1

**Files:** 1  ·  **LOC:** 101  ·  **Public symbols:** 4

### Public interface
- `ok(gate, cond, ev='')` (function, `tools/test_rollover_horizon_wiring.py`)
- `call(mid, ctx)` (function, `tools/test_rollover_horizon_wiring.py`)
- `artifact(state: Path, values, expires_in=3600.0, schema=None)` (function, `tools/test_rollover_horizon_wiring.py`)
- `main()` (function, `tools/test_rollover_horizon_wiring.py`)

### Dependencies
`__future__`, `json`, `os`, `sys`, `tempfile`, `time`, `pathlib`, `rollover`, `rollover_econ`, `rollover_replay`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
