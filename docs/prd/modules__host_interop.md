# PRD (Tier 2 -- Feature / System Task) -- `modules/host_interop`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> host_interop: Codex-side installer pieces for Claude Power Pack (CODEX_HOME projection, guards, projectors).

**Files:** 6  ·  **LOC:** 1274  ·  **Public symbols:** 54

### Public interface
- `BudgetError(Exception)` (class, `modules/host_interop/agents_md.py`)
- `KernelOverBudget(Exception)` (class, `modules/host_interop/agents_md.py`)
- `CompileRefused(Exception)` (class, `modules/host_interop/agents_md.py`)
- `contract_budget(repo)` (function, `modules/host_interop/agents_md.py`)
- `effective_budget(repo, codex_home=None)` (function, `modules/host_interop/agents_md.py`)
- `sha12(body: bytes)` (function, `modules/host_interop/agents_md.py`)
- `header(kind: str, body_sha12: str)` (function, `modules/host_interop/agents_md.py`)
- `compile_global(repo, budget=None)` (function, `modules/host_interop/agents_md.py`)
- `plan(ctx)` (function, `modules/host_interop/agents_md.py`)
- `rank_of(heading: str)` (function, `modules/host_interop/agents_md.py`)
- `split_sections(src: bytes)` (function, `modules/host_interop/agents_md.py`)
- `unmatched_headings(repo)` (function, `modules/host_interop/agents_md.py`)
- `compile_repo(repo, budget: int)` (function, `modules/host_interop/agents_md.py`)
- `compile_repo_default(repo, codex_home=None)` (function, `modules/host_interop/agents_md.py`)
- `check_repo(repo, codex_home=None)` (function, `modules/host_interop/agents_md.py`)
- `write_repo(repo, codex_home=None)` (function, `modules/host_interop/agents_md.py`)
- `main(argv=None)` (function, `modules/host_interop/agents_md.py`)
- `resolve_codex_home(override=None, env=None)` (function, `modules/host_interop/codex_home.py`)
- `is_secret_name(name: str)` (function, `modules/host_interop/codex_home.py`)
- `assert_codex_target(codex_home, target)` (function, `modules/host_interop/codex_home.py`)
- `write_file(codex_home, rel: str, data: bytes)` (function, `modules/host_interop/codex_home.py`)
- `Context` (class, `modules/host_interop/codex_installer.py`)
- `Action` (class, `modules/host_interop/codex_installer.py`)
- `Rejected` (class, `modules/host_interop/codex_installer.py`)
- `PlanResult` (class, `modules/host_interop/codex_installer.py`)
- `discover_projectors()` (function, `modules/host_interop/codex_installer.py`)
- `run(repo, codex_home, dry_run: bool, extra_projectors=(), extra=None, repair: bool=False)` (function, `modules/host_interop/codex_installer.py`)
- `check(repo, codex_home, extra_projectors=())` (function, `modules/host_interop/codex_installer.py`)
- `rollback(codex_home, dry_run: bool=False)` (function, `modules/host_interop/codex_installer.py`)
- `ApplyResult` (class, `modules/host_interop/manifest.py`)
- `sha256_bytes(data: bytes)` (function, `modules/host_interop/manifest.py`)
- `new_manifest()` (function, `modules/host_interop/manifest.py`)
- `manifest_path(home)` (function, `modules/host_interop/manifest.py`)
- `load_manifest(home)` (function, `modules/host_interop/manifest.py`)
- `save_manifest(home, manifest: dict)` (function, `modules/host_interop/manifest.py`)
- `classify(rel: str, content: bytes, manifest: dict, home, force=())` (function, `modules/host_interop/manifest.py`)
- `classify_all(actions, home, manifest, force=())` (function, `modules/host_interop/manifest.py`)
- `orphan_drift(actions, home, manifest)` (function, `modules/host_interop/manifest.py`)
- `apply_journalled(actions, home, manifest: dict, ts: str, repair: bool=False, force=())` (function, `modules/host_interop/manifest.py`)
- `rollback(home, dry_run: bool=False)` (function, `modules/host_interop/manifest.py`)
- `validate_block(original: str, body: str)` (function, `modules/host_interop/manifest.py`)
- `add_block(original: str, block_id: str, body: str)` (function, `modules/host_interop/manifest.py`)
- `remove_block(text: str, block_id: str)` (function, `modules/host_interop/manifest.py`)
- `edit_config_block(home, block_id: str, body: str, ts: str)` (function, `modules/host_interop/manifest.py`)
- `ParseError(ValueError)` (class, `modules/host_interop/skills.py`)
- `load_inventory(repo)` (function, `modules/host_interop/skills.py`)
- `build_inventory(repo, prior=None)` (function, `modules/host_interop/skills.py`)
- `write_inventory(repo)` (function, `modules/host_interop/skills.py`)
- `parse_frontmatter(raw: bytes)` (function, `modules/host_interop/skills.py`)
- `inspect_skill(skill_dir)` (function, `modules/host_interop/skills.py`)
- `codex_compat_verdict(skill_dir)` (function, `modules/host_interop/skills.py`)
- `declare_codex(repo)` (function, `modules/host_interop/skills.py`)
- `plan(ctx)` (function, `modules/host_interop/skills.py`)
- `main(argv=None)` (function, `modules/host_interop/skills.py`)

### Dependencies
`__future__`, `hashlib`, `re`, `pathlib`, `codex_installer`, `argparse`, `os`, `sys`, `collections`, `importlib`, `pkgutil`, `dataclasses`, `datetime`, `codex_home`, `json`, `shutil`, `tempfile`, `tomllib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Problem: _(Owner-defined; fill in during planning.)_
- Objective (observable): _(Owner-defined; fill in during planning.)_
- Non-objectives: _(Owner-defined; fill in during planning.)_
- Users / actors: _(Owner-defined; fill in during planning.)_
- Functional requirements: _(Owner-defined; fill in during planning.)_
- Non-functional requirements: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Architecture Spec: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
