# Architecture Spec -- `tools/test_a5_u7.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> A5-U7: stall trip K (guard + mission_spend default, env CPP_NOPROGRESS_K) and singleflight canary.

**Files:** 1  ·  **LOC:** 181  ·  **Public symbols:** 4

### Public interface
- `check(name, cond, ev='')` (function, `tools/test_a5_u7.py`)
- `guard_denies(gap, env_k=None, path=GUARD, budget_k=None)` (function, `tools/test_a5_u7.py`)
- `suite_guard(path, tag)` (function, `tools/test_a5_u7.py`)
- `main()` (function, `tools/test_a5_u7.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `types`, `gsd_mission`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
