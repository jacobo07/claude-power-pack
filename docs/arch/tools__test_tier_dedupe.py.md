# Architecture Spec -- `tools/test_tier_dedupe.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-TD-* gate: tier-note dedupe (T3-CT W5c, modules/gsd_x/cli.py::advisory + _last_tier_on_record).

**Files:** 1  ·  **LOC:** 106  ·  **Public symbols:** 7

### Public interface
- `check(name, ok, detail='')` (function, `tools/test_tier_dedupe.py`)
- `transcript(rows, pad=0)` (function, `tools/test_tier_dedupe.py`)
- `att(text)` (function, `tools/test_tier_dedupe.py`)
- `quoted(text)` (function, `tools/test_tier_dedupe.py`)
- `pl(tp)` (function, `tools/test_tier_dedupe.py`)
- `short(s)` (function, `tools/test_tier_dedupe.py`)
- `main()` (function, `tools/test_tier_dedupe.py`)

### Dependencies
`json`, `os`, `sys`, `tempfile`, `uuid`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
