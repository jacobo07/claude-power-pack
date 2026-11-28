# Constitution -- `tools/test_mission_steward.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `journal(goal)`
- `ops(goal, op)`
- `transcript(path: Path, refused_input=None, ts='2099-01-01T00:00:00.000Z')`
- `case(state=gm.HALTED, hold=False, receipt=False, refused_input=None, with_goal=True, cap=50000000, goal_field=True, ts='2099-01-01T00:00:00.000Z')`
- `run(c, **kw)`
- `mine(rows, c)`
- `cli(*args, stdin=subprocess.DEVNULL)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
