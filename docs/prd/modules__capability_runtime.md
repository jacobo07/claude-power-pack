# PRD (Tier 1 -- Standard Task) -- `modules/capability_runtime`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> capability_runtime -- the capability layer (CPP-APIR Option A).

**Files:** 4  ·  **LOC:** 717  ·  **Public symbols:** 23

### Public interface
- `Verdict(str, Enum)` (class, `modules/capability_runtime/applicability.py`)
- `MissionContext` (class, `modules/capability_runtime/applicability.py`)
- `Applicability` (class, `modules/capability_runtime/applicability.py`)
- `evaluate(c: CapabilityContract, ctx: MissionContext)` (function, `modules/capability_runtime/applicability.py`)
- `evaluate_all(ctx: MissionContext, contracts=None, contracts_dir=None)` (function, `modules/capability_runtime/applicability.py`)
- `compile_stack(ctx: MissionContext, contracts=None, contracts_dir=None)` (function, `modules/capability_runtime/applicability.py`)
- `main(argv=None)` (function, `modules/capability_runtime/applicability.py`)
- `Cost(str, Enum)` (class, `modules/capability_runtime/contract.py`)
- `Risk(str, Enum)` (class, `modules/capability_runtime/contract.py`)
- `Maturity(str, Enum)` (class, `modules/capability_runtime/contract.py`)
- `FailureRisk(str, Enum)` (class, `modules/capability_runtime/contract.py`)
- `ContractError(ValueError)` (class, `modules/capability_runtime/contract.py`)
- `CapabilityContract` (class, `modules/capability_runtime/contract.py`)
- `from_dict(d: dict)` (function, `modules/capability_runtime/contract.py`)
- `load_contracts(contracts_dir: Path | None=None)` (function, `modules/capability_runtime/contract.py`)
- `save_contract(c: CapabilityContract, contracts_dir: Path | None=None)` (function, `modules/capability_runtime/contract.py`)
- `Derivative` (class, `modules/capability_runtime/derivatives.py`)
- `compute_delta(parent: CapabilityContract, child: CapabilityContract)` (function, `modules/capability_runtime/derivatives.py`)
- `derive(parent: CapabilityContract, project: str, overrides: dict, *, approved_override: str='', upgrade_path: str='')` (function, `modules/capability_runtime/derivatives.py`)
- `is_stale(rec: Derivative, parent: CapabilityContract)` (function, `modules/capability_runtime/derivatives.py`)
- `lineage(child_id: str, records=None, derivatives_dir=None)` (function, `modules/capability_runtime/derivatives.py`)
- `load_derivatives(derivatives_dir=None)` (function, `modules/capability_runtime/derivatives.py`)
- `save_derivative(rec: Derivative, derivatives_dir=None)` (function, `modules/capability_runtime/derivatives.py`)

### Dependencies
`__future__`, `re`, `sys`, `dataclasses`, `enum`, `pathlib`, `json`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
