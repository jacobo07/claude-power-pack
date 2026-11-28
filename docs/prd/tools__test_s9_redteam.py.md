# PRD (Tier 1 -- Standard Task) -- `tools/test_s9_redteam.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-S9RT-* gates: the S9 red team harness (flow-compression Phase 8, plan 08-02).

**Files:** 1  ·  **LOC:** 748  ·  **Public symbols:** 36

### Public interface
- `check(gate: str, cond, ev: str='')` (function, `tools/test_s9_redteam.py`)
- `sha(p)` (function, `tools/test_s9_redteam.py`)
- `run(cid: int)` (function, `tools/test_s9_redteam.py`)
- `sub(cid: int, name: str)` (function, `tools/test_s9_redteam.py`)
- `gate_registry()` (function, `tools/test_s9_redteam.py`)
- `gate_closed_set()` (function, `tools/test_s9_redteam.py`)
- `gate_judge()` (function, `tools/test_s9_redteam.py`)
- `gate_readonly()` (function, `tools/test_s9_redteam.py`)
- `gate_patch_restored()` (function, `tools/test_s9_redteam.py`)
- `gate_c14()` (function, `tools/test_s9_redteam.py`)
- `gate_c10()` (function, `tools/test_s9_redteam.py`)
- `gate_c7()` (function, `tools/test_s9_redteam.py`)
- `gate_c8()` (function, `tools/test_s9_redteam.py`)
- `gate_c4()` (function, `tools/test_s9_redteam.py`)
- `gate_c9()` (function, `tools/test_s9_redteam.py`)
- `gate_c11()` (function, `tools/test_s9_redteam.py`)
- `gate_c6()` (function, `tools/test_s9_redteam.py`)
- `gate_c13()` (function, `tools/test_s9_redteam.py`)
- `gate_c15()` (function, `tools/test_s9_redteam.py`)
- `gate_c12()` (function, `tools/test_s9_redteam.py`)
- `gate_c3()` (function, `tools/test_s9_redteam.py`)
- `gate_c5()` (function, `tools/test_s9_redteam.py`)
- `gate_c1()` (function, `tools/test_s9_redteam.py`)
- `gate_c2()` (function, `tools/test_s9_redteam.py`)
- `gate_allattacked()` (function, `tools/test_s9_redteam.py`)
- `gate_reuse()` (function, `tools/test_s9_redteam.py`)
- `gate_pin()` (function, `tools/test_s9_redteam.py`)
- `gate_det()` (function, `tools/test_s9_redteam.py`)
- `gate_repro()` (function, `tools/test_s9_redteam.py`)
- `make_variant(mid: str, subs: list)` (function, `tools/test_s9_redteam.py`)
- `using(mod)` (function, `tools/test_s9_redteam.py`)
- `run_groups(names)` (function, `tools/test_s9_redteam.py`)
- `drills(base: dict, group_of: dict)` (function, `tools/test_s9_redteam.py`)
- `drill_control(base: dict, group_of: dict)` (function, `tools/test_s9_redteam.py`)
- `map_gate(names: list)` (function, `tools/test_s9_redteam.py`)
- `main()` (function, `tools/test_s9_redteam.py`)

### Dependencies
`__future__`, `contextlib`, `hashlib`, `importlib`, `io`, `json`, `os`, `shutil`, `sys`, `tempfile`, `time`, `pathlib`, `redteam_s9`, `flow_replay`, `mission_reconcile`, `receipt_judge`, `mission_spend`, `gsd_mission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
