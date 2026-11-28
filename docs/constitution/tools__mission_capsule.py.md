# Constitution -- `tools/mission_capsule.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `state_dir(explicit=None)`
- `capsule_key(rec: dict)`
- `worker_name(mission_id: str, epoch)`
- `render_obligations(manager: Optional[dict])`
- `goal_pointer(manager: Optional[dict], work_dir: str)`
- `ask_gsd(work_dir: str, workstream: Optional[str])`
- `transcript_mark(transcript)`
- `compile_mission_capsule(rec: dict, *, origin: str, note: str='', work_dir: Optional[str]=None, transcript: Optional[str]=None, packet: Optional[dict]=None, manager: Optional[dict]=None, ask: Optional[Callable]=None, children: Optional[dict]=None, child_reader: Optional[Callable]=None, find_transcript: Optional[Callable]=None, now: Optional[float]=None)`
- `seal_mission(cap: dict, sd=None)`
- `gate_before_stop(key: str, sd=None, now: Optional[float]=None, max_age_s: float=ro.RESET_MAX_AGE_S)`
- `arm_successor(rec: dict, sd=None, now: Optional[float]=None, capsule_key: Optional[str]=None)`
- `bind_successor(mission_id: str, worker: str, *, bg_id: Optional[str]=None, owner_session: Optional[str]=None, sd=None)`
- `audit_mission(mission_id: str, sd=None, load=None, events=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
