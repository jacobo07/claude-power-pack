# Constitution -- `tools/rollover_active.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `active_enabled()`
- `latest_receipt(session_id: str, state_dir: Optional[Path]=None)`
- `verify_clear(session_id: str, state_dir: Optional[Path]=None)`
- `claude_process()`
- `pending_path(proc: dict, state_dir: Optional[Path]=None)`
- `record_pending(predecessor: str, cwd: str, proc: dict, route: str, state_dir: Optional[Path]=None)`
- `take_pending(proc: dict, new_session: str, cwd: str, state_dir: Optional[Path]=None, now: Optional[float]=None)`
- `inbox_flag(session_id: str, cwd: str, text: str)`
- `tmux_deliver(session_id: str, text: str, transcript: str='', expect: str='', wait_s: float=TMUX_WAIT_S, sleep=time.sleep, now=time.time, transport=None)`
- `spawn_tmux(session_id: str, text: str, transcript: str, expect: str, env=None)`
- `deliver_resume(new_session: str, cwd: str, predecessor: str, transcript: str='', env=None)`
- `session_start(event: dict, env=None)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
