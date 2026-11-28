# PRD (Tier 1 -- Standard Task) -- `tools/test_arm_no_launch_milestone.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-ANL-*: `arm --no-launch` runs the GSD milestone check (spec vault/specs/arm-no-launch-milestone.md).

**Files:** 1  ·  **LOC:** 156  ·  **Public symbols:** 8

### Public interface
- `fake_gsd_status(cwd, workstream=None, **_kw)` (function, `tools/test_arm_no_launch_milestone.py`)
- `check(gate, cond, ev='')` (function, `tools/test_arm_no_launch_milestone.py`)
- `repo(name)` (function, `tools/test_arm_no_launch_milestone.py`)
- `phases_file()` (function, `tools/test_arm_no_launch_milestone.py`)
- `preflight_rows(cwd)` (function, `tools/test_arm_no_launch_milestone.py`)
- `open_phases(cwd)` (function, `tools/test_arm_no_launch_milestone.py`)
- `main()` (function, `tools/test_arm_no_launch_milestone.py`)
- `drills()` (function, `tools/test_arm_no_launch_milestone.py`)

### Dependencies
`__future__`, `os`, `re`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `gsd_long_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
