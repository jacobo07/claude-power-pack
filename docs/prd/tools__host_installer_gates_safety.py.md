# PRD (Tier 1 -- Standard Task) -- `tools/host_installer_gates_safety.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-HI-* safety gates for plan 02-04: ownership manifest, idempotence, drift, rollback, atomic apply,

**Files:** 1  ·  **LOC:** 609  ·  **Public symbols:** 21

### Public interface
- `tracer_skill()` (function, `tools/host_installer_gates_safety.py`)
- `base_repo()` (function, `tools/host_installer_gates_safety.py`)
- `new_env(repo=None)` (function, `tools/host_installer_gates_safety.py`)
- `cli(env, *flags, repo=None)` (function, `tools/host_installer_gates_safety.py`)
- `tree(ch)` (function, `tools/host_installer_gates_safety.py`)
- `digest(t: dict)` (function, `tools/host_installer_gates_safety.py`)
- `mtimes(ch)` (function, `tools/host_installer_gates_safety.py`)
- `manifest(ch)` (function, `tools/host_installer_gates_safety.py`)
- `mutant_repo(g: str, label: str, fname: str, old: str, new: str)` (function, `tools/host_installer_gates_safety.py`)
- `child(repo, ch, home, body: str)` (function, `tools/host_installer_gates_safety.py`)
- `writes_under(recs, ch)` (function, `tools/host_installer_gates_safety.py`)
- `gate_manifest()` (function, `tools/host_installer_gates_safety.py`)
- `gate_idempotent()` (function, `tools/host_installer_gates_safety.py`)
- `gate_rollback()` (function, `tools/host_installer_gates_safety.py`)
- `gate_drift()` (function, `tools/host_installer_gates_safety.py`)
- `gate_atomic()` (function, `tools/host_installer_gates_safety.py`)
- `gate_configblock()` (function, `tools/host_installer_gates_safety.py`)
- `gate_authguard()` (function, `tools/host_installer_gates_safety.py`)
- `gate_noclaudewrite()` (function, `tools/host_installer_gates_safety.py`)
- `gate_subset()` (function, `tools/host_installer_gates_safety.py`)
- `gate_ps1()` (function, `tools/host_installer_gates_safety.py`)

### Dependencies
`__future__`, `hashlib`, `json`, `os`, `shutil`, `sys`, `tomllib`, `pathlib`, `host_installer_gate_kit`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
