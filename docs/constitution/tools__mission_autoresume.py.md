# Constitution -- `tools/mission_autoresume.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `enabled()`
- `classify(reason: str)`
- `wall_left_s(rec: dict, now: float, default_hours: float)`
- `decide(rec: dict, halt: dict, now: float, *, why_not, default_hours: float, reserve)`
- `autoresume_pass(now: float | None=None, *, gm=None, lr=None, gsd_status=None, notify=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
