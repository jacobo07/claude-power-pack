# PRD (Tier 1 -- Standard Task) -- `tools/tmux_transport.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> tmux_transport -- exact-target continuation delivery for a Claude session inside tmux.

**Files:** 1  ·  **LOC:** 323  ·  **Public symbols:** 13

### Public interface
- `tmux(socket: str | None, args: list[str], timeout: float=CLI_TIMEOUT_S)` (function, `tools/tmux_transport.py`)
- `endpoint_path(session_id: str)` (function, `tools/tmux_transport.py`)
- `parse_tmux_env(tmux_var: str, pane_var: str)` (function, `tools/tmux_transport.py`)
- `capture_endpoint(session_id: str, env=None)` (function, `tools/tmux_transport.py`)
- `read_endpoint(session_id: str)` (function, `tools/tmux_transport.py`)
- `parse_panes(stdout: str)` (function, `tools/tmux_transport.py`)
- `resolve(ep: dict, panes: list[dict], server_pid: int | None)` (function, `tools/tmux_transport.py`)
- `server_pid(socket: str)` (function, `tools/tmux_transport.py`)
- `look(ep: dict)` (function, `tools/tmux_transport.py`)
- `pane_digest(ep: dict)` (function, `tools/tmux_transport.py`)
- `wait_quiescent(ep: dict, sleep=time.sleep, now=time.time)` (function, `tools/tmux_transport.py`)
- `deliver(session_id: str, kind: str, text: str, transcript: str='', cid: str | None=None, requested_at: float | None=None, sleep=time.sleep, now=time.time)` (function, `tools/tmux_transport.py`)
- `main(argv=None)` (function, `tools/tmux_transport.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `os`, `re`, `subprocess`, `sys`, `time`, `pathlib`, `continuation_transport`, `gsd_long_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
