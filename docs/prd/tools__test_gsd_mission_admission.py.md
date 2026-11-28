# PRD (Tier 1 -- Standard Task) -- `tools/test_gsd_mission_admission.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-ADM-* gates: a compiled work unit launches only through route admission, and the admitted

**Files:** 1  ·  **LOC:** 362  ·  **Public symbols:** 10

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_gsd_mission_admission.py`)
- `refused(fn)` (function, `tools/test_gsd_mission_admission.py`)
- `runner(argv, cwd)` (function, `tools/test_gsd_mission_admission.py`)
- `worker_sid(mid: str)` (function, `tools/test_gsd_mission_admission.py`)
- `write(name: str, obj)` (function, `tools/test_gsd_mission_admission.py`)
- `mission(mid: str, packet: bool=True)` (function, `tools/test_gsd_mission_admission.py`)
- `launch(mid: str)` (function, `tools/test_gsd_mission_admission.py`)
- `admit(mid: str, route_name: str, route=THIN, measure=lambda r: None)` (function, `tools/test_gsd_mission_admission.py`)
- `refused_launch(mid: str)` (function, `tools/test_gsd_mission_admission.py`)
- `main()` (function, `tools/test_gsd_mission_admission.py`)

### Dependencies
`__future__`, `json`, `os`, `sys`, `tempfile`, `pathlib`, `types`, `gsd_mission`, `mission_spend`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
