# PRD (Tier 1 -- Standard Task) -- `modules/sdd_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> SDD-OS runtime -- BL-SDD-OS-001 (build-everything BLOQUE A).

**Files:** 6  ·  **LOC:** 1369  ·  **Public symbols:** 29

### Public interface
- `build_directive(prompt: str, cwd: str | Path | None=None, auto_generate: bool | None=None)` (function, `modules/sdd_os/activation.py`)
- `PRDSection` (class, `modules/sdd_os/prd_generator.py`)
- `PRD` (class, `modules/sdd_os/prd_generator.py`)
- `generate_prd(description: str)` (function, `modules/sdd_os/prd_generator.py`)
- `render_prd(prd: PRD)` (function, `modules/sdd_os/prd_generator.py`)
- `main(argv: list[str] | None=None)` (function, `modules/sdd_os/prd_generator.py`)
- `GateDecision` (class, `modules/sdd_os/pre_exec_gate.py`)
- `slugify(text: str, max_len: int=_MAX_SLUG_LEN)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `resolve_spec_dir(cwd: Path)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `spec_path_for(task: str, cwd: Path, tier: int)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `evaluate(task_description: str, cwd: Path | str | None=None)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `generate_spec(task_description: str, cwd: Path | str | None=None, tier: int | None=None, overwrite: bool=False)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `enforce(task_description: str, cwd: Path | str | None=None, auto_generate: bool=True)` (function, `modules/sdd_os/pre_exec_gate.py`)
- `RepoProfile` (class, `modules/sdd_os/scaffold.py`)
- `ScaffoldResult` (class, `modules/sdd_os/scaffold.py`)
- `DriftReport` (class, `modules/sdd_os/scaffold.py`)
- `profile_repo(cwd: Path | str | None=None)` (function, `modules/sdd_os/scaffold.py`)
- `is_scaffolded(cwd: Path | str | None=None)` (function, `modules/sdd_os/scaffold.py`)
- `scaffold(cwd: Path | str | None=None, dry_run: bool=False)` (function, `modules/sdd_os/scaffold.py`)
- `check_drift(cwd: Path | str | None=None, spec_path: Path | str | None=None)` (function, `modules/sdd_os/scaffold.py`)
- `SpecBinding` (class, `modules/sdd_os/spec_binding.py`)
- `tokenize(text: str)` (function, `modules/sdd_os/spec_binding.py`)
- `parse_front_matter(text: str)` (function, `modules/sdd_os/spec_binding.py`)
- `read_covers(spec_path: Path)` (function, `modules/sdd_os/spec_binding.py`)
- `read_tier(spec_path: Path)` (function, `modules/sdd_os/spec_binding.py`)
- `entry_matches(entry: str, task_tokens: set[str])` (function, `modules/sdd_os/spec_binding.py`)
- `iter_candidates(cwd: Path, globs: tuple[str, ...]=SPEC_GLOBS)` (function, `modules/sdd_os/spec_binding.py`)
- `find_bound_spec(task_description: str, cwd: Path | str | None=None, globs: tuple[str, ...]=SPEC_GLOBS)` (function, `modules/sdd_os/spec_binding.py`)
- `infer_covers(task_description: str, top_n: int=6)` (function, `modules/sdd_os/spec_binding.py`)

### Dependencies
`prd_generator`, `__future__`, `hashlib`, `sys`, `pathlib`, `dataclasses`, `re`, `datetime`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
