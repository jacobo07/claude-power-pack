# PRD (Tier 1 -- Standard Task) -- `tools/test_econ_containment.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-ECON-* gates: economic failure containment (vault/plans/econ-containment-2026-10-10.md).

**Files:** 1  ·  **LOC:** 456  ·  **Public symbols:** 17

### Public interface
- `check(gate, cond, ev)` (function, `tools/test_econ_containment.py`)
- `led(goal)` (function, `tools/test_econ_containment.py`)
- `journal(goal)` (function, `tools/test_econ_containment.py`)
- `bind(sid, goal, source='explicit')` (function, `tools/test_econ_containment.py`)
- `admit(e, sid, prompt, cwd)` (function, `tools/test_econ_containment.py`)
- `exhaust(goal, sid, cap=1000)` (function, `tools/test_econ_containment.py`)
- `g_ledger(e)` (function, `tools/test_econ_containment.py`)
- `g_guard(e)` (function, `tools/test_econ_containment.py`)
- `g_admission(e)` (function, `tools/test_econ_containment.py`)
- `g_detach(e)` (function, `tools/test_econ_containment.py`)
- `g_successor(e)` (function, `tools/test_econ_containment.py`)
- `g_raise(e)` (function, `tools/test_econ_containment.py`)
- `g_roles(e)` (function, `tools/test_econ_containment.py`)
- `ups_standalone_timeouts(settings: dict)` (function, `tools/test_econ_containment.py`)
- `chain_has_admission(src: str)` (function, `tools/test_econ_containment.py`)
- `g_wiring(e)` (function, `tools/test_econ_containment.py`)
- `main()` (function, `tools/test_econ_containment.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `pathlib`, `mission_spend`, `test_goal_budget_admission`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
