# Constitution -- `modules/founder_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `assess(view: dict)`
- `lenses()`
- `compile_context(view: dict, lens: str, principles: list[dict], baseline_stamp: str='')`
- `states(events: list[dict])`
- `live_count(events: list[dict])`
- `check_write(events: list[dict], kind: str, payload: dict)`
- `bottleneck(view: dict)`
- `build_view(events: list[dict], as_of: datetime | None=None, ttl_days: int=DEFAULT_TTL_DAYS)`
- `plan_round(view: dict)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
