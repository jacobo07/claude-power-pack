# Constitution -- `tools/test_durable_job.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate: str, cond: bool, ev: str='')`
- `tmpdir()`
- `Clock`
- `new_store(clock=None)`
- `probe_fence()`
- `probe_input_version()`
- `probe_ack_separation()`
- `gates_identity()`
- `gates_fence()`
- `gates_lifecycle()`
- `gates_classes()`
- `gates_cancel()`
- `gates_results()`
- `gates_durable()`
- `gates_procident()`
- `cli(db: Path, *args)`
- `gates_cli()`
- `drill(name: str, switch: str, probe)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
