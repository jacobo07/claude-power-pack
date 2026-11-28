# Architecture Spec -- `modules/surface_architecture`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> surface_architecture -- which surface architecture is justified, and where do its

**Files:** 4  ·  **LOC:** 706  ·  **Public symbols:** 17

### Public interface
- `Archetype` (class, `modules/surface_architecture/archetypes.py`)
- `evaluate(arch: Archetype, ctx)` (function, `modules/surface_architecture/archetypes.py`)
- `classify(ctx)` (function, `modules/surface_architecture/archetypes.py`)
- `Placement` (class, `modules/surface_architecture/boundaries.py`)
- `earliest_justified_identity(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `latest_safe_identity(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `value_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `assurance_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `consent_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `commitment_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `persistence_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `activation_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `identity_boundary(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `plan(ctx)` (function, `modules/surface_architecture/boundaries.py`)
- `SurfaceContext` (class, `modules/surface_architecture/context.py`)
- `from_dict(d: dict)` (function, `modules/surface_architecture/context.py`)
- `load(path: str | Path)` (function, `modules/surface_architecture/context.py`)

### Dependencies
`__future__`, `dataclasses`, `json`, `pathlib`

### Module type
- package
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
