# Constitution -- `tools/rollover_replay.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `is_commit_command(command: str)`
- `read_ledger(path: Path)`
- `session_trace(transcript: Path)`
- `boundaries(trace: dict)`
- `fresh_cost(ledger_path: Optional[Path]=None, find: Optional[Callable]=None, min_samples: int=MIN_SAMPLES, before: Optional[float]=None)`
- `price_at(model: str, ts: Optional[float])`
- `capsule_chars_before(rows: list[dict], ts: float)`
- `capsule_chain(rows: list[dict], root: str)`
- `Prior`
- `prior_from_index(db: Optional[Path]=None)`
- `judge(b: dict, capsule_chars: Optional[int], prior: dict, rehydration: list[float], min_samples: int=MIN_SAMPLES)`
- `exposure(b: dict, total_calls: int, j: dict, rehydration: list[float])`
- `replay(session_id: str, ledger_path: Optional[Path]=None, find: Optional[Callable]=None, sessions: Optional[list]=None, min_samples: int=MIN_SAMPLES)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
