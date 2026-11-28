# Constitution -- `modules/universal-meta-systems/runtime`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Op`
- `Pipeline`
- `Gate`
- `MetaSystemSpec`
- `find_corpus_root(start: Path | None=None)`
- `find_dataset(ms_id: str, corpus_root: Path)`
- `parse_dataset(path: str | Path)`
- `load_spec(ms_id: str, corpus_root: Path)`
- `PlanOp`
- `ExecutionPlan`
- `build_plan(ms_id: str, nm: NounMap, corpus_root: str | Path)`
- `render_plan(plan: ExecutionPlan)`
- `plan_to_dict(plan: ExecutionPlan)`
- `run_loop(nm: NounMap, corpus_root: str | Path, *, order: list[str] | None=None, stop_after: int | None=None, enabled: tuple[str, ...] | None=None)`
- `NounMap`
- `load_noun_map(repo_root: str | Path)`
- `apply_noun_map(text: str, nm: NounMap)`
- `propose_candidates(repo_root: str | Path, top_n: int=DEFAULT_PROPOSE_TOP_N)`
- `main(argv: list[str] | None=None)`
- `SpecializationError(ValueError)`
- `DomainPack`
- `RuntimeAdapter`
- `EvidenceAdapter`
- `QualityPolicy`
- `ActivationPolicy`
- `ProjectContracts`
- `SpecializationSpec`
- `populated_components(spec: SpecializationSpec)`
- `depth(spec: SpecializationSpec)`
- `contaminates_kernel(spec: SpecializationSpec, kernel_fields: dict)`
- `compile_overrides(spec: SpecializationSpec)`
- `specialize(parent, spec: SpecializationSpec, *, approved_override: str='', upgrade_path: str='')`
- `propose_from_graphs(emitted: dict, project: str='')`
- `audit(spec: SpecializationSpec, kernel_fields: dict | None=None)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
