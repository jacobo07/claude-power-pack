# Constitution -- `tools/host_interop_probe.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ModelReachingRefused(ValueError)`
- `tokenise_paths(text: str)`
- `redact_excerpt(text: str, limit: int=EXCERPT_LIMIT)`
- `snapshot_codex_home(home: str)`
- `diff_snapshots(a: dict, b: dict)`
- `config_class_changes(diff: dict)`
- `volatile_class_changes(diff: dict)`
- `refuse_model_reaching(argv: list[str], codex_home: str | None, probe_root: str | None)`
- `resolve_codex()`
- `scrubbed_env(codex_home: str)`
- `run_codex(argv: list[str], codex_home: str, timeout: float=DEFAULT_TIMEOUT_S, *, probe_root: str | None=None, codex_path: str | None=None)`
- `discriminate(positive: dict, negative, matcher, control: dict | None=None)`
- `Ctx`
- `make_row(row_id: str, contract: str, question: str, arms: list[dict], verdict: str, reason: str, data: dict | None=None)`
- `row_mcp_config(ctx: Ctx)`
- `parse_subcommands(text: str)`
- `parse_features(text: str)`
- `feature_state(arm: dict, name: str)`
- `toml_shape(text: str)`
- `row_version(ctx: Ctx)`
- `row_help_tree(ctx: Ctx)`
- `row_features(ctx: Ctx)`
- `row_features_override(ctx: Ctx)`
- `row_config_override(ctx: Ctx)`
- `parse_mcp_names(text: str)`
- `row_mcp_real_home(ctx: Ctx)`
- `row_mcp_add_shape(ctx: Ctx)`
- `row_plugin_help(ctx: Ctx)`
- `row_doctor_sandbox(ctx: Ctx)`
- `collect_methods(node, out: set)`
- `row_appserver_schema(ctx: Ctx)`
- `frontmatter_keys(text: str)`
- `row_skill_format_shipped(ctx: Ctx)`
- `run_python(name: str, label_argv: list[str], cmd: list[str], cwd: str, sandbox_root: str)`
- `row_skill_validate(ctx: Ctx)`
- `row_plugin_manifest(ctx: Ctx)`
- `scan_literals(path: str, literals, chunk: int=SCAN_CHUNK_BYTES, max_offsets: int=3)`
- `evaluate_controls(res: dict, present: str, absent: str)`
- `row_binary_literals(ctx: Ctx)`
- `key_paths(node, prefix: str='', depth: int=0, out: set | None=None)`
- `read_rollout(path: str, state: dict)`
- `new_rollout_state()`
- `rollout_values_clean(data: dict)`
- `row_rollout_tokens(ctx: Ctx)`
- `type_error_matcher(arm: dict)`
- `make_key_row(ctx: Ctx, key: str)`
- `all_row_ids()`
- `write_report(rows: list[dict], path: str, *, meta: dict | None=None)`
- `run_probe(only_rows: set[str] | None, out_path: str, sandbox_root: str)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
