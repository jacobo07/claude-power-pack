# Constitution -- `tools/self_improve_policy.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `rate(snaps: list, key: str)`
- `trend(today: dict, history: list, key: str)`
- `rank(today: dict, history: list, params: dict, excluded_keys: set, never_kinds: tuple, today_str: str)`
- `agent_prompt(c: dict, rejected_approaches: list, feedback: str='')`
- `tune(params: dict, ledger: dict, today_str: str, bench_days: int)`
- `report(day: str, events: list, ledger: dict, params: dict)`
- `headline(events: list)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
