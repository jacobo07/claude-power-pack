# Constitution -- `modules/pp_eval`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `state_dir()`
- `runs_dir()`
- `vault_dir()`
- `git(repo: Path, *args: str, check: bool=True, timeout: int=120)`
- `run(cmd: list[str], cwd: Path, timeout: int, env: dict | None=None)`
- `add_worktree(repo: Path, commit: str, name: str)`
- `drop_worktree(repo: Path, wt: Path)`
- `Lock`
- `utc_now()`
- `is_test(path: str)`
- `test_command(path: str, text: str)`
- `candidates(repo: Path, limit: int=1500)`
- `validate(task: dict)`
- `bank_path()`
- `load_bank()`
- `save_bank(bank: dict)`
- `harvest(repos: list[Path], max_new: int=20, limit: int=1500, log=print)`
- `config()`
- `layer_files(layer: str)`
- `fingerprint(layer: str)`
- `quota_block(cfg: dict, now: float)`
- `owner_active(cfg: dict, now: float)`
- `free_ram_gb()`
- `ram_block(cfg: dict)`
- `plan(cfg: dict, rows: list[dict], tasks: dict, evaluated: dict, fps: dict, weekday: int)`
- `run_night(dry_run: bool=False, now: float | None=None, weekday: int | None=None, log=print)`
- `write_report()`
- `claude_cmd()`
- `context_files()`
- `arm_args(layer: str, arm: str)`
- `build_cmd(layer: str, arm: str, prompt: str)`
- `prompt_for(task: dict)`
- `child_env()`
- `parse_stream(text: str, task: dict, bank_marker: str)`
- `quota_hit(ev: dict, rc)`
- `void_reasons(layer: str, arm: str, ev: dict, rc)`
- `grade(wt: Path, task: dict)`
- `session(cmd: list[str], cwd: Path, timeout: int, env: dict)`
- `one_run(task: dict, layer: str, arm: str, rep: int, bank_marker: str)`
- `discriminating(rows: list[dict])`
- `pairs(rows: list[dict], layer: str, fp: str)`
- `judge(rows: list[dict], layer: str, fp: str)`
- `secondary(p: dict)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
