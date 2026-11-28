# Constitution -- `tools/agent_carrier_run.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `write_grant(spec: A.AgentSpec, target_root: str | None)`
- `writes_outside(target_root: str, surfaces: list[str], written: list[str])`
- `carrier_agents_json(permission_class: str)`
- `parent_argv(exe: str, prompt: str, parent_model: str, grant: list[str], permission_class: str)`
- `parse_stream(lines: list[str])`
- `carrier_reply(s: dict)`
- `run(spec_id: str, mission: str, mode: str='virtual', model: str | None=None, parent_model: str='haiku', timeout: int=900, state_version: str | None=None, stream_out: Path | None=None, target_root: str | None=None, specs_dir: Path | None=None, *, purpose: str='manual', resolution_id: str | None=None, sink=None)`
- `resolve_and_run(task: str, mission: str, max_class: str='verifier', k: int=3, specs_dir: Path | None=None, use_cache: bool=True, cache_path: Path | None=None, *, sink=None, **run_kw)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
