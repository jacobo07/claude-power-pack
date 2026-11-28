# Constitution -- `modules/capability_runtime`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Verdict(str, Enum)`
- `MissionContext`
- `Applicability`
- `evaluate(c: CapabilityContract, ctx: MissionContext)`
- `evaluate_all(ctx: MissionContext, contracts=None, contracts_dir=None)`
- `compile_stack(ctx: MissionContext, contracts=None, contracts_dir=None)`
- `main(argv=None)`
- `Cost(str, Enum)`
- `Risk(str, Enum)`
- `Maturity(str, Enum)`
- `FailureRisk(str, Enum)`
- `ContractError(ValueError)`
- `CapabilityContract`
- `from_dict(d: dict)`
- `load_contracts(contracts_dir: Path | None=None)`
- `save_contract(c: CapabilityContract, contracts_dir: Path | None=None)`
- `Derivative`
- `compute_delta(parent: CapabilityContract, child: CapabilityContract)`
- `derive(parent: CapabilityContract, project: str, overrides: dict, *, approved_override: str='', upgrade_path: str='')`
- `is_stale(rec: Derivative, parent: CapabilityContract)`
- `lineage(child_id: str, records=None, derivatives_dir=None)`
- `load_derivatives(derivatives_dir=None)`
- `save_derivative(rec: Derivative, derivatives_dir=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
