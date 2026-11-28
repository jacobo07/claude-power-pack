# PRD (Tier 1 -- Standard Task) -- `tools/test_spawn_outcomes.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-SPOUT-* gates: a requested spawn is not an executed one (plan s12 commit 4, audit G4).

**Files:** 1  ·  **LOC:** 201  ·  **Public symbols:** 8

### Public interface
- `ok(gate, cond, ev)` (function, `tools/test_spawn_outcomes.py`)
- `iso(h)` (function, `tools/test_spawn_outcomes.py`)
- `asst(mid, h, spawns=())` (function, `tools/test_spawn_outcomes.py`)
- `human(pid, h)` (function, `tools/test_spawn_outcomes.py`)
- `result(tuid, h, text, is_error, pid='P1', as_list=False)` (function, `tools/test_spawn_outcomes.py`)
- `subagent(proj: Path, tuid: str, mid: str, h: float)` (function, `tools/test_spawn_outcomes.py`)
- `outcomes(con)` (function, `tools/test_spawn_outcomes.py`)
- `main()` (function, `tools/test_spawn_outcomes.py`)

### Dependencies
`__future__`, `json`, `sqlite3`, `sys`, `tempfile`, `datetime`, `pathlib`, `fanout_ledger`, `usage_index`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
