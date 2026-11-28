# PRD (Tier 1 -- Standard Task) -- `tools/agent_carrier_run.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> agent_carrier_run -- dispatch one compiled AgentSpec through a REAL carrier.

**Files:** 1  ·  **LOC:** 416  ·  **Public symbols:** 9

### Public interface
- `write_grant(spec: A.AgentSpec, target_root: str | None)` (function, `tools/agent_carrier_run.py`)
- `writes_outside(target_root: str, surfaces: list[str], written: list[str])` (function, `tools/agent_carrier_run.py`)
- `carrier_agents_json(permission_class: str)` (function, `tools/agent_carrier_run.py`)
- `parent_argv(exe: str, prompt: str, parent_model: str, grant: list[str], permission_class: str)` (function, `tools/agent_carrier_run.py`)
- `parse_stream(lines: list[str])` (function, `tools/agent_carrier_run.py`)
- `carrier_reply(s: dict)` (function, `tools/agent_carrier_run.py`)
- `run(spec_id: str, mission: str, mode: str='virtual', model: str | None=None, parent_model: str='haiku', timeout: int=900, state_version: str | None=None, stream_out: Path | None=None, target_root: str | None=None, specs_dir: Path | None=None, *, purpose: str='manual', resolution_id: str | None=None, sink=None)` (function, `tools/agent_carrier_run.py`)
- `resolve_and_run(task: str, mission: str, max_class: str='verifier', k: int=3, specs_dir: Path | None=None, use_cache: bool=True, cache_path: Path | None=None, *, sink=None, **run_kw)` (function, `tools/agent_carrier_run.py`)
- `main(argv=None)` (function, `tools/agent_carrier_run.py`)

### Dependencies
`__future__`, `argparse`, `json`, `re`, `shutil`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
