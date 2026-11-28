# Constitution -- `tools/mission_spend.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `projects_root()`
- `encode_cwd(path: str)`
- `mission_dirs(work_dir: str, root: Path)`
- `mission_sessions(rec: dict, ledger: Path | None=None)`
- `processed_tokens(rec: dict, root: Path | None=None, cache: dict | None=None, sessions: tuple[set[str], set[str]] | None=None)`
- `judge(rec: dict, spent: int | None, fp: str | None)`
- `state_dir()`
- `budget_path(sid: str)`
- `session_tokens(transcript: Path, since_iso: str | None=None)`
- `declare(sid: str, target: int, warn: int, stop: int, calls_estimate: int | None=None, context_ceiling: int | None=None, noprogress_calls: int=DEFAULT_NOPROGRESS_CALLS, call_ratio: float=DEFAULT_CALL_RATIO, since_iso: str | None=None, extra: dict | None=None)`
- `find_transcript(sid: str, root: Path | None=None)`
- `recent_floor(project_dir: Path, exclude: str | None=None, sample: int=FLOOR_SAMPLE)`
- `feasibility(sid: str, stop: int, calls_estimate: int | None, cwd: str | None=None, since_iso: str | None=None, root: Path | None=None, growth: int=DEFAULT_GROWTH_PER_CALL, reserve_calls: int=DEFAULT_RESERVE_CALLS)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
