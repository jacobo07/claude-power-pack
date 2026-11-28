# PRD (Tier 1 -- Standard Task) -- `tools/provider_breaker.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Provider circuit breaker for mission workers: incapacity pauses a mission, it never churns it.

**Files:** 1  ·  **LOC:** 503  ·  **Public symbols:** 14

### Public interface
- `identical_run(run: list[dict])` (function, `tools/provider_breaker.py`)
- `tool_failure(rows: list[dict])` (function, `tools/provider_breaker.py`)
- `effect_unconfirmed(rows: list[dict])` (function, `tools/provider_breaker.py`)
- `enabled()` (function, `tools/provider_breaker.py`)
- `classify(text: str | None)` (function, `tools/provider_breaker.py`)
- `worker_outcome(session_id: str, find=None)` (function, `tools/provider_breaker.py`)
- `mission_workers(mission_id: str)` (function, `tools/provider_breaker.py`)
- `last_clear(mission_id: str)` (function, `tools/provider_breaker.py`)
- `credentials_state(home=None)` (function, `tools/provider_breaker.py`)
- `credentials_expired(cred: dict, now: float)` (function, `tools/provider_breaker.py`)
- `auth_released(evidence_at: float, cred: dict, now: float)` (function, `tools/provider_breaker.py`)
- `decide(mission_id: str, owner_sid: str, now: float, *, workers=None, outcome=worker_outcome, cleared_at=None, credentials=None, trace=None)` (function, `tools/provider_breaker.py`)
- `hold_for(rec: dict, now: float, cleared_at=None)` (function, `tools/provider_breaker.py`)
- `lineage_hold(rec: dict, now: float, load=None)` (function, `tools/provider_breaker.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `sys`, `time`, `pathlib`, `gsd_long_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
