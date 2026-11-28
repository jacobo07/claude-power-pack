# PRD (Tier 1 -- Standard Task) -- `tools/test_verdict_contract.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-VERDICT-* gates: one verdict contract between tools/route_admission.py (what it can emit) and

**Files:** 1  ·  **LOC:** 153  ·  **Public symbols:** 7

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_verdict_contract.py`)
- `write(name: str, obj)` (function, `tools/test_verdict_contract.py`)
- `route(calls: int)` (function, `tools/test_verdict_contract.py`)
- `verdict_of(calls: int)` (function, `tools/test_verdict_contract.py`)
- `runner(argv, cwd)` (function, `tools/test_verdict_contract.py`)
- `mission(mid: str)` (function, `tools/test_verdict_contract.py`)
- `with_verdict(mid: str, verdict: str)` (function, `tools/test_verdict_contract.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `sys`, `tempfile`, `pathlib`, `types`, `gsd_mission`, `route_admission`, `envelope_fixture`, `mission_spend`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
