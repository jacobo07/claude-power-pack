# Constitution -- `tools/usage_index.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `connect(db: Path=DEFAULT_DB)`
- `refresh(con: sqlite3.Connection, proj: Path=DEFAULT_PROJ, *, since_epoch: float | None=None, deadline_s: float=20.0)`
- `load_prices()`
- `price_for(model: str, prices: dict)`
- `window(con: sqlite3.Connection, start: float, end: float, prices: dict | None=None)`
- `load_readings(path: Path=METER_FILE)`
- `week_start(t: float, anchor: float, period_s: float=7 * 86400)`
- `calibrate(con, reading: dict, anchor: float, prices: dict)`
- `assess(con, now: float, *, allowance_usd: float | None, anchor: float, prices: dict | None=None, refresh_status: dict | None=None)`
- `advisory_line(a: dict)`
- `current_allowance(con, prices=None)`
- `burn(db: Path=DEFAULT_DB, proj: Path=DEFAULT_PROJ, deadline_s: float=8.0)`
- `holdout(con)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
