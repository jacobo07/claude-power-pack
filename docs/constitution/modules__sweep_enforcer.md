# Constitution -- `modules/sweep_enforcer`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Verdict(str, Enum)`
- `SweepSpec`
- `Site`
- `SweepResult`
- `sweep(spec: SweepSpec, root: Path)`
- `SealVerdict`
- `propose_collapse(res: SweepResult)`
- `seal(rule_id: str, title: str, res: SweepResult | None)`
- `gate_rule_write(rule_id: str, title: str, res: SweepResult | None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
