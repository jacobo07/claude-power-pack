# PRD (Tier 1 -- Standard Task) -- `tools/mission_capsule.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Mission capsule adapter -- capsule-v2 for cpp-gsd-long workers (spec vault/specs/mission-capsule-rollover.md).

**Files:** 1  ·  **LOC:** 481  ·  **Public symbols:** 13

### Public interface
- `state_dir(explicit=None)` (function, `tools/mission_capsule.py`)
- `capsule_key(rec: dict)` (function, `tools/mission_capsule.py`)
- `worker_name(mission_id: str, epoch)` (function, `tools/mission_capsule.py`)
- `render_obligations(manager: Optional[dict])` (function, `tools/mission_capsule.py`)
- `goal_pointer(manager: Optional[dict], work_dir: str)` (function, `tools/mission_capsule.py`)
- `ask_gsd(work_dir: str, workstream: Optional[str])` (function, `tools/mission_capsule.py`)
- `transcript_mark(transcript)` (function, `tools/mission_capsule.py`)
- `compile_mission_capsule(rec: dict, *, origin: str, note: str='', work_dir: Optional[str]=None, transcript: Optional[str]=None, packet: Optional[dict]=None, manager: Optional[dict]=None, ask: Optional[Callable]=None, children: Optional[dict]=None, child_reader: Optional[Callable]=None, find_transcript: Optional[Callable]=None, now: Optional[float]=None)` (function, `tools/mission_capsule.py`)
- `seal_mission(cap: dict, sd=None)` (function, `tools/mission_capsule.py`)
- `gate_before_stop(key: str, sd=None, now: Optional[float]=None, max_age_s: float=ro.RESET_MAX_AGE_S)` (function, `tools/mission_capsule.py`)
- `arm_successor(rec: dict, sd=None, now: Optional[float]=None, capsule_key: Optional[str]=None)` (function, `tools/mission_capsule.py`)
- `bind_successor(mission_id: str, worker: str, *, bg_id: Optional[str]=None, owner_session: Optional[str]=None, sd=None)` (function, `tools/mission_capsule.py`)
- `audit_mission(mission_id: str, sd=None, load=None, events=None)` (function, `tools/mission_capsule.py`)

### Dependencies
`__future__`, `json`, `os`, `pathlib`, `typing`, `rollover`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
