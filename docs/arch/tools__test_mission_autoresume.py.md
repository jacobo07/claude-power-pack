# Architecture Spec -- `tools/test_mission_autoresume.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MAR-* gates for spec vault/specs/mission-autoresume.md (tools/mission_autoresume.py + its supervise wiring).

**Files:** 1  ·  **LOC:** 198  ·  **Public symbols:** 7

### Public interface
- `check(gate: str, cond: bool, msg: str)` (function, `tools/test_mission_autoresume.py`)
- `notify(mid, key, why)` (function, `tools/test_mission_autoresume.py`)
- `halted(reason=ITER, *, auto=True, hold=None, hours_used=10.0, max_hours=72.0, extra=None)` (function, `tools/test_mission_autoresume.py`)
- `halt_at(mid)` (function, `tools/test_mission_autoresume.py`)
- `successors(mid)` (function, `tools/test_mission_autoresume.py`)
- `run(now)` (function, `tools/test_mission_autoresume.py`)
- `main()` (function, `tools/test_mission_autoresume.py`)

### Dependencies
`__future__`, `os`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `gsd_long_run`, `mission_autoresume`, `mission_spend`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
