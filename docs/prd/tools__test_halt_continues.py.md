# PRD (Tier 1 -- Standard Task) -- `tools/test_halt_continues.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-LIFE-HALT-* gates (WU-1H): a worker that stops without its receipt leaves a fault capsule and ONE

**Files:** 1  ·  **LOC:** 327  ·  **Public symbols:** 8

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_halt_continues.py`)
- `g(repo, *a)` (function, `tools/test_halt_continues.py`)
- `make_repo(name)` (function, `tools/test_halt_continues.py`)
- `spawner(argv, cwd, out_path, err_path)` (function, `tools/test_halt_continues.py`)
- `successors(mid)` (function, `tools/test_halt_continues.py`)
- `run(mid, *, state=None, write_result=True, receipt=False, text='PASS V-X\nstopped', receipt_text='# receipt\nStatus: DONE\n')` (function, `tools/test_halt_continues.py`)
- `capsule(mid, epoch=2)` (function, `tools/test_halt_continues.py`)
- `main()` (function, `tools/test_halt_continues.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `pathlib`, `gsd_mission`, `mission_spend`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
