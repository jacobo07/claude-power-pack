# PRD (Tier 1 -- Standard Task) -- `tools/self_improve_policy.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> self_improve_policy.py -- the part of the self-improve loop that the loop may improve.

**Files:** 1  ·  **LOC:** 164  ·  **Public symbols:** 7

### Public interface
- `rate(snaps: list, key: str)` (function, `tools/self_improve_policy.py`)
- `trend(today: dict, history: list, key: str)` (function, `tools/self_improve_policy.py`)
- `rank(today: dict, history: list, params: dict, excluded_keys: set, never_kinds: tuple, today_str: str)` (function, `tools/self_improve_policy.py`)
- `agent_prompt(c: dict, rejected_approaches: list, feedback: str='')` (function, `tools/self_improve_policy.py`)
- `tune(params: dict, ledger: dict, today_str: str, bench_days: int)` (function, `tools/self_improve_policy.py`)
- `report(day: str, events: list, ledger: dict, params: dict)` (function, `tools/self_improve_policy.py`)
- `headline(events: list)` (function, `tools/self_improve_policy.py`)

### Dependencies
`__future__`, `datetime`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
