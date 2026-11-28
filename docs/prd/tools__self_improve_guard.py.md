# PRD (Tier 1 -- Standard Task) -- `tools/self_improve_guard.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> self_improve_guard.py -- the FIXED CORE policy of the autonomous self-improve loop.

**Files:** 1  ·  **LOC:** 339  ·  **Public symbols:** 16

### Public interface
- `killed(state_dir: Path)` (function, `tools/self_improve_guard.py`)
- `sha256_of(path: Path)` (function, `tools/self_improve_guard.py`)
- `integrity(pin_path: Path=PIN_PATH, repo: Path=REPO)` (function, `tools/self_improve_guard.py`)
- `pin(pin_path: Path=PIN_PATH, repo: Path=REPO)` (function, `tools/self_improve_guard.py`)
- `fingerprint(pin_path: Path, repo: Path, watched=WATCHED_OUTSIDE)` (function, `tools/self_improve_guard.py`)
- `tamper(before: dict, after: dict)` (function, `tools/self_improve_guard.py`)
- `free_ram_pct()` (function, `tools/self_improve_guard.py`)
- `ram_refusal(ram_pct: float | None)` (function, `tools/self_improve_guard.py`)
- `admission(spend_refusal: str | None, ram_pct: float | None, claude_state_dir: Path)` (function, `tools/self_improve_guard.py`)
- `path_refusal(path: str, old_text: str | None=None, new_text: str | None=None)` (function, `tools/self_improve_guard.py`)
- `dangerous_refusal(path: str, old_text: str | None, new_text: str | None)` (function, `tools/self_improve_guard.py`)
- `diff_refusal(changes: list)` (function, `tools/self_improve_guard.py`)
- `git_refusal(args: list)` (function, `tools/self_improve_guard.py`)
- `clamp(name: str, value: float)` (function, `tools/self_improve_guard.py`)
- `clamp_params(p: dict)` (function, `tools/self_improve_guard.py`)
- `main(argv=None)` (function, `tools/self_improve_guard.py`)

### Dependencies
`__future__`, `ctypes`, `hashlib`, `os`, `re`, `sys`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
