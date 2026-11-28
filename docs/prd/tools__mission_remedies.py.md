# PRD (Tier 1 -- Standard Task) -- `tools/mission_remedies.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Mission self-heal remedies (spec vault/specs/mission-self-heal.md).

**Files:** 1  ·  **LOC:** 192  ·  **Public symbols:** 5

### Public interface
- `enabled()` (function, `tools/mission_remedies.py`)
- `phantom_dirty(git, cwd: str, cwd_head: str, work_dir_head: str)` (function, `tools/mission_remedies.py`)
- `trust_roots()` (function, `tools/mission_remedies.py`)
- `preflight(rec: dict, ledger=None, notifier=None)` (function, `tools/mission_remedies.py`)
- `notify_incident(mid: str, key: str, why: str, ledger=None, notifier=None)` (function, `tools/mission_remedies.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_long_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
