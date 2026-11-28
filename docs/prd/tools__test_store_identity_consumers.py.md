# PRD (Tier 1 -- Standard Task) -- `tools/test_store_identity_consumers.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-SIC-* gates: every ACCOUNTING consumer of ~/.claude/projects reads a store once (plan s14 S1).

**Files:** 1  ·  **LOC:** 201  ·  **Public symbols:** 8

### Public interface
- `ok(gate, cond, ev)` (function, `tools/test_store_identity_consumers.py`)
- `line(mid, mins_ago, sess)` (function, `tools/test_store_identity_consumers.py`)
- `junction(link: Path, target: Path)` (function, `tools/test_store_identity_consumers.py`)
- `build(proj: Path, name: str, sess: str)` (function, `tools/test_store_identity_consumers.py`)
- `store(root: Path, alias: bool)` (function, `tools/test_store_identity_consumers.py`)
- `measure(proj: Path)` (function, `tools/test_store_identity_consumers.py`)
- `usage_index_gates(td: Path, aliased: Path, clean: Path)` (function, `tools/test_store_identity_consumers.py`)
- `main()` (function, `tools/test_store_identity_consumers.py`)

### Dependencies
`__future__`, `json`, `subprocess`, `sys`, `tempfile`, `datetime`, `pathlib`, `types`, `tis_observed`, `budget_monitor`, `sovereign_miner`, `co_12_telemetry`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
