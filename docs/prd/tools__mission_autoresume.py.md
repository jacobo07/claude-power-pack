# PRD (Tier 1 -- Standard Task) -- `tools/mission_autoresume.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Auto-resume of stopped missions (spec vault/specs/mission-autoresume.md).

**Files:** 1  ·  **LOC:** 155  ·  **Public symbols:** 5

### Public interface
- `enabled()` (function, `tools/mission_autoresume.py`)
- `classify(reason: str)` (function, `tools/mission_autoresume.py`)
- `wall_left_s(rec: dict, now: float, default_hours: float)` (function, `tools/mission_autoresume.py`)
- `decide(rec: dict, halt: dict, now: float, *, why_not, default_hours: float, reserve)` (function, `tools/mission_autoresume.py`)
- `autoresume_pass(now: float | None=None, *, gm=None, lr=None, gsd_status=None, notify=None)` (function, `tools/mission_autoresume.py`)

### Dependencies
`__future__`, `os`, `re`, `time`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
