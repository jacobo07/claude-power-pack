# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_topup.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-TOPUP-* gates for tools/mission_topup.py (spec vault/specs/mission-auto-topup.md).

**Files:** 1  ·  **LOC:** 211  ·  **Public symbols:** 9

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_topup.py`)
- `git(repo, *args)` (function, `tools/test_mission_topup.py`)
- `new_repo(name)` (function, `tools/test_mission_topup.py`)
- `commit(repo, rel, text)` (function, `tools/test_mission_topup.py`)
- `decide(mid, text, decision_id=None)` (function, `tools/test_mission_topup.py`)
- `sender(text)` (function, `tools/test_mission_topup.py`)
- `mission(name, hold_reason=TRIP, kind='cost')` (function, `tools/test_mission_topup.py`)
- `trip(mid, reason=TRIP, kind='cost', at=None)` (function, `tools/test_mission_topup.py`)
- `main()` (function, `tools/test_mission_topup.py`)

### Dependencies
`__future__`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `mission_topup`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
