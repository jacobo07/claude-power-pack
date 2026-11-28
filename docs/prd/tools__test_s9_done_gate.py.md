# PRD (Tier 1 -- Standard Task) -- `tools/test_s9_done_gate.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-S9-* gates: the master done-gate (flow-compression Phase 8, plan 08-03). Prints S9_PASS=n/n.

**Files:** 1  ·  **LOC:** 320  ·  **Public symbols:** 9

### Public interface
- `check(gate: str, cond, ev: str='')` (function, `tools/test_s9_done_gate.py`)
- `load_evidence()` (function, `tools/test_s9_done_gate.py`)
- `base_rec(name: str='test_rotation_invariant')` (function, `tools/test_s9_done_gate.py`)
- `run_judge(rec: dict)` (function, `tools/test_s9_done_gate.py`)
- `judged(ctx=None, ev=None)` (function, `tools/test_s9_done_gate.py`)
- `mut(fn)` (function, `tools/test_s9_done_gate.py`)
- `flips(gate: str, fn)` (function, `tools/test_s9_done_gate.py`)
- `load_variant(src: str, tag: str, tmp: Path)` (function, `tools/test_s9_done_gate.py`)
- `probes(m)` (function, `tools/test_s9_done_gate.py`)

### Dependencies
`__future__`, `copy`, `json`, `os`, `shutil`, `sys`, `tempfile`, `time`, `pathlib`, `s9_done_gate`, `hashlib`, `importlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
