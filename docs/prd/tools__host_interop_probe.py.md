# PRD (Tier 1 -- Standard Task) -- `tools/host_interop_probe.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Codex static contract probe (HOST-INTEROP Phase 1, plan 01-01).

**Files:** 1  ·  **LOC:** 1340  ·  **Public symbols:** 50

### Public interface
- `ModelReachingRefused(ValueError)` (class, `tools/host_interop_probe.py`)
- `tokenise_paths(text: str)` (function, `tools/host_interop_probe.py`)
- `redact_excerpt(text: str, limit: int=EXCERPT_LIMIT)` (function, `tools/host_interop_probe.py`)
- `snapshot_codex_home(home: str)` (function, `tools/host_interop_probe.py`)
- `diff_snapshots(a: dict, b: dict)` (function, `tools/host_interop_probe.py`)
- `config_class_changes(diff: dict)` (function, `tools/host_interop_probe.py`)
- `volatile_class_changes(diff: dict)` (function, `tools/host_interop_probe.py`)
- `refuse_model_reaching(argv: list[str], codex_home: str | None, probe_root: str | None)` (function, `tools/host_interop_probe.py`)
- `resolve_codex()` (function, `tools/host_interop_probe.py`)
- `scrubbed_env(codex_home: str)` (function, `tools/host_interop_probe.py`)
- `run_codex(argv: list[str], codex_home: str, timeout: float=DEFAULT_TIMEOUT_S, *, probe_root: str | None=None, codex_path: str | None=None)` (function, `tools/host_interop_probe.py`)
- `discriminate(positive: dict, negative, matcher, control: dict | None=None)` (function, `tools/host_interop_probe.py`)
- `Ctx` (class, `tools/host_interop_probe.py`)
- `make_row(row_id: str, contract: str, question: str, arms: list[dict], verdict: str, reason: str, data: dict | None=None)` (function, `tools/host_interop_probe.py`)
- `row_mcp_config(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `parse_subcommands(text: str)` (function, `tools/host_interop_probe.py`)
- `parse_features(text: str)` (function, `tools/host_interop_probe.py`)
- `feature_state(arm: dict, name: str)` (function, `tools/host_interop_probe.py`)
- `toml_shape(text: str)` (function, `tools/host_interop_probe.py`)
- `row_version(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_help_tree(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_features(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_features_override(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_config_override(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `parse_mcp_names(text: str)` (function, `tools/host_interop_probe.py`)
- `row_mcp_real_home(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_mcp_add_shape(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_plugin_help(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_doctor_sandbox(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `collect_methods(node, out: set)` (function, `tools/host_interop_probe.py`)
- `row_appserver_schema(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `frontmatter_keys(text: str)` (function, `tools/host_interop_probe.py`)
- `row_skill_format_shipped(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `run_python(name: str, label_argv: list[str], cmd: list[str], cwd: str, sandbox_root: str)` (function, `tools/host_interop_probe.py`)
- `row_skill_validate(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `row_plugin_manifest(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `scan_literals(path: str, literals, chunk: int=SCAN_CHUNK_BYTES, max_offsets: int=3)` (function, `tools/host_interop_probe.py`)
- `evaluate_controls(res: dict, present: str, absent: str)` (function, `tools/host_interop_probe.py`)
- `row_binary_literals(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `key_paths(node, prefix: str='', depth: int=0, out: set | None=None)` (function, `tools/host_interop_probe.py`)
- `read_rollout(path: str, state: dict)` (function, `tools/host_interop_probe.py`)
- `new_rollout_state()` (function, `tools/host_interop_probe.py`)
- `rollout_values_clean(data: dict)` (function, `tools/host_interop_probe.py`)
- `row_rollout_tokens(ctx: Ctx)` (function, `tools/host_interop_probe.py`)
- `type_error_matcher(arm: dict)` (function, `tools/host_interop_probe.py`)
- `make_key_row(ctx: Ctx, key: str)` (function, `tools/host_interop_probe.py`)
- `all_row_ids()` (function, `tools/host_interop_probe.py`)
- `write_report(rows: list[dict], path: str, *, meta: dict | None=None)` (function, `tools/host_interop_probe.py`)
- `run_probe(only_rows: set[str] | None, out_path: str, sandbox_root: str)` (function, `tools/host_interop_probe.py`)
- `main(argv: list[str] | None=None)` (function, `tools/host_interop_probe.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `tempfile`, `time`, `datetime`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
