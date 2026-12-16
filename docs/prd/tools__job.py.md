# PRD (Tier 1 -- Standard Task) -- `tools/job.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> job.py -- CLI over the Certified Durable Job Primitive (modules/durable_job).

**Files:** 1  ·  **LOC:** 193  ·  **Public symbols:** 10

### Public interface
- `cmd_enqueue(st: DurableJobStore, a)` (function, `tools/job.py`)
- `cmd_status(st, a)` (function, `tools/job.py`)
- `cmd_list(st, a)` (function, `tools/job.py`)
- `cmd_cancel(st, a)` (function, `tools/job.py`)
- `cmd_results(st, a)` (function, `tools/job.py`)
- `cmd_ack(st, a)` (function, `tools/job.py`)
- `cmd_recover(st, a)` (function, `tools/job.py`)
- `cmd_run(st, a)` (function, `tools/job.py`)
- `build_parser()` (function, `tools/job.py`)
- `main(argv=None)` (function, `tools/job.py`)

### Dependencies
`__future__`, `argparse`, `json`, `subprocess`, `sys`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
