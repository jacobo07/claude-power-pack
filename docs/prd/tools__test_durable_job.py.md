# PRD (Tier 1 -- Standard Task) -- `tools/test_durable_job.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DJ-* gates for the Certified Durable Job Primitive (UAEF W1).

**Files:** 1  ·  **LOC:** 431  ·  **Public symbols:** 19

### Public interface
- `check(gate: str, cond: bool, ev: str='')` (function, `tools/test_durable_job.py`)
- `tmpdir()` (function, `tools/test_durable_job.py`)
- `Clock` (class, `tools/test_durable_job.py`)
- `new_store(clock=None)` (function, `tools/test_durable_job.py`)
- `probe_fence()` (function, `tools/test_durable_job.py`)
- `probe_input_version()` (function, `tools/test_durable_job.py`)
- `probe_ack_separation()` (function, `tools/test_durable_job.py`)
- `gates_identity()` (function, `tools/test_durable_job.py`)
- `gates_fence()` (function, `tools/test_durable_job.py`)
- `gates_lifecycle()` (function, `tools/test_durable_job.py`)
- `gates_classes()` (function, `tools/test_durable_job.py`)
- `gates_cancel()` (function, `tools/test_durable_job.py`)
- `gates_results()` (function, `tools/test_durable_job.py`)
- `gates_durable()` (function, `tools/test_durable_job.py`)
- `gates_procident()` (function, `tools/test_durable_job.py`)
- `cli(db: Path, *args)` (function, `tools/test_durable_job.py`)
- `gates_cli()` (function, `tools/test_durable_job.py`)
- `drill(name: str, switch: str, probe)` (function, `tools/test_durable_job.py`)
- `main()` (function, `tools/test_durable_job.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `sqlite3`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
