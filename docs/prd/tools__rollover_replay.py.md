# PRD (Tier 1 -- Standard Task) -- `tools/rollover_replay.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Replay the existing rollover policy on MEASURED inputs (plan ccp-s16). Read-only.

**Files:** 1  ·  **LOC:** 425  ·  **Public symbols:** 14

### Public interface
- `is_commit_command(command: str)` (function, `tools/rollover_replay.py`)
- `read_ledger(path: Path)` (function, `tools/rollover_replay.py`)
- `session_trace(transcript: Path)` (function, `tools/rollover_replay.py`)
- `boundaries(trace: dict)` (function, `tools/rollover_replay.py`)
- `fresh_cost(ledger_path: Optional[Path]=None, find: Optional[Callable]=None, min_samples: int=MIN_SAMPLES, before: Optional[float]=None)` (function, `tools/rollover_replay.py`)
- `price_at(model: str, ts: Optional[float])` (function, `tools/rollover_replay.py`)
- `capsule_chars_before(rows: list[dict], ts: float)` (function, `tools/rollover_replay.py`)
- `capsule_chain(rows: list[dict], root: str)` (function, `tools/rollover_replay.py`)
- `Prior` (class, `tools/rollover_replay.py`)
- `prior_from_index(db: Optional[Path]=None)` (function, `tools/rollover_replay.py`)
- `judge(b: dict, capsule_chars: Optional[int], prior: dict, rehydration: list[float], min_samples: int=MIN_SAMPLES)` (function, `tools/rollover_replay.py`)
- `exposure(b: dict, total_calls: int, j: dict, rehydration: list[float])` (function, `tools/rollover_replay.py`)
- `replay(session_id: str, ledger_path: Optional[Path]=None, find: Optional[Callable]=None, sessions: Optional[list]=None, min_samples: int=MIN_SAMPLES)` (function, `tools/rollover_replay.py`)
- `main(argv=None)` (function, `tools/rollover_replay.py`)

### Dependencies
`__future__`, `argparse`, `json`, `re`, `sqlite3`, `sys`, `datetime`, `pathlib`, `typing`, `rollover`, `tis_observed`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
