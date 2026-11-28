# Constitution -- `tools/test_mission_launch_gate.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(name: str, cond, ev='')`
- `guarded(name: str, fn)`
- `R`
- `iso(ts: float)`
- `write_transcript(directory: Path, name: str, model: str, text: str, usage_zero: bool=True)`
- `write_credentials(home: Path, *, expires_ms=None, refresh_expires_ms=None, refresh=True, mtime: float | None=None)`
- `fresh_home(**cred)`
- `scenario(transcript: Path | None, home: Path, env: dict | None=None)`
- `names(events, ev)`
- `drive_renewal(*, mid: str)`
- `held_lineage(events, pred_id)`
- `grp_renewal()`
- `grp_lineage()`
- `drive_relay(*, mid: str)`
- `spy_preflight(answer)`
- `verdict(v: str, reasons=(), why: str='')`
- `grp_preflight()`
- `grp_real_preflight()`
- `run_all()`
- `run_drill()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
