# Constitution -- `tools/founder_round.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `initialize(repo: Path, state_home: Path | None=None)`
- `start(repo: Path, state_home: Path | None=None)`
- `record(repo: Path, payload: dict, state_home: Path | None=None)`
- `recover(repo: Path, state_home: Path | None=None)`
- `close(repo: Path, outcome: str, proof_ids: list[str], *, blocker: str | None=None, state_home: Path | None=None)`
- `status(repo: Path, state_home: Path | None=None)`
- `kernel_view(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)`
- `context_for(repo: Path, lens: str, state_home: Path | None=None, as_of: datetime | None=None)`
- `assess_business(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)`
- `backlog_view(repo: Path, state_home: Path | None=None, as_of: datetime | None=None)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
