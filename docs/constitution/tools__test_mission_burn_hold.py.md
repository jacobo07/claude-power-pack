# Constitution -- `tools/test_mission_burn_hold.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `git(*args, when: float | None=None)`
- `commit(msg: str, when: float)`
- `arm(ws, **kw)`
- `burned(ws, *, tokens=None, stamp=None, fp='fp-origin', measured=True)`
- `supersede(ws, old)`
- `refused(fn, needle)`
- `events(mid, name)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
