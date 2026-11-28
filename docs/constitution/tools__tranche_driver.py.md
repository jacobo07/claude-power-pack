# Constitution -- `tools/tranche_driver.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `sha256_of(path)`
- `stale_stamps(p, root=None)`
- `unit_card(p, digest=None)`
- `slim_launch_argv(p, claude, profile, sid, card)`
- `spend(sid, projects=PROJECTS)`
- `calls_of(sid, projects=PROJECTS)`
- `boundaries(text)`
- `run(argv, timeout=None, stdin=None, cwd=None)`
- `check(p, sid, spend_fn=spend, run_fn=run)`
- `calls_for(sid, stop, feas_fn=None)`
- `declare_coordinator(co, res, spend_fn, run_fn, log)`
- `drive(packets, res, coordinator, cap, reserve, step_max, spend_fn=spend, run_fn=run, launch_fn=None, log=print, calls_fn=calls_for, manifest=None, calls_count_fn=calls_of, profile=None)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
