# Constitution -- `modules/host_interop`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `BudgetError(Exception)`
- `KernelOverBudget(Exception)`
- `CompileRefused(Exception)`
- `contract_budget(repo)`
- `effective_budget(repo, codex_home=None)`
- `sha12(body: bytes)`
- `header(kind: str, body_sha12: str)`
- `compile_global(repo, budget=None)`
- `plan(ctx)`
- `rank_of(heading: str)`
- `split_sections(src: bytes)`
- `unmatched_headings(repo)`
- `compile_repo(repo, budget: int)`
- `compile_repo_default(repo, codex_home=None)`
- `check_repo(repo, codex_home=None)`
- `write_repo(repo, codex_home=None)`
- `main(argv=None)`
- `resolve_codex_home(override=None, env=None)`
- `is_secret_name(name: str)`
- `assert_codex_target(codex_home, target)`
- `write_file(codex_home, rel: str, data: bytes)`
- `Context`
- `Action`
- `Rejected`
- `PlanResult`
- `discover_projectors()`
- `run(repo, codex_home, dry_run: bool, extra_projectors=(), extra=None, repair: bool=False)`
- `check(repo, codex_home, extra_projectors=())`
- `rollback(codex_home, dry_run: bool=False)`
- `ApplyResult`
- `sha256_bytes(data: bytes)`
- `new_manifest()`
- `manifest_path(home)`
- `load_manifest(home)`
- `save_manifest(home, manifest: dict)`
- `classify(rel: str, content: bytes, manifest: dict, home, force=())`
- `classify_all(actions, home, manifest, force=())`
- `orphan_drift(actions, home, manifest)`
- `apply_journalled(actions, home, manifest: dict, ts: str, repair: bool=False, force=())`
- `rollback(home, dry_run: bool=False)`
- `validate_block(original: str, body: str)`
- `add_block(original: str, block_id: str, body: str)`
- `remove_block(text: str, block_id: str)`
- `edit_config_block(home, block_id: str, body: str, ts: str)`
- `ParseError(ValueError)`
- `load_inventory(repo)`
- `build_inventory(repo, prior=None)`
- `write_inventory(repo)`
- `parse_frontmatter(raw: bytes)`
- `inspect_skill(skill_dir)`
- `codex_compat_verdict(skill_dir)`
- `declare_codex(repo)`
- `plan(ctx)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
