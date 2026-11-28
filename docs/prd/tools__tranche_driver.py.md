# PRD (Tier 1 -- Standard Task) -- `tools/tranche_driver.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> tranche_driver: zero-model step driver (TOK-18 context-runtime-2, S6).

**Files:** 1  ·  **LOC:** 258  ·  **Public symbols:** 13

### Public interface
- `sha256_of(path)` (function, `tools/tranche_driver.py`)
- `stale_stamps(p, root=None)` (function, `tools/tranche_driver.py`)
- `unit_card(p, digest=None)` (function, `tools/tranche_driver.py`)
- `slim_launch_argv(p, claude, profile, sid, card)` (function, `tools/tranche_driver.py`)
- `spend(sid, projects=PROJECTS)` (function, `tools/tranche_driver.py`)
- `calls_of(sid, projects=PROJECTS)` (function, `tools/tranche_driver.py`)
- `boundaries(text)` (function, `tools/tranche_driver.py`)
- `run(argv, timeout=None, stdin=None, cwd=None)` (function, `tools/tranche_driver.py`)
- `check(p, sid, spend_fn=spend, run_fn=run)` (function, `tools/tranche_driver.py`)
- `calls_for(sid, stop, feas_fn=None)` (function, `tools/tranche_driver.py`)
- `declare_coordinator(co, res, spend_fn, run_fn, log)` (function, `tools/tranche_driver.py`)
- `drive(packets, res, coordinator, cap, reserve, step_max, spend_fn=spend, run_fn=run, launch_fn=None, log=print, calls_fn=calls_for, manifest=None, calls_count_fn=calls_of, profile=None)` (function, `tools/tranche_driver.py`)
- `main(argv=None)` (function, `tools/tranche_driver.py`)

### Dependencies
`argparse`, `contextlib`, `io`, `json`, `re`, `shlex`, `shutil`, `subprocess`, `sys`, `time`, `uuid`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
