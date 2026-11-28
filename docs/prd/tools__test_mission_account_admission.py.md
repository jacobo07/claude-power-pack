# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_account_admission.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-BAMR-ADMIT gates: every model-spending mission launch passes the account governor (BAMR P3, 2026-11-20).

**Files:** 1  ·  **LOC:** 198  ·  **Public symbols:** 8

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_account_admission.py`)
- `runner(argv, cwd)` (function, `tools/test_mission_account_admission.py`)
- `write(name, obj)` (function, `tools/test_mission_account_admission.py`)
- `quota(seven=None, five=None, age=30.0)` (function, `tools/test_mission_account_admission.py`)
- `mission(mid)` (function, `tools/test_mission_account_admission.py`)
- `launch(mid)` (function, `tools/test_mission_account_admission.py`)
- `events(name, mid=None)` (function, `tools/test_mission_account_admission.py`)
- `main()` (function, `tools/test_mission_account_admission.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `sys`, `tempfile`, `time`, `pathlib`, `types`, `gsd_mission`, `gsd_epoch`, `gsd_long_run`, `account_governor`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
