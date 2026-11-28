# Constitution -- `tools/test_mission_autoresume.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate: str, cond: bool, msg: str)`
- `notify(mid, key, why)`
- `halted(reason=ITER, *, auto=True, hold=None, hours_used=10.0, max_hours=72.0, extra=None)`
- `halt_at(mid)`
- `successors(mid)`
- `run(now)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
