# Architecture Spec -- `tools/test_hook_stdin_liveness.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> test_hook_stdin_liveness.py -- V-STDIN-* gates.

**Files:** 1  ·  **LOC:** 393  ·  **Public symbols:** 5

### Public interface
- `process_cpu_seconds(pid: int)` (function, `tools/test_hook_stdin_liveness.py`)
- `strip_comments(src: str)` (function, `tools/test_hook_stdin_liveness.py`)
- `msys_to_win(p: str)` (function, `tools/test_hook_stdin_liveness.py`)
- `harness_spawned_scripts()` (function, `tools/test_hook_stdin_liveness.py`)
- `main()` (function, `tools/test_hook_stdin_liveness.py`)

### Dependencies
`__future__`, `json`, `os`, `pathlib`, `re`, `shutil`, `subprocess`, `sys`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
