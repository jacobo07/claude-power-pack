# PRD (Tier 1 -- Standard Task) -- `tools/test_agent_run_accounting.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-RUN-* gates: agent run accounting (ACV C6, plan vault/plans/acv-c6-run-accounting-2026-10-03.md).

**Files:** 1  ·  **LOC:** 411  ·  **Public symbols:** 14

### Public interface
- `check(gate, cond, ev)` (function, `tools/test_agent_run_accounting.py`)
- `guarded_record(kind, payload, *, state_dir=None, now=None)` (function, `tools/test_agent_run_accounting.py`)
- `Capture` (class, `tools/test_agent_run_accounting.py`)
- `events(name: str)` (function, `tools/test_agent_run_accounting.py`)
- `result_of(evs: list)` (function, `tools/test_agent_run_accounting.py`)
- `stream(evs: list, sid: str | None=None)` (function, `tools/test_agent_run_accounting.py`)
- `Replay` (class, `tools/test_agent_run_accounting.py`)
- `usage_contract()` (function, `tools/test_agent_run_accounting.py`)
- `run_paths(t: Path)` (function, `tools/test_agent_run_accounting.py`)
- `audit_gates(t: Path, evs: list, mission: str)` (function, `tools/test_agent_run_accounting.py`)
- `resolve_first(t: Path)` (function, `tools/test_agent_run_accounting.py`)
- `shutil_copy(src: Path, dst: Path)` (function, `tools/test_agent_run_accounting.py`)
- `metrics(t: Path)` (function, `tools/test_agent_run_accounting.py`)
- `main()` (function, `tools/test_agent_run_accounting.py`)

### Dependencies
`__future__`, `json`, `random`, `subprocess`, `sys`, `tempfile`, `pathlib`, `agent_carrier_run`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
