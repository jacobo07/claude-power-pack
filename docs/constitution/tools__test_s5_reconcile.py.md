# Constitution -- `tools/test_s5_reconcile.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `uid(tag: str)`
- `check(name, cond, detail='')`
- `write(rel: str, text: str)`
- `mission(tag: str, declared: str | None='x.RECEIPT.json', created: float | None=None)`
- `receipt(rec: dict, text: str, where: str='declared')`
- `slim_finish(rec: dict)`
- `rows_of(mid: str)`
- `done_text(extra: str='')`
- `gates()`
- `walk_literals(tree: ast.AST)`
- `inventory(mods: list[Path])`
- `snapshot()`
- `dispose_gates()`
- `run_once()`
- `mutant(name: str, install, restore)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
