# Constitution -- `modules/durable_job`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ProcIdent`
- `cmdline_sha256(argv)`
- `identify(pid: int)`
- `same_process(a: ProcIdent | None, b: ProcIdent | None)`
- `is_alive(ident: ProcIdent | None)`
- `popen_group_kwargs()`
- `kill_tree(ident: ProcIdent)`
- `DurableJobError(Exception)`
- `IllegalTransition(DurableJobError)`
- `StaleFence(DurableJobError)`
- `AckOrderError(DurableJobError)`
- `job_id_for(mission_id: str, kind: str, idempotency_key: str, input_version: str)`
- `default_db_path()`
- `retry_allowed(job_class: str, state: str)`
- `DurableJobStore`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
