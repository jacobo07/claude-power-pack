# Constitution -- `modules/duplicate_to_advantage`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Proposal`
- `DupeVerdict`
- `GapMap`
- `Candidate`
- `BuildContract`
- `D2AVerdict`
- `detect_duplicate(prop: Proposal)`
- `map_gap(dupe: DupeVerdict)`
- `gen_vertical(prop: Proposal, dupe: DupeVerdict, gap: GapMap)`
- `gen_horizontal(prop: Proposal, dupe: DupeVerdict)`
- `optimize_portfolio(cands: list, dupe: DupeVerdict)`
- `govern_build(winner: Candidate, dupe: DupeVerdict, gap: GapMap)`
- `run(prop: Proposal)`
- `render(v: D2AVerdict)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
