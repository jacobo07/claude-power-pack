# PRD (Tier 1 -- Standard Task) -- `tools/host_installer_gate_kit.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Shared helpers for the V-HI-* installer gates (plan 02-01; later plans reuse, never rename).

**Files:** 1  ·  **LOC:** 223  ·  **Public symbols:** 16

### Public interface
- `MutantNotApplicable(AssertionError)` (class, `tools/host_installer_gate_kit.py`)
- `ok(gate: str, evidence: str)` (function, `tools/host_installer_gate_kit.py`)
- `fail(gate: str, diagnostic: str)` (function, `tools/host_installer_gate_kit.py`)
- `unmeasured(gate: str, why: str)` (function, `tools/host_installer_gate_kit.py`)
- `check(gate: str, cond: bool, evidence: str, diagnostic: str)` (function, `tools/host_installer_gate_kit.py`)
- `make_temp_dir(prefix: str='hi-')` (function, `tools/host_installer_gate_kit.py`)
- `make_temp_home()` (function, `tools/host_installer_gate_kit.py`)
- `sanitized_path(without=('claude',))` (function, `tools/host_installer_gate_kit.py`)
- `run_proc(cmd, env, cwd, timeout: float=120.0)` (function, `tools/host_installer_gate_kit.py`)
- `run_cli(args, env_overrides=None, path=None, home=None, script=None, cwd=None, timeout: float=120.0)` (function, `tools/host_installer_gate_kit.py`)
- `home_precondition(home: Path)` (function, `tools/host_installer_gate_kit.py`)
- `run_child_code(code: str, cwd: Path, home: Path, timeout: float=120.0)` (function, `tools/host_installer_gate_kit.py`)
- `tree_snapshot(root)` (function, `tools/host_installer_gate_kit.py`)
- `snapshot(home)` (function, `tools/host_installer_gate_kit.py`)
- `apply_mutation(base: Path, rel: str, old: str, new: str)` (function, `tools/host_installer_gate_kit.py`)
- `make_temp_repo(mutate=None)` (function, `tools/host_installer_gate_kit.py`)

### Dependencies
`__future__`, `atexit`, `hashlib`, `importlib`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `collections`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
