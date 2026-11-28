# PRD (Tier 1 -- Standard Task) -- `modules/sweep_enforcer`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Sweep Enforcer (P3) -- closes UKDL U-2 permanently.

**Files:** 2  ·  **LOC:** 256  ·  **Public symbols:** 9

### Public interface
- `Verdict(str, Enum)` (class, `modules/sweep_enforcer/rule_sweep.py`)
- `SweepSpec` (class, `modules/sweep_enforcer/rule_sweep.py`)
- `Site` (class, `modules/sweep_enforcer/rule_sweep.py`)
- `SweepResult` (class, `modules/sweep_enforcer/rule_sweep.py`)
- `sweep(spec: SweepSpec, root: Path)` (function, `modules/sweep_enforcer/rule_sweep.py`)
- `SealVerdict` (class, `modules/sweep_enforcer/rule_sweep.py`)
- `propose_collapse(res: SweepResult)` (function, `modules/sweep_enforcer/rule_sweep.py`)
- `seal(rule_id: str, title: str, res: SweepResult | None)` (function, `modules/sweep_enforcer/rule_sweep.py`)
- `gate_rule_write(rule_id: str, title: str, res: SweepResult | None)` (function, `modules/sweep_enforcer/rule_sweep.py`)

### Dependencies
`rule_sweep`, `__future__`, `re`, `dataclasses`, `datetime`, `enum`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
