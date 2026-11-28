# PRD (Tier 1 -- Standard Task) -- `tools/kresume_courier.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Arm `/kresume` for the successor of a rollover, from the PREDECESSOR's side.

**Files:** 1  ·  **LOC:** 288  ·  **Public symbols:** 8

### Public interface
- `ancestor_pids(pid: int)` (function, `tools/kresume_courier.py`)
- `resolve(predecessor: str, ancestors: set[int] | None=None)` (function, `tools/kresume_courier.py`)
- `find_process(predecessor: str, ancestors: set[int] | None=None)` (function, `tools/kresume_courier.py`)
- `arm_once(successor: str, cwd: str, transcript: str)` (function, `tools/kresume_courier.py`)
- `arm(successor: str, cwd: str, transcript: str)` (function, `tools/kresume_courier.py`)
- `successor_transcript(predecessor_transcript: str, successor: str)` (function, `tools/kresume_courier.py`)
- `run(predecessor: str, cwd: str, transcript: str, registry_file: str='', identity: str='')` (function, `tools/kresume_courier.py`)
- `main(argv=None)` (function, `tools/kresume_courier.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `shutil`, `subprocess`, `sys`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
