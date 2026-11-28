# PRD (Tier 1 -- Standard Task) -- `tools/test_gsd_mission_capsule_v2.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MV2-* gates: capsule-v2 wired into tools/gsd_mission.py (spec vault/specs/mission-capsule-rollover.md, T6).

**Files:** 1  ·  **LOC:** 911  ·  **Public symbols:** 22

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `git(root, *args)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `make_repo()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `io(children=CLEAR, transcript=True)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `R` (class, `tools/test_gsd_mission_capsule_v2.py`)
- `stop_run(argv)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `launch_run(argv, cwd)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `mission(mid, *, v2=True, epoch=1, state=None, note=None, **extra)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `host(mid, **row)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `run(sessions, now=NOW, children=CLEAR, transcript=True)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `row_of(rows, mid)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `events(mid)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `wipe()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `halt_run(sessions, now=NOW, children=CLEAR, transcript=True, gsd=GSD_OK, alive=gone, fp=None)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `sealed(key)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `quiet(fn, *a, **k)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `halt_section()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `sup(now, sessions, gsd, children=CLEAR)` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `backoff_section()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `deadline_section()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `note_section()` (function, `tools/test_gsd_mission_capsule_v2.py`)
- `main()` (function, `tools/test_gsd_mission_capsule_v2.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `rollover`, `mission_capsule`, `gsd_mission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
