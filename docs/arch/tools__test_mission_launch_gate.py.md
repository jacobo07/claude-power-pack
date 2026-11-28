# Architecture Spec -- `tools/test_mission_launch_gate.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-LG-* gates: one pre-launch authority for every successor the mission supervisor starts.

**Files:** 1  ·  **LOC:** 645  ·  **Public symbols:** 20

### Public interface
- `check(name: str, cond, ev='')` (function, `tools/test_mission_launch_gate.py`)
- `guarded(name: str, fn)` (function, `tools/test_mission_launch_gate.py`)
- `R` (class, `tools/test_mission_launch_gate.py`)
- `iso(ts: float)` (function, `tools/test_mission_launch_gate.py`)
- `write_transcript(directory: Path, name: str, model: str, text: str, usage_zero: bool=True)` (function, `tools/test_mission_launch_gate.py`)
- `write_credentials(home: Path, *, expires_ms=None, refresh_expires_ms=None, refresh=True, mtime: float | None=None)` (function, `tools/test_mission_launch_gate.py`)
- `fresh_home(**cred)` (function, `tools/test_mission_launch_gate.py`)
- `scenario(transcript: Path | None, home: Path, env: dict | None=None)` (function, `tools/test_mission_launch_gate.py`)
- `names(events, ev)` (function, `tools/test_mission_launch_gate.py`)
- `drive_renewal(*, mid: str)` (function, `tools/test_mission_launch_gate.py`)
- `held_lineage(events, pred_id)` (function, `tools/test_mission_launch_gate.py`)
- `grp_renewal()` (function, `tools/test_mission_launch_gate.py`)
- `grp_lineage()` (function, `tools/test_mission_launch_gate.py`)
- `drive_relay(*, mid: str)` (function, `tools/test_mission_launch_gate.py`)
- `spy_preflight(answer)` (function, `tools/test_mission_launch_gate.py`)
- `verdict(v: str, reasons=(), why: str='')` (function, `tools/test_mission_launch_gate.py`)
- `grp_preflight()` (function, `tools/test_mission_launch_gate.py`)
- `grp_real_preflight()` (function, `tools/test_mission_launch_gate.py`)
- `run_all()` (function, `tools/test_mission_launch_gate.py`)
- `run_drill()` (function, `tools/test_mission_launch_gate.py`)

### Dependencies
`__future__`, `contextlib`, `datetime`, `json`, `os`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `provider_breaker`, `mission_launch_gate`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
