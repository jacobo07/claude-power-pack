# Constitution -- `modules/sdd_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `build_directive(prompt: str, cwd: str | Path | None=None, auto_generate: bool | None=None)`
- `PRDSection`
- `PRD`
- `generate_prd(description: str)`
- `render_prd(prd: PRD)`
- `main(argv: list[str] | None=None)`
- `GateDecision`
- `slugify(text: str, max_len: int=_MAX_SLUG_LEN)`
- `resolve_spec_dir(cwd: Path)`
- `spec_path_for(task: str, cwd: Path, tier: int)`
- `evaluate(task_description: str, cwd: Path | str | None=None)`
- `generate_spec(task_description: str, cwd: Path | str | None=None, tier: int | None=None, overwrite: bool=False)`
- `enforce(task_description: str, cwd: Path | str | None=None, auto_generate: bool=True)`
- `RepoProfile`
- `ScaffoldResult`
- `DriftReport`
- `profile_repo(cwd: Path | str | None=None)`
- `is_scaffolded(cwd: Path | str | None=None)`
- `scaffold(cwd: Path | str | None=None, dry_run: bool=False)`
- `check_drift(cwd: Path | str | None=None, spec_path: Path | str | None=None)`
- `SpecBinding`
- `tokenize(text: str)`
- `parse_front_matter(text: str)`
- `read_covers(spec_path: Path)`
- `read_tier(spec_path: Path)`
- `entry_matches(entry: str, task_tokens: set[str])`
- `iter_candidates(cwd: Path, globs: tuple[str, ...]=SPEC_GLOBS)`
- `find_bound_spec(task_description: str, cwd: Path | str | None=None, globs: tuple[str, ...]=SPEC_GLOBS)`
- `infer_covers(task_description: str, top_n: int=6)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
