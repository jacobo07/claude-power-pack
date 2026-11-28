# PRD (Tier 1 -- Standard Task) -- `modules/pp_eval`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> PP Self-Eval: standing, automatic measurement of whether Power Pack layers help.

**Files:** 6  ·  **LOC:** 858  ·  **Public symbols:** 43

### Public interface
- `state_dir()` (function, `modules/pp_eval/common.py`)
- `runs_dir()` (function, `modules/pp_eval/common.py`)
- `vault_dir()` (function, `modules/pp_eval/common.py`)
- `git(repo: Path, *args: str, check: bool=True, timeout: int=120)` (function, `modules/pp_eval/common.py`)
- `run(cmd: list[str], cwd: Path, timeout: int, env: dict | None=None)` (function, `modules/pp_eval/common.py`)
- `add_worktree(repo: Path, commit: str, name: str)` (function, `modules/pp_eval/common.py`)
- `drop_worktree(repo: Path, wt: Path)` (function, `modules/pp_eval/common.py`)
- `Lock` (class, `modules/pp_eval/common.py`)
- `utc_now()` (function, `modules/pp_eval/common.py`)
- `is_test(path: str)` (function, `modules/pp_eval/harvest.py`)
- `test_command(path: str, text: str)` (function, `modules/pp_eval/harvest.py`)
- `candidates(repo: Path, limit: int=1500)` (function, `modules/pp_eval/harvest.py`)
- `validate(task: dict)` (function, `modules/pp_eval/harvest.py`)
- `bank_path()` (function, `modules/pp_eval/harvest.py`)
- `load_bank()` (function, `modules/pp_eval/harvest.py`)
- `save_bank(bank: dict)` (function, `modules/pp_eval/harvest.py`)
- `harvest(repos: list[Path], max_new: int=20, limit: int=1500, log=print)` (function, `modules/pp_eval/harvest.py`)
- `config()` (function, `modules/pp_eval/nightly.py`)
- `layer_files(layer: str)` (function, `modules/pp_eval/nightly.py`)
- `fingerprint(layer: str)` (function, `modules/pp_eval/nightly.py`)
- `quota_block(cfg: dict, now: float)` (function, `modules/pp_eval/nightly.py`)
- `owner_active(cfg: dict, now: float)` (function, `modules/pp_eval/nightly.py`)
- `free_ram_gb()` (function, `modules/pp_eval/nightly.py`)
- `ram_block(cfg: dict)` (function, `modules/pp_eval/nightly.py`)
- `plan(cfg: dict, rows: list[dict], tasks: dict, evaluated: dict, fps: dict, weekday: int)` (function, `modules/pp_eval/nightly.py`)
- `run_night(dry_run: bool=False, now: float | None=None, weekday: int | None=None, log=print)` (function, `modules/pp_eval/nightly.py`)
- `write_report()` (function, `modules/pp_eval/nightly.py`)
- `claude_cmd()` (function, `modules/pp_eval/runner.py`)
- `context_files()` (function, `modules/pp_eval/runner.py`)
- `arm_args(layer: str, arm: str)` (function, `modules/pp_eval/runner.py`)
- `build_cmd(layer: str, arm: str, prompt: str)` (function, `modules/pp_eval/runner.py`)
- `prompt_for(task: dict)` (function, `modules/pp_eval/runner.py`)
- `child_env()` (function, `modules/pp_eval/runner.py`)
- `parse_stream(text: str, task: dict, bank_marker: str)` (function, `modules/pp_eval/runner.py`)
- `quota_hit(ev: dict, rc)` (function, `modules/pp_eval/runner.py`)
- `void_reasons(layer: str, arm: str, ev: dict, rc)` (function, `modules/pp_eval/runner.py`)
- `grade(wt: Path, task: dict)` (function, `modules/pp_eval/runner.py`)
- `session(cmd: list[str], cwd: Path, timeout: int, env: dict)` (function, `modules/pp_eval/runner.py`)
- `one_run(task: dict, layer: str, arm: str, rep: int, bank_marker: str)` (function, `modules/pp_eval/runner.py`)
- `discriminating(rows: list[dict])` (function, `modules/pp_eval/verdict.py`)
- `pairs(rows: list[dict], layer: str, fp: str)` (function, `modules/pp_eval/verdict.py`)
- `judge(rows: list[dict], layer: str, fp: str)` (function, `modules/pp_eval/verdict.py`)
- `secondary(p: dict)` (function, `modules/pp_eval/verdict.py`)

### Dependencies
`__future__`, `os`, `shutil`, `subprocess`, `sys`, `time`, `pathlib`, `json`, `re`, `common`, `datetime`, `hashlib`, `harvest`, `collections`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
