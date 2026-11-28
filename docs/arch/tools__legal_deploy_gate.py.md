# Architecture Spec -- `tools/legal_deploy_gate.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> CDIO-10 at publish time (spec vault/specs/cdio-10-publish-gate.md).

**Files:** 1  ·  **LOC:** 134  ·  **Public symbols:** 6

### Public interface
- `state_dir()` (function, `tools/legal_deploy_gate.py`)
- `ledger(row: dict)` (function, `tools/legal_deploy_gate.py`)
- `site_root(command: str, cwd: str)` (function, `tools/legal_deploy_gate.py`)
- `find_decl(root: str)` (function, `tools/legal_deploy_gate.py`)
- `decide(payload: dict)` (function, `tools/legal_deploy_gate.py`)
- `main()` (function, `tools/legal_deploy_gate.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `sys`, `time`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
