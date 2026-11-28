# Constitution -- `modules/frontier_intelligence`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `MutationProposal`
- `scan(kb_dir: Path | None=None)`
- `write_pending(proposals: list, *, out_dir=None, now: datetime | None=None)`
- `main(argv=None)`
- `SessionDeclaration`
- `RankedQuestion`
- `SessionPlan`
- `rank_questions(candidates, *, kb_dir=None, route_fn=None, state_dir=None)`
- `compile_session(decl: SessionDeclaration, *, kb_dir=None, route_fn=None, state_dir=None, now: datetime | None=None)`
- `render_plan(plan: SessionPlan)`
- `write_plan(plan: SessionPlan, *, out_dir=None)`
- `main(argv=None)`
- `IRRReport`
- `compute_irr(repo: str, tokens_spent: int, *, state_dir=None, deposits=None)`
- `record_irr(report: IRRReport, *, state_dir=None)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
