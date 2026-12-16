# PRD (Tier 2 -- Feature / System Task) -- `modules/durable_job`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> UAEF Certified Durable Job Primitive (W1). See store.py for the contract.

**Files:** 3  ·  **LOC:** 602  ·  **Public symbols:** 15

### Public interface
- `ProcIdent` (class, `modules/durable_job/procident.py`)
- `cmdline_sha256(argv)` (function, `modules/durable_job/procident.py`)
- `identify(pid: int)` (function, `modules/durable_job/procident.py`)
- `same_process(a: ProcIdent | None, b: ProcIdent | None)` (function, `modules/durable_job/procident.py`)
- `is_alive(ident: ProcIdent | None)` (function, `modules/durable_job/procident.py`)
- `popen_group_kwargs()` (function, `modules/durable_job/procident.py`)
- `kill_tree(ident: ProcIdent)` (function, `modules/durable_job/procident.py`)
- `DurableJobError(Exception)` (class, `modules/durable_job/store.py`)
- `IllegalTransition(DurableJobError)` (class, `modules/durable_job/store.py`)
- `StaleFence(DurableJobError)` (class, `modules/durable_job/store.py`)
- `AckOrderError(DurableJobError)` (class, `modules/durable_job/store.py`)
- `job_id_for(mission_id: str, kind: str, idempotency_key: str, input_version: str)` (function, `modules/durable_job/store.py`)
- `default_db_path()` (function, `modules/durable_job/store.py`)
- `retry_allowed(job_class: str, state: str)` (function, `modules/durable_job/store.py`)
- `DurableJobStore` (class, `modules/durable_job/store.py`)

### Dependencies
`store`, `__future__`, `hashlib`, `json`, `os`, `signal`, `subprocess`, `sys`, `dataclasses`, `sqlite3`, `time`, `contextlib`, `pathlib`, `typing`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Problem: _(Owner-defined; fill in during planning.)_
- Objective (observable): _(Owner-defined; fill in during planning.)_
- Non-objectives: _(Owner-defined; fill in during planning.)_
- Users / actors: _(Owner-defined; fill in during planning.)_
- Functional requirements: _(Owner-defined; fill in during planning.)_
- Non-functional requirements: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Architecture Spec: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
