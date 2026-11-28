# PRD (Tier 1 -- Standard Task) -- `tools/test_s7_replay.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-S7-* gates: S7 historical replay + champion/challenger (flow-compression Phase 7).

**Files:** 1  ·  **LOC:** 1177  ·  **Public symbols:** 36

### Public interface
- `check(gate: str, cond, ev: str='')` (function, `tools/test_s7_replay.py`)
- `sha(p: Path)` (function, `tools/test_s7_replay.py`)
- `tree_digest(d: Path)` (function, `tools/test_s7_replay.py`)
- `copy_host(dst: Path, *, records: list[str] | None=None, queue: bool=True)` (function, `tools/test_s7_replay.py`)
- `WriteProbe` (class, `tools/test_s7_replay.py`)
- `RES()` (function, `tools/test_s7_replay.py`)
- `run_replay(pin_path: Path)` (function, `tools/test_s7_replay.py`)
- `s3_of(res: dict)` (function, `tools/test_s7_replay.py`)
- `s2_of(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_pin()` (function, `tools/test_s7_replay.py`)
- `gate_readonly()` (function, `tools/test_s7_replay.py`)
- `gate_drift()` (function, `tools/test_s7_replay.py`)
- `gate_scope()` (function, `tools/test_s7_replay.py`)
- `gate_tracer(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_faithful()` (function, `tools/test_s7_replay.py`)
- `gate_realseam()` (function, `tools/test_s7_replay.py`)
- `gate_discover(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_slices(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_verdicts(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_nonewstate()` (function, `tools/test_s7_replay.py`)
- `gate_time()` (function, `tools/test_s7_replay.py`)
- `gate_idle(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_s8()` (function, `tools/test_s7_replay.py`)
- `gate_report(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_fc06(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_mutants(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_seeded_apart(res: dict)` (function, `tools/test_s7_replay.py`)
- `gate_negcontrols()` (function, `tools/test_s7_replay.py`)
- `make_variant(mid: str, subs: list)` (function, `tools/test_s7_replay.py`)
- `using(mod, path)` (function, `tools/test_s7_replay.py`)
- `run_groups(names)` (function, `tools/test_s7_replay.py`)
- `run_mutation(mid: str, groups)` (function, `tools/test_s7_replay.py`)
- `drills(base: dict, group_of: dict)` (function, `tools/test_s7_replay.py`)
- `drill_control(base: dict, group_of: dict)` (function, `tools/test_s7_replay.py`)
- `map_gate(names: list)` (function, `tools/test_s7_replay.py`)
- `main()` (function, `tools/test_s7_replay.py`)

### Dependencies
`__future__`, `ast`, `builtins`, `contextlib`, `hashlib`, `io`, `json`, `os`, `shutil`, `sys`, `tempfile`, `pathlib`, `flow_replay`, `gsd_mission`, `importlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
