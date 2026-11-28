# PRD (Tier 1 -- Standard Task) -- `tools/self_improve_unattended.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> self_improve_unattended.py -- the autonomous self-improve loop (FIXED CORE, hash-pinned).

**Files:** 1  ·  **LOC:** 800  ·  **Public symbols:** 9

### Public interface
- `Tampered(RuntimeError)` (class, `tools/self_improve_unattended.py`)
- `GitRefused(RuntimeError)` (class, `tools/self_improve_unattended.py`)
- `Ctx` (class, `tools/self_improve_unattended.py`)
- `git(ctx: Ctx, args: list, cwd: Path | None=None, check: bool=True)` (function, `tools/self_improve_unattended.py`)
- `rectify(ctx: Ctx, ledger: dict, params: dict, snaps: list, events: list)` (function, `tools/self_improve_unattended.py`)
- `attempt(ctx: Ctx, cand: dict, ledger: dict, base_rate: float, events: list)` (function, `tools/self_improve_unattended.py`)
- `land_change(ctx: Ctx, ch: dict, events: list, ledger: dict)` (function, `tools/self_improve_unattended.py`)
- `run_daily(ctx: Ctx)` (function, `tools/self_improve_unattended.py`)
- `main(argv=None)` (function, `tools/self_improve_unattended.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `time`, `datetime`, `pathlib`, `self_improve_guard`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
