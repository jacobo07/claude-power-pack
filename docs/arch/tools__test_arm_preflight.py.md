# Architecture Spec -- `tools/test_arm_preflight.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-PRE-* gates for gsd_mission.arm_preflight (flow-compression S2). Injected readers; no launch, no host state.

**Files:** 1  ·  **LOC:** 157  ·  **Public symbols:** 7

### Public interface
- `Reached(Exception)` (class, `tools/test_arm_preflight.py`)
- `check(name, cond, detail='')` (function, `tools/test_arm_preflight.py`)
- `status(outcome, reason='r')` (function, `tools/test_arm_preflight.py`)
- `mem(mb)` (function, `tools/test_arm_preflight.py`)
- `pre(cmd='/gsd-autonomous --ws x', **kw)` (function, `tools/test_arm_preflight.py`)
- `by(res, name)` (function, `tools/test_arm_preflight.py`)
- `main()` (function, `tools/test_arm_preflight.py`)

### Dependencies
`__future__`, `os`, `sys`, `tempfile`, `pathlib`, `gsd_mission`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
