# PRD (Tier 1 -- Standard Task) -- `tools/test_agent_telemetry.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-TEL-* gates: resolver results into CO-12 telemetry (ACV C5, plan acv-c5-agent-telemetry).

**Files:** 1  ·  **LOC:** 357  ·  **Public symbols:** 12

### Public interface
- `check(gate, cond, ev)` (function, `tools/test_agent_telemetry.py`)
- `Capture` (class, `tools/test_agent_telemetry.py`)
- `real_spec(cat: Path, sid: str, as_dir: str | None=None, evidence: list | None=None)` (function, `tools/test_agent_telemetry.py`)
- `strip(res: dict)` (function, `tools/test_agent_telemetry.py`)
- `rr(task, sink, **kw)` (function, `tools/test_agent_telemetry.py`)
- `contract_and_misses(t: Path)` (function, `tools/test_agent_telemetry.py`)
- `cache_and_identity(t: Path)` (function, `tools/test_agent_telemetry.py`)
- `failure_and_cardinality(t: Path)` (function, `tools/test_agent_telemetry.py`)
- `production_reality(t: Path)` (function, `tools/test_agent_telemetry.py`)
- `cli(t: Path)` (function, `tools/test_agent_telemetry.py`)
- `guarded_record(kind, payload, *, state_dir=None, now=None)` (function, `tools/test_agent_telemetry.py`)
- `main()` (function, `tools/test_agent_telemetry.py`)

### Dependencies
`__future__`, `contextlib`, `io`, `json`, `pathlib`, `random`, `shutil`, `sys`, `tempfile`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
