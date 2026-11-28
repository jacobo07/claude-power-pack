# PRD (Tier 1 -- Standard Task) -- `tools/compound_unattended.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> compound_unattended.py — run /cpp-compound with no human present.

**Files:** 1  ·  **LOC:** 333  ·  **Public symbols:** 7

### Public interface
- `acquire_lock()` (function, `tools/compound_unattended.py`)
- `release_lock()` (function, `tools/compound_unattended.py`)
- `project_key(repo: Path)` (function, `tools/compound_unattended.py`)
- `pending_learnings(repo: Path)` (function, `tools/compound_unattended.py`)
- `candidates(max_projects: int)` (function, `tools/compound_unattended.py`)
- `run_one(repo: str, timeout_s: int, dry_run: bool)` (function, `tools/compound_unattended.py`)
- `main()` (function, `tools/compound_unattended.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `subprocess`, `sys`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
