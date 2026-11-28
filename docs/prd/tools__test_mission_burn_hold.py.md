# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_burn_hold.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-BURN-HOLD-* gates for BAMR P5 (vault/specs/budget-aware-mission-recovery.md): the burn-optimisation hold at

**Files:** 1  ·  **LOC:** 183  ·  **Public symbols:** 9

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_burn_hold.py`)
- `git(*args, when: float | None=None)` (function, `tools/test_mission_burn_hold.py`)
- `commit(msg: str, when: float)` (function, `tools/test_mission_burn_hold.py`)
- `arm(ws, **kw)` (function, `tools/test_mission_burn_hold.py`)
- `burned(ws, *, tokens=None, stamp=None, fp='fp-origin', measured=True)` (function, `tools/test_mission_burn_hold.py`)
- `supersede(ws, old)` (function, `tools/test_mission_burn_hold.py`)
- `refused(fn, needle)` (function, `tools/test_mission_burn_hold.py`)
- `events(mid, name)` (function, `tools/test_mission_burn_hold.py`)
- `main()` (function, `tools/test_mission_burn_hold.py`)

### Dependencies
`__future__`, `os`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`, `gsd_mission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
