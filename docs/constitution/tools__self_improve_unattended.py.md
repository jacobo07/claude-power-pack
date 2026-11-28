# Constitution -- `tools/self_improve_unattended.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Tampered(RuntimeError)`
- `GitRefused(RuntimeError)`
- `Ctx`
- `git(ctx: Ctx, args: list, cwd: Path | None=None, check: bool=True)`
- `rectify(ctx: Ctx, ledger: dict, params: dict, snaps: list, events: list)`
- `attempt(ctx: Ctx, cand: dict, ledger: dict, base_rate: float, events: list)`
- `land_change(ctx: Ctx, ch: dict, events: list, ledger: dict)`
- `run_daily(ctx: Ctx)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
