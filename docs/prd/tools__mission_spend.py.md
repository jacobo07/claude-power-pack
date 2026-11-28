# PRD (Tier 1 -- Standard Task) -- `tools/mission_spend.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Mission cost circuit breaker (TOK-18 gen 2 D1).

**Files:** 1  ·  **LOC:** 385  ·  **Public symbols:** 13

### Public interface
- `projects_root()` (function, `tools/mission_spend.py`)
- `encode_cwd(path: str)` (function, `tools/mission_spend.py`)
- `mission_dirs(work_dir: str, root: Path)` (function, `tools/mission_spend.py`)
- `mission_sessions(rec: dict, ledger: Path | None=None)` (function, `tools/mission_spend.py`)
- `processed_tokens(rec: dict, root: Path | None=None, cache: dict | None=None, sessions: tuple[set[str], set[str]] | None=None)` (function, `tools/mission_spend.py`)
- `judge(rec: dict, spent: int | None, fp: str | None)` (function, `tools/mission_spend.py`)
- `state_dir()` (function, `tools/mission_spend.py`)
- `budget_path(sid: str)` (function, `tools/mission_spend.py`)
- `session_tokens(transcript: Path, since_iso: str | None=None)` (function, `tools/mission_spend.py`)
- `declare(sid: str, target: int, warn: int, stop: int, calls_estimate: int | None=None, context_ceiling: int | None=None, noprogress_calls: int=DEFAULT_NOPROGRESS_CALLS, call_ratio: float=DEFAULT_CALL_RATIO, since_iso: str | None=None, extra: dict | None=None)` (function, `tools/mission_spend.py`)
- `find_transcript(sid: str, root: Path | None=None)` (function, `tools/mission_spend.py`)
- `recent_floor(project_dir: Path, exclude: str | None=None, sample: int=FLOOR_SAMPLE)` (function, `tools/mission_spend.py`)
- `feasibility(sid: str, stop: int, calls_estimate: int | None, cwd: str | None=None, since_iso: str | None=None, root: Path | None=None, growth: int=DEFAULT_GROWTH_PER_CALL, reserve_calls: int=DEFAULT_RESERVE_CALLS)` (function, `tools/mission_spend.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
