# PRD (Tier 1 -- Standard Task) -- `tools/test_async_spawns.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-ASYNC-* gates: an async Agent's tool_result is its LAUNCH ack, never its return.

**Files:** 1  ·  **LOC:** 138  ·  **Public symbols:** 6

### Public interface
- `ok(gate, cond, ev)` (function, `tools/test_async_spawns.py`)
- `iso(h)` (function, `tools/test_async_spawns.py`)
- `asst(mid, h, spawns=(), prompt='same')` (function, `tools/test_async_spawns.py`)
- `result(tuid, h, text, is_error=False)` (function, `tools/test_async_spawns.py`)
- `subagent(proj: Path, tuid: str, hours)` (function, `tools/test_async_spawns.py`)
- `main()` (function, `tools/test_async_spawns.py`)

### Dependencies
`__future__`, `json`, `sys`, `tempfile`, `datetime`, `pathlib`, `estate_shadow`, `fanout_ledger`, `usage_index`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
