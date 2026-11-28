# PRD (Tier 1 -- Standard Task) -- `modules/frontier_intelligence`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> frontier_intelligence -- FIOS (Frontier Intelligence Operating System) engines.

**Files:** 4  ·  **LOC:** 818  ·  **Public symbols:** 16

### Public interface
- `MutationProposal` (class, `modules/frontier_intelligence/evolution_engine.py`)
- `scan(kb_dir: Path | None=None)` (function, `modules/frontier_intelligence/evolution_engine.py`)
- `write_pending(proposals: list, *, out_dir=None, now: datetime | None=None)` (function, `modules/frontier_intelligence/evolution_engine.py`)
- `main(argv=None)` (function, `modules/frontier_intelligence/evolution_engine.py`)
- `SessionDeclaration` (class, `modules/frontier_intelligence/session_compiler.py`)
- `RankedQuestion` (class, `modules/frontier_intelligence/session_compiler.py`)
- `SessionPlan` (class, `modules/frontier_intelligence/session_compiler.py`)
- `rank_questions(candidates, *, kb_dir=None, route_fn=None, state_dir=None)` (function, `modules/frontier_intelligence/session_compiler.py`)
- `compile_session(decl: SessionDeclaration, *, kb_dir=None, route_fn=None, state_dir=None, now: datetime | None=None)` (function, `modules/frontier_intelligence/session_compiler.py`)
- `render_plan(plan: SessionPlan)` (function, `modules/frontier_intelligence/session_compiler.py`)
- `write_plan(plan: SessionPlan, *, out_dir=None)` (function, `modules/frontier_intelligence/session_compiler.py`)
- `main(argv=None)` (function, `modules/frontier_intelligence/session_compiler.py`)
- `IRRReport` (class, `modules/frontier_intelligence/token_irr.py`)
- `compute_irr(repo: str, tokens_spent: int, *, state_dir=None, deposits=None)` (function, `modules/frontier_intelligence/token_irr.py`)
- `record_irr(report: IRRReport, *, state_dir=None)` (function, `modules/frontier_intelligence/token_irr.py`)
- `main(argv=None)` (function, `modules/frontier_intelligence/token_irr.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `sys`, `dataclasses`, `datetime`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
