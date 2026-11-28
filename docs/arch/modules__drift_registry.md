# Architecture Spec -- `modules/drift_registry`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Drift registry -- what this estate detects about drift, read off disk.

**Files:** 2  ·  **LOC:** 341  ·  **Public symbols:** 5

### Public interface
- `Detector` (class, `modules/drift_registry/registry.py`)
- `FamilyTerm` (class, `modules/drift_registry/registry.py`)
- `scan(root: Path=PP_ROOT)` (function, `modules/drift_registry/registry.py`)
- `render(rep: dict, curated: list | None=None, show_singletons: bool=False)` (function, `modules/drift_registry/registry.py`)
- `main(argv: list | None=None)` (function, `modules/drift_registry/registry.py`)

### Dependencies
`registry`, `__future__`, `argparse`, `json`, `re`, `sys`, `collections`, `dataclasses`, `pathlib`

### Module type
- package
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
