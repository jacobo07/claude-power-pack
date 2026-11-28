# Architecture Spec -- `tools/context_floor_census.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Context floor census: what a session's call-1 floor and each later call's growth are made of.

**Files:** 1  ·  **LOC:** 316  ·  **Public symbols:** 3

### Public interface
- `census(path: Path, chars_per_token: Optional[float]=None)` (function, `tools/context_floor_census.py`)
- `render_markdown(results: list[dict], top: int=15)` (function, `tools/context_floor_census.py`)
- `main(argv=None)` (function, `tools/context_floor_census.py`)

### Dependencies
`__future__`, `argparse`, `json`, `statistics`, `sys`, `pathlib`, `typing`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
