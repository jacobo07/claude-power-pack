# PRD (Tier 2 -- Feature / System Task) -- `modules/universal-meta-systems/runtime`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Universal Meta-Systems Runtime.

**Files:** 8  ·  **LOC:** 1127  ·  **Public symbols:** 35

### Public interface
- `Op` (class, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `Pipeline` (class, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `Gate` (class, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `MetaSystemSpec` (class, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `find_corpus_root(start: Path | None=None)` (function, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `find_dataset(ms_id: str, corpus_root: Path)` (function, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `parse_dataset(path: str | Path)` (function, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `load_spec(ms_id: str, corpus_root: Path)` (function, `modules/universal-meta-systems/runtime/corpus_parser.py`)
- `PlanOp` (class, `modules/universal-meta-systems/runtime/executor.py`)
- `ExecutionPlan` (class, `modules/universal-meta-systems/runtime/executor.py`)
- `build_plan(ms_id: str, nm: NounMap, corpus_root: str | Path)` (function, `modules/universal-meta-systems/runtime/executor.py`)
- `render_plan(plan: ExecutionPlan)` (function, `modules/universal-meta-systems/runtime/executor.py`)
- `plan_to_dict(plan: ExecutionPlan)` (function, `modules/universal-meta-systems/runtime/executor.py`)
- `run_loop(nm: NounMap, corpus_root: str | Path, *, order: list[str] | None=None, stop_after: int | None=None, enabled: tuple[str, ...] | None=None)` (function, `modules/universal-meta-systems/runtime/loop.py`)
- `NounMap` (class, `modules/universal-meta-systems/runtime/noun_map.py`)
- `load_noun_map(repo_root: str | Path)` (function, `modules/universal-meta-systems/runtime/noun_map.py`)
- `apply_noun_map(text: str, nm: NounMap)` (function, `modules/universal-meta-systems/runtime/noun_map.py`)
- `propose_candidates(repo_root: str | Path, top_n: int=DEFAULT_PROPOSE_TOP_N)` (function, `modules/universal-meta-systems/runtime/noun_map.py`)
- `main(argv: list[str] | None=None)` (function, `modules/universal-meta-systems/runtime/runtime.py`)
- `SpecializationError(ValueError)` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `DomainPack` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `RuntimeAdapter` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `EvidenceAdapter` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `QualityPolicy` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `ActivationPolicy` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `ProjectContracts` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `SpecializationSpec` (class, `modules/universal-meta-systems/runtime/specialization.py`)
- `populated_components(spec: SpecializationSpec)` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `depth(spec: SpecializationSpec)` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `contaminates_kernel(spec: SpecializationSpec, kernel_fields: dict)` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `compile_overrides(spec: SpecializationSpec)` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `specialize(parent, spec: SpecializationSpec, *, approved_override: str='', upgrade_path: str='')` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `propose_from_graphs(emitted: dict, project: str='')` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `audit(spec: SpecializationSpec, kernel_fields: dict | None=None)` (function, `modules/universal-meta-systems/runtime/specialization.py`)
- `main(argv: list[str] | None=None)` (function, `modules/universal-meta-systems/runtime/specialization.py`)

### Dependencies
`runtime`, `__future__`, `re`, `dataclasses`, `pathlib`, `noun_map`, `executor`, `json`, `argparse`, `sys`, `loop`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Problem: _(Owner-defined; fill in during planning.)_
- Objective (observable): _(Owner-defined; fill in during planning.)_
- Non-objectives: _(Owner-defined; fill in during planning.)_
- Users / actors: _(Owner-defined; fill in during planning.)_
- Functional requirements: _(Owner-defined; fill in during planning.)_
- Non-functional requirements: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Architecture Spec: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
