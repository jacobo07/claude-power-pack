# Architecture Spec -- `tools/test_mcp_scope.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MCPSCOPE-* gates for tools/mcp_scope.py (Resource Residency Fabric P1). Runs on temp files only.

**Files:** 1  ·  **LOC:** 76  ·  **Public symbols:** 2

### Public interface
- `gate(name: str, ok: bool, why: str='')` (function, `tools/test_mcp_scope.py`)
- `run(tmp: dict, *args: str, env: dict | None=None)` (function, `tools/test_mcp_scope.py`)

### Dependencies
`json`, `os`, `subprocess`, `sys`, `tempfile`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
