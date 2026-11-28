# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_capsule_faults.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MCF-* gates: capsule-v2 fault matrix + chain audit (spec vault/specs/mission-capsule-rollover.md 11.6, T7).

**Files:** 1  ·  **LOC:** 264  ·  **Public symbols:** 6

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_capsule_faults.py`)
- `quiet(fn, *a, **k)` (function, `tools/test_mission_capsule_faults.py`)
- `certify_successor(mid_capsule_owner: str, key: str, claimant: str)` (function, `tools/test_mission_capsule_faults.py`)
- `audit_cli(mid, sd=STATE)` (function, `tools/test_mission_capsule_faults.py`)
- `boom(*a, **k)` (function, `tools/test_mission_capsule_faults.py`)
- `main()` (function, `tools/test_mission_capsule_faults.py`)

### Dependencies
`__future__`, `contextlib`, `io`, `json`, `shutil`, `sys`, `pathlib`, `test_gsd_mission_capsule_v2`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
