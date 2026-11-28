# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_authority_receipt.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-AR-* gates for T1 F2/F3 (vault/plans/t1-incident-compiled-certification-20261023.md section 64-70).

**Files:** 1  ·  **LOC:** 181  ·  **Public symbols:** 6

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_authority_receipt.py`)
- `transcript(sid: str, rows: list[dict])` (function, `tools/test_mission_authority_receipt.py`)
- `user(ts: str, content, **kw)` (function, `tools/test_mission_authority_receipt.py`)
- `mission(mid: str, authority: int | None=56 * M)` (function, `tools/test_mission_authority_receipt.py`)
- `refused(fn)` (function, `tools/test_mission_authority_receipt.py`)
- `main()` (function, `tools/test_mission_authority_receipt.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `sys`, `tempfile`, `pathlib`, `gsd_mission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
