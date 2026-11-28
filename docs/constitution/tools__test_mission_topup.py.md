# Constitution -- `tools/test_mission_topup.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `git(repo, *args)`
- `new_repo(name)`
- `commit(repo, rel, text)`
- `decide(mid, text, decision_id=None)`
- `sender(text)`
- `mission(name, hold_reason=TRIP, kind='cost')`
- `trip(mid, reason=TRIP, kind='cost', at=None)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
