# PRD (Tier 1 -- Standard Task) -- `modules/keos_qwen/goals`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Goal firing: the bounded, metered, unattended leg of KEOS-Qwen.

**Files:** 3  ·  **LOC:** 534  ·  **Public symbols:** 9

### Public interface
- `say(msg: str)` (function, `modules/keos_qwen/goals/fire.py`)
- `utc_now()` (function, `modules/keos_qwen/goals/fire.py`)
- `sha256_text(s: str)` (function, `modules/keos_qwen/goals/fire.py`)
- `sha256_file(p: Path)` (function, `modules/keos_qwen/goals/fire.py`)
- `write_json_atomic(path: Path, payload: dict)` (function, `modules/keos_qwen/goals/fire.py`)
- `load_goal(path: Path)` (function, `modules/keos_qwen/goals/fire.py`)
- `parse_attempt_line(stdout: str, stderr: str)` (function, `modules/keos_qwen/goals/fire.py`)
- `run_attempt(goal: dict, env_identity: dict)` (function, `modules/keos_qwen/goals/fire.py`)
- `main(argv=None)` (function, `modules/keos_qwen/goals/fire.py`)

### Dependencies
`__future__`, `hashlib`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `time`, `datetime`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
