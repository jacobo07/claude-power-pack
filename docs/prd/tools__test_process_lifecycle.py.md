# PRD (Tier 1 -- Standard Task) -- `tools/test_process_lifecycle.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-LIFE-* gates: process lifecycle (vault/plans/ce-lifecycle-master-plan-2026-10-08.md).

**Files:** 1  ·  **LOC:** 335  ·  **Public symbols:** 9

### Public interface
- `check(gate, cond, ev)` (function, `tools/test_process_lifecycle.py`)
- `run_node(script, payload, env_extra=None, cwd=None, timeout=60)` (function, `tools/test_process_lifecycle.py`)
- `parse(out)` (function, `tools/test_process_lifecycle.py`)
- `planted_dispatcher(tmp: Path, entry_json: str)` (function, `tools/test_process_lifecycle.py`)
- `g_transport()` (function, `tools/test_process_lifecycle.py`)
- `g_binding()` (function, `tools/test_process_lifecycle.py`)
- `g_roots()` (function, `tools/test_process_lifecycle.py`)
- `g_launcher()` (function, `tools/test_process_lifecycle.py`)
- `main()` (function, `tools/test_process_lifecycle.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
