# PRD (Tier 1 -- Standard Task) -- `tools/founder_round.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Founder OS v0: repo-scoped evidence journal for owner-directed business rounds.

**Files:** 1  ·  **LOC:** 577  ·  **Public symbols:** 11

### Public interface
- `initialize(repo: Path, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `start(repo: Path, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `record(repo: Path, payload: dict, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `recover(repo: Path, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `close(repo: Path, outcome: str, proof_ids: list[str], *, blocker: str | None=None, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `status(repo: Path, state_home: Path | None=None)` (function, `tools/founder_round.py`)
- `kernel_view(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)` (function, `tools/founder_round.py`)
- `context_for(repo: Path, lens: str, state_home: Path | None=None, as_of: datetime | None=None)` (function, `tools/founder_round.py`)
- `assess_business(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)` (function, `tools/founder_round.py`)
- `backlog_view(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)` (function, `tools/founder_round.py`)
- `main(argv: list[str] | None=None)` (function, `tools/founder_round.py`)

### Dependencies
`__future__`, `argparse`, `contextlib`, `datetime`, `hashlib`, `json`, `math`, `os`, `pathlib`, `re`, `sys`, `time`, `uuid`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
