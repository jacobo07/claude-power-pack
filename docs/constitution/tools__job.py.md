# Constitution -- `tools/job.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `cmd_enqueue(st: DurableJobStore, a)`
- `cmd_status(st, a)`
- `cmd_list(st, a)`
- `cmd_cancel(st, a)`
- `cmd_results(st, a)`
- `cmd_ack(st, a)`
- `cmd_recover(st, a)`
- `cmd_run(st, a)`
- `build_parser()`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
