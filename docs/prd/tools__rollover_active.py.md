# PRD (Tier 1 -- Standard Task) -- `tools/rollover_active.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Active interactive rollover: /kclear -> /clear -> /kresume, delivered automatically.

**Files:** 1  ·  **LOC:** 330  ·  **Public symbols:** 13

### Public interface
- `active_enabled()` (function, `tools/rollover_active.py`)
- `latest_receipt(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover_active.py`)
- `verify_clear(session_id: str, state_dir: Optional[Path]=None)` (function, `tools/rollover_active.py`)
- `claude_process()` (function, `tools/rollover_active.py`)
- `pending_path(proc: dict, state_dir: Optional[Path]=None)` (function, `tools/rollover_active.py`)
- `record_pending(predecessor: str, cwd: str, proc: dict, route: str, state_dir: Optional[Path]=None)` (function, `tools/rollover_active.py`)
- `take_pending(proc: dict, new_session: str, cwd: str, state_dir: Optional[Path]=None, now: Optional[float]=None)` (function, `tools/rollover_active.py`)
- `inbox_flag(session_id: str, cwd: str, text: str)` (function, `tools/rollover_active.py`)
- `tmux_deliver(session_id: str, text: str, transcript: str='', expect: str='', wait_s: float=TMUX_WAIT_S, sleep=time.sleep, now=time.time, transport=None)` (function, `tools/rollover_active.py`)
- `spawn_tmux(session_id: str, text: str, transcript: str, expect: str, env=None)` (function, `tools/rollover_active.py`)
- `deliver_resume(new_session: str, cwd: str, predecessor: str, transcript: str='', env=None)` (function, `tools/rollover_active.py`)
- `session_start(event: dict, env=None)` (function, `tools/rollover_active.py`)
- `main(argv=None)` (function, `tools/rollover_active.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `os`, `re`, `subprocess`, `sys`, `time`, `pathlib`, `typing`, `rollover`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
