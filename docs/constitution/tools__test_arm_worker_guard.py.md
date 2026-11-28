# Constitution -- `tools/test_arm_worker_guard.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(name, ok, detail='')`
- `Sentinel(Exception)`
- `boom(*a, **k)`
- `worker_record(sid, state)`
- `set_env(sid, guard=None)`
- `raises(fn)`
- `sentinel_reached()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
