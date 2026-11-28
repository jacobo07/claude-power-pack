# PRD (Tier 1 -- Standard Task) -- `tools/usage_index.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> usage_index.py -- incremental usage index + estate burn alarm (C1).

**Files:** 1  ·  **LOC:** 453  ·  **Public symbols:** 14

### Public interface
- `connect(db: Path=DEFAULT_DB)` (function, `tools/usage_index.py`)
- `refresh(con: sqlite3.Connection, proj: Path=DEFAULT_PROJ, *, since_epoch: float | None=None, deadline_s: float=20.0)` (function, `tools/usage_index.py`)
- `load_prices()` (function, `tools/usage_index.py`)
- `price_for(model: str, prices: dict)` (function, `tools/usage_index.py`)
- `window(con: sqlite3.Connection, start: float, end: float, prices: dict | None=None)` (function, `tools/usage_index.py`)
- `load_readings(path: Path=METER_FILE)` (function, `tools/usage_index.py`)
- `week_start(t: float, anchor: float, period_s: float=7 * 86400)` (function, `tools/usage_index.py`)
- `calibrate(con, reading: dict, anchor: float, prices: dict)` (function, `tools/usage_index.py`)
- `assess(con, now: float, *, allowance_usd: float | None, anchor: float, prices: dict | None=None, refresh_status: dict | None=None)` (function, `tools/usage_index.py`)
- `advisory_line(a: dict)` (function, `tools/usage_index.py`)
- `current_allowance(con, prices=None)` (function, `tools/usage_index.py`)
- `burn(db: Path=DEFAULT_DB, proj: Path=DEFAULT_PROJ, deadline_s: float=8.0)` (function, `tools/usage_index.py`)
- `holdout(con)` (function, `tools/usage_index.py`)
- `main(argv=None)` (function, `tools/usage_index.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `sqlite3`, `sys`, `time`, `datetime`, `pathlib`, `tis_observed`, `pricing_source`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
