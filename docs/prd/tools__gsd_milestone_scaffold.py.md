# PRD (Tier 1 -- Standard Task) -- `tools/gsd_milestone_scaffold.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> GSD X universal, autonomous half (Owner 2026-11-03: "si no tiene el milestone, debe crearse autónomamente, no esperar

**Files:** 1  ·  **LOC:** 153  ·  **Public symbols:** 6

### Public interface
- `absent_roadmap(st: dict)` (function, `tools/gsd_milestone_scaffold.py`)
- `enabled()` (function, `tools/gsd_milestone_scaffold.py`)
- `phases_from_packet(text: str, fallback: str)` (function, `tools/gsd_milestone_scaffold.py`)
- `render(phases: list[str], *, title: str, source: str, today: str)` (function, `tools/gsd_milestone_scaffold.py`)
- `ensure(cwd, *, wu_packet: str | None=None, command: str | None=None, workstream: str | None=None, status_reader=None, now: float | None=None)` (function, `tools/gsd_milestone_scaffold.py`)
- `main(argv=None)` (function, `tools/gsd_milestone_scaffold.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `shutil`, `sys`, `time`, `pathlib`, `gsd_long_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
