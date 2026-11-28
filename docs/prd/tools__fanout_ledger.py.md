# PRD (Tier 1 -- Standard Task) -- `tools/fanout_ledger.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> fanout_ledger.py -- causal fan-out reports over the usage index (C2) + provider quota (C1b).

**Files:** 1  ·  **LOC:** 416  ·  **Public symbols:** 12

### Public interface
- `classify_root(kind, source, entrypoint, title)` (function, `tools/fanout_ledger.py`)
- `project_of(transcript)` (function, `tools/fanout_ledger.py`)
- `workflow_of(agent_type)` (function, `tools/fanout_ledger.py`)
- `spawn_outcome(result_ts, is_error, head, linked: bool)` (function, `tools/fanout_ledger.py`)
- `spawn_rows(con, start: float, end: float)` (function, `tools/fanout_ledger.py`)
- `root_resolver(con)` (function, `tools/fanout_ledger.py`)
- `load_calls(con, start: float, end: float, prices: dict | None=None)` (function, `tools/fanout_ledger.py`)
- `summary(con, start: float, end: float)` (function, `tools/fanout_ledger.py`)
- `top(con, start: float, end: float, n: int=10)` (function, `tools/fanout_ledger.py`)
- `shape(con, start: float, end: float, n: int | None=None)` (function, `tools/fanout_ledger.py`)
- `prompt_tree(con, prompt_id: str)` (function, `tools/fanout_ledger.py`)
- `main(argv=None)` (function, `tools/fanout_ledger.py`)

### Dependencies
`__future__`, `argparse`, `json`, `statistics`, `sys`, `time`, `collections`, `pathlib`, `usage_index`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
