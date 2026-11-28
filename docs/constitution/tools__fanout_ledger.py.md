# Constitution -- `tools/fanout_ledger.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `classify_root(kind, source, entrypoint, title)`
- `project_of(transcript)`
- `workflow_of(agent_type)`
- `spawn_outcome(result_ts, is_error, head, linked: bool)`
- `spawn_rows(con, start: float, end: float)`
- `root_resolver(con)`
- `load_calls(con, start: float, end: float, prices: dict | None=None)`
- `summary(con, start: float, end: float)`
- `top(con, start: float, end: float, n: int=10)`
- `shape(con, start: float, end: float, n: int | None=None)`
- `prompt_tree(con, prompt_id: str)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
