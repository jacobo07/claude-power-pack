# Constitution -- `tools/rollover.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `shadow_enabled()`
- `active_enabled()`
- `repo_facts(cwd: str)`
- `foreign_custody(writes: list[str], capsule_root: Optional[str])`
- `session_writes(transcript: Optional[Path])`
- `usage_facts(transcript: Optional[Path])`
- `price_ratio(model: str)`
- `child_state(session_id: str)`
- `current_session()`
- `session_cwd(session_id: str)`
- `host_identity()`
- `goal_pointer(cwd: str, writes: list[str], explicit: Optional[str]=None)`
- `obligations_from(path: Optional[str])`
- `handoff_facts(cwd: str, session_id: str='')`
- `compile_capsule(session_id: str, cwd: str, transcript: Optional[str], *, goal: Optional[str]=None, next_items: Optional[list[str]]=None, summary: str='')`
- `completeness(capsule: dict, now: Optional[float]=None)`
- `capsule_path(session_id: str, state_dir: Optional[Path]=None)`
- `mission_key(mission_id: str, epoch)`
- `seal(capsule: dict, state_dir: Optional[Path]=None)`
- `safe_to_forget(receipt: dict, comp: dict)`
- `sealed_receipt(session_id: str, state_dir: Optional[Path]=None)`
- `gate(session_id: str, state_dir: Optional[Path]=None, max_age_s: float=RESET_MAX_AGE_S, now: Optional[float]=None)`
- `bootstrap(capsule: dict)`
- `decide(usage: dict, capsule_bytes: int, boundary: bool, used_pct: Optional[float], ratio: dict, pressure_pct: float=70.0, horizon=HORIZON_CALLS, rehydration: Optional[dict]=None)`
- `at_boundary(repo: dict, start_head: Optional[str])`
- `read_claim(session_id: str, state_dir: Optional[Path]=None)`
- `claim(session_id: str, claimant: str, state_dir: Optional[Path]=None, *, host: Optional[dict]=None, now: Optional[float]=None, lease_s: float=CLAIM_LEASE_S, alive=None)`
- `note_refresh(session_id: str, claimant: str, verdict: str, state_dir: Optional[Path]=None, now: Optional[float]=None, snapshot: Optional[dict]=None)`
- `precert_path(mission_id: str, state_dir: Optional[Path]=None)`
- `precert_write(mission_id: str, fields: dict, state_dir: Optional[Path]=None)`
- `precert_read(mission_id: str, state_dir: Optional[Path]=None)`
- `refresh(capsule: dict, cwd: str)`
- `obligations_now(capsule: dict)`
- `reality_now(capsule: dict, cwd: str='')`
- `exam(capsule: dict, reality: Optional[dict]=None)`
- `certify(capsule: dict, answers: dict, reality: Optional[dict]=None)`
- `ledger(event: str, state_dir: Optional[Path]=None, **fields)`
- `resumable(capsule: dict)`
- `capsule_is_here(cap: dict, cwd: str)`
- `same_host(cap: dict, host: Optional[dict])`
- `newest_capsule(cwd: str, state_dir: Optional[Path]=None, exclude: str='', skipped: Optional[list]=None, host: Optional[dict]=None)`
- `observe(session_id: str, cwd: str, transcript: Optional[str], used_pct: Optional[float], tier: str='', start_head: Optional[str]=None, state_dir: Optional[Path]=None)`
- `horizon_evidence(state_dir: Optional[Path]=None, now: Optional[float]=None)`
- `claim_holder(session_id: str, state_dir: Optional[Path]=None)`
- `resume_flow(cap: dict, claimant: str, cwd: str, state_dir: Optional[Path]=None, certify_cmd: Optional[str]=None, obligations: Optional[list]=None)`
- `certify_flow(key: str, claimant: str, answers: Optional[dict], state_dir: Optional[Path]=None)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
