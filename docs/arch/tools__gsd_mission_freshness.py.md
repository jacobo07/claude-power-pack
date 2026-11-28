# Architecture Spec -- `tools/gsd_mission_freshness.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> gsd_mission_freshness — refuse to arm an autonomous run against a stale mission.

**Files:** 1  ·  **LOC:** 143  ·  **Public symbols:** 6

### Public interface
- `Verdict` (class, `tools/gsd_mission_freshness.py`)
- `normalise_term(term: str)` (function, `tools/gsd_mission_freshness.py`)
- `parse_terms(raw)` (function, `tools/gsd_mission_freshness.py`)
- `vocabulary(text: str)` (function, `tools/gsd_mission_freshness.py`)
- `check(project_dir, mission_terms)` (function, `tools/gsd_mission_freshness.py`)
- `main(argv=None)` (function, `tools/gsd_mission_freshness.py`)

### Dependencies
`__future__`, `argparse`, `json`, `re`, `sys`, `dataclasses`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
