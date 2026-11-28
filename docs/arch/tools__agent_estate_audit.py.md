# Architecture Spec -- `tools/agent_estate_audit.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> agent_estate_audit -- measure the agent estate a parent session pays for.

**Files:** 1  ·  **LOC:** 221  ·  **Public symbols:** 8

### Public interface
- `parse_agent(path: Path)` (function, `tools/agent_estate_audit.py`)
- `read_surface(root: Path)` (function, `tools/agent_estate_audit.py`)
- `surfaces()` (function, `tools/agent_estate_audit.py`)
- `collisions(agents: list[dict])` (function, `tools/agent_estate_audit.py`)
- `duplication(agents: list[dict])` (function, `tools/agent_estate_audit.py`)
- `audit(roots: dict[str, Path])` (function, `tools/agent_estate_audit.py`)
- `render_md(r: dict)` (function, `tools/agent_estate_audit.py`)
- `main(argv=None)` (function, `tools/agent_estate_audit.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `re`, `sys`, `collections`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
