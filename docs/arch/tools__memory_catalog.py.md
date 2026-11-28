# Architecture Spec -- `tools/memory_catalog.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Catalog every memory file that has no pointer in its project's MEMORY.md.

**Files:** 1  ·  **LOC:** 98  ·  **Public symbols:** 4

### Public interface
- `describe(path: Path)` (function, `tools/memory_catalog.py`)
- `unindexed(mem: Path)` (function, `tools/memory_catalog.py`)
- `apply_one(mem: Path, files: list)` (function, `tools/memory_catalog.py`)
- `main(argv=None)` (function, `tools/memory_catalog.py`)

### Dependencies
`__future__`, `re`, `sys`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
