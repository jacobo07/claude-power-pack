# Architecture Spec -- `tools/test_rollover_replay.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-RR-* gates for tools/rollover_replay.py (plan ccp-s16). Hermetic: a fixture rollover ledger

**Files:** 1  ·  **LOC:** 171  ·  **Public symbols:** 4

### Public interface
- `ok(gate, cond, ev='')` (function, `tools/test_rollover_replay.py`)
- `call(mid, ctx, tools=(), ts='2026-10-01T12:00:00Z')` (function, `tools/test_rollover_replay.py`)
- `transcript(d: Path, name: str, lines: list[str])` (function, `tools/test_rollover_replay.py`)
- `main()` (function, `tools/test_rollover_replay.py`)

### Dependencies
`__future__`, `json`, `sys`, `tempfile`, `pathlib`, `rollover_replay`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
