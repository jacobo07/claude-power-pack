# PRD (Tier 1 -- Standard Task) -- `tools/test_s5_reconcile.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-S5-* gates: terminal reconciliation -- a worker that stops is not a mission that ended (flow-compression S5).

**Files:** 1  ·  **LOC:** 507  ·  **Public symbols:** 16

### Public interface
- `uid(tag: str)` (function, `tools/test_s5_reconcile.py`)
- `check(name, cond, detail='')` (function, `tools/test_s5_reconcile.py`)
- `write(rel: str, text: str)` (function, `tools/test_s5_reconcile.py`)
- `mission(tag: str, declared: str | None='x.RECEIPT.json', created: float | None=None)` (function, `tools/test_s5_reconcile.py`)
- `receipt(rec: dict, text: str, where: str='declared')` (function, `tools/test_s5_reconcile.py`)
- `slim_finish(rec: dict)` (function, `tools/test_s5_reconcile.py`)
- `rows_of(mid: str)` (function, `tools/test_s5_reconcile.py`)
- `done_text(extra: str='')` (function, `tools/test_s5_reconcile.py`)
- `gates()` (function, `tools/test_s5_reconcile.py`)
- `walk_literals(tree: ast.AST)` (function, `tools/test_s5_reconcile.py`)
- `inventory(mods: list[Path])` (function, `tools/test_s5_reconcile.py`)
- `snapshot()` (function, `tools/test_s5_reconcile.py`)
- `dispose_gates()` (function, `tools/test_s5_reconcile.py`)
- `run_once()` (function, `tools/test_s5_reconcile.py`)
- `mutant(name: str, install, restore)` (function, `tools/test_s5_reconcile.py`)
- `main()` (function, `tools/test_s5_reconcile.py`)

### Dependencies
`__future__`, `ast`, `hashlib`, `json`, `os`, `sys`, `tempfile`, `time`, `pathlib`, `gsd_epoch`, `gsd_long_run`, `gsd_mission`, `mission_reconcile`, `mission_steward`, `receipt_judge`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
