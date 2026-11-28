# PRD (Tier 1 -- Standard Task) -- `tools/test_arm_worker_guard.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> A4-P5: a mission worker cannot launch a mission (arm launch=True refused at the effect).

**Files:** 1  ·  **LOC:** 102  ·  **Public symbols:** 7

### Public interface
- `check(name, ok, detail='')` (function, `tools/test_arm_worker_guard.py`)
- `Sentinel(Exception)` (class, `tools/test_arm_worker_guard.py`)
- `boom(*a, **k)` (function, `tools/test_arm_worker_guard.py`)
- `worker_record(sid, state)` (function, `tools/test_arm_worker_guard.py`)
- `set_env(sid, guard=None)` (function, `tools/test_arm_worker_guard.py`)
- `raises(fn)` (function, `tools/test_arm_worker_guard.py`)
- `sentinel_reached()` (function, `tools/test_arm_worker_guard.py`)

### Dependencies
`os`, `sys`, `tempfile`, `pathlib`, `gsd_mission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
