# Constitution -- `tools/tmux_transport.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `tmux(socket: str | None, args: list[str], timeout: float=CLI_TIMEOUT_S)`
- `endpoint_path(session_id: str)`
- `parse_tmux_env(tmux_var: str, pane_var: str)`
- `capture_endpoint(session_id: str, env=None)`
- `read_endpoint(session_id: str)`
- `parse_panes(stdout: str)`
- `resolve(ep: dict, panes: list[dict], server_pid: int | None)`
- `server_pid(socket: str)`
- `look(ep: dict)`
- `pane_digest(ep: dict)`
- `wait_quiescent(ep: dict, sleep=time.sleep, now=time.time)`
- `deliver(session_id: str, kind: str, text: str, transcript: str='', cid: str | None=None, requested_at: float | None=None, sleep=time.sleep, now=time.time)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
