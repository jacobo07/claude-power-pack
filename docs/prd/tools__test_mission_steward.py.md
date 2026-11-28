# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_steward.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-STEWARD-* gates (WU-S1): the mission steward settles, salvages and proposes -- deterministically,

**Files:** 1  ·  **LOC:** 366  ·  **Public symbols:** 8

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_steward.py`)
- `journal(goal)` (function, `tools/test_mission_steward.py`)
- `ops(goal, op)` (function, `tools/test_mission_steward.py`)
- `transcript(path: Path, refused_input=None, ts='2099-01-01T00:00:00.000Z')` (function, `tools/test_mission_steward.py`)
- `case(state=gm.HALTED, hold=False, receipt=False, refused_input=None, with_goal=True, cap=50000000, goal_field=True, ts='2099-01-01T00:00:00.000Z')` (function, `tools/test_mission_steward.py`)
- `run(c, **kw)` (function, `tools/test_mission_steward.py`)
- `mine(rows, c)` (function, `tools/test_mission_steward.py`)
- `cli(*args, stdin=subprocess.DEVNULL)` (function, `tools/test_mission_steward.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `mission_spend`, `mission_steward`, `gsdx_chain`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
