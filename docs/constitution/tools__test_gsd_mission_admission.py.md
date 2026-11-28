# Constitution -- `tools/test_gsd_mission_admission.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `refused(fn)`
- `runner(argv, cwd)`
- `worker_sid(mid: str)`
- `write(name: str, obj)`
- `mission(mid: str, packet: bool=True)`
- `launch(mid: str)`
- `admit(mid: str, route_name: str, route=THIN, measure=lambda r: None)`
- `refused_launch(mid: str)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
