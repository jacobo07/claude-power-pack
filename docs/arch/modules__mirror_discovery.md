# Architecture Spec -- `modules/mirror_discovery`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Mirror pair discovery -- the producer that replaced a hand-written list.

**Files:** 2  ·  **LOC:** 256  ·  **Public symbols:** 6

### Public interface
- `Pair` (class, `modules/mirror_discovery/discovery.py`)
- `Discovery` (class, `modules/mirror_discovery/discovery.py`)
- `repo_bases(repo_root: Path, domain: str)` (function, `modules/mirror_discovery/discovery.py`)
- `repo_sources(repo_root: Path, domain: str, pattern: str)` (function, `modules/mirror_discovery/discovery.py`)
- `resolve_live_root(live_root: Path | None=None)` (function, `modules/mirror_discovery/discovery.py`)
- `discover(repo_root: Path, live_root: Path | None=None)` (function, `modules/mirror_discovery/discovery.py`)

### Dependencies
`discovery`, `__future__`, `os`, `dataclasses`, `pathlib`

### Module type
- package
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
