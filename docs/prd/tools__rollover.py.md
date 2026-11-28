# PRD (Tier 1 -- Standard Task) -- `tools/rollover.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Interactive context rollover (P3) -- capsule, safe-to-forget, resume.

**Files:** 1  ·  **LOC:** 1444  ·  **Public symbols:** 47

### Public interface
- `shadow_enabled()` (function, `tools/rollover.py`)
- `active_enabled()` (function, `tools/rollover.py`)
- `repo_facts(cwd: str)` (function, `tools/rollover.py`)
- `foreign_custody(writes: list[str], capsule_root: Optional[str])` (function, `tools/rollover.py`)
- `session_writes(transcript: Optional[Path])` (function, `tools/rollover.py`)
- `usage_facts(transcript: Optional[Path])` (function, `tools/rollover.py`)
- `price_ratio(model: str)` (function, `tools/rollover.py`)
- `child_state(session_id: str)` (function, `tools/rollover.py`)
- `current_session()` (function, `tools/rollover.py`)
- `session_cwd(session_id: str)` (function, `tools/rollover.py`)
- `host_identity()` (function, `tools/rollover.py`)
- `goal_pointer(cwd: str, writes: list[str], explicit: Optional[str]=None)` (function, `tools/rollover.py`)
- `obligations_from(path: Optional[str])` (function, `tools/rollover.py`)
- `handoff_facts(cwd: str, session_id: str='')` (function, `tools/rollover.py`)
- `compile_capsule(session_id: str, cwd: str, transcript: Optional[str], *, goal: Optional[str]=None, next_items: Optional[list[str]]=None, summary: str='')` (function, `tools/rollover.py`)
- `completeness(capsule: dict, now: Optional[float]=None)` (function, `tools/rollover.py`)
- `capsule_path(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `mission_key(mission_id: str, epoch)` (function, `tools/rollover.py`)
- `seal(capsule: dict, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `safe_to_forget(receipt: dict, comp: dict)` (function, `tools/rollover.py`)
- `sealed_receipt(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `gate(session_id: str, state_dir: Optional[Path]=None, max_age_s: float=RESET_MAX_AGE_S, now: Optional[float]=None)` (function, `tools/rollover.py`)
- `bootstrap(capsule: dict)` (function, `tools/rollover.py`)
- `decide(usage: dict, capsule_bytes: int, boundary: bool, used_pct: Optional[float], ratio: dict, pressure_pct: float=70.0, horizon=HORIZON_CALLS, rehydration: Optional[dict]=None)` (function, `tools/rollover.py`)
- `at_boundary(repo: dict, start_head: Optional[str])` (function, `tools/rollover.py`)
- `read_claim(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `claim(session_id: str, claimant: str, state_dir: Optional[Path]=None, *, host: Optional[dict]=None, now: Optional[float]=None, lease_s: float=CLAIM_LEASE_S, alive=None)` (function, `tools/rollover.py`)
- `note_refresh(session_id: str, claimant: str, verdict: str, state_dir: Optional[Path]=None, now: Optional[float]=None, snapshot: Optional[dict]=None)` (function, `tools/rollover.py`)
- `precert_path(mission_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `precert_write(mission_id: str, fields: dict, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `precert_read(mission_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `refresh(capsule: dict, cwd: str)` (function, `tools/rollover.py`)
- `obligations_now(capsule: dict)` (function, `tools/rollover.py`)
- `reality_now(capsule: dict, cwd: str='')` (function, `tools/rollover.py`)
- `exam(capsule: dict, reality: Optional[dict]=None)` (function, `tools/rollover.py`)
- `certify(capsule: dict, answers: dict, reality: Optional[dict]=None)` (function, `tools/rollover.py`)
- `ledger(event: str, state_dir: Optional[Path]=None, **fields)` (function, `tools/rollover.py`)
- `resumable(capsule: dict)` (function, `tools/rollover.py`)
- `capsule_is_here(cap: dict, cwd: str)` (function, `tools/rollover.py`)
- `same_host(cap: dict, host: Optional[dict])` (function, `tools/rollover.py`)
- `newest_capsule(cwd: str, state_dir: Optional[Path]=None, exclude: str='', skipped: Optional[list]=None, host: Optional[dict]=None)` (function, `tools/rollover.py`)
- `observe(session_id: str, cwd: str, transcript: Optional[str], used_pct: Optional[float], tier: str='', start_head: Optional[str]=None, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `horizon_evidence(state_dir: Optional[Path]=None, now: Optional[float]=None)` (function, `tools/rollover.py`)
- `claim_holder(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `resume_flow(cap: dict, claimant: str, cwd: str, state_dir: Optional[Path]=None, certify_cmd: Optional[str]=None, obligations: Optional[list]=None)` (function, `tools/rollover.py`)
- `certify_flow(key: str, claimant: str, answers: Optional[dict], state_dir: Optional[Path]=None)` (function, `tools/rollover.py`)
- `main(argv=None)` (function, `tools/rollover.py`)

### Dependencies
`__future__`, `argparse`, `datetime`, `hashlib`, `json`, `os`, `re`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`, `typing`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
