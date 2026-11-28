# Architecture Spec -- `tools/burn_census.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> BAMR P5: deterministic burn census over mission records -- where did tokens go without progress?

**Files:** 1  ·  **LOC:** 112  ·  **Public symbols:** 5

### Public interface
- `reason_class(state, reason)` (function, `tools/burn_census.py`)
- `judge(rec)` (function, `tools/burn_census.py`)
- `census(records)` (function, `tools/burn_census.py`)
- `load_records(state_dir)` (function, `tools/burn_census.py`)
- `main(argv=None)` (function, `tools/burn_census.py`)

### Dependencies
`argparse`, `glob`, `json`, `os`, `re`, `sys`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
