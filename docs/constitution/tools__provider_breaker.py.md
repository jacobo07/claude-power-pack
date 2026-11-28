# Constitution -- `tools/provider_breaker.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `identical_run(run: list[dict])`
- `tool_failure(rows: list[dict])`
- `effect_unconfirmed(rows: list[dict])`
- `enabled()`
- `classify(text: str | None)`
- `worker_outcome(session_id: str, find=None)`
- `mission_workers(mission_id: str)`
- `last_clear(mission_id: str)`
- `credentials_state(home=None)`
- `credentials_expired(cred: dict, now: float)`
- `auth_released(evidence_at: float, cred: dict, now: float)`
- `decide(mission_id: str, owner_sid: str, now: float, *, workers=None, outcome=worker_outcome, cleared_at=None, credentials=None, trace=None)`
- `hold_for(rec: dict, now: float, cleared_at=None)`
- `lineage_hold(rec: dict, now: float, load=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
