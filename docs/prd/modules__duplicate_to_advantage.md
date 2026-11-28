# PRD (Tier 1 -- Standard Task) -- `modules/duplicate_to_advantage`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> duplicate_to_advantage -- the D2A Engine (SCS C85).

**Files:** 2  ·  **LOC:** 679  ·  **Public symbols:** 15

### Public interface
- `Proposal` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `DupeVerdict` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `GapMap` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `Candidate` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `BuildContract` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `D2AVerdict` (class, `modules/duplicate_to_advantage/d2a_engine.py`)
- `detect_duplicate(prop: Proposal)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `map_gap(dupe: DupeVerdict)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `gen_vertical(prop: Proposal, dupe: DupeVerdict, gap: GapMap)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `gen_horizontal(prop: Proposal, dupe: DupeVerdict)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `optimize_portfolio(cands: list, dupe: DupeVerdict)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `govern_build(winner: Candidate, dupe: DupeVerdict, gap: GapMap)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `run(prop: Proposal)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `render(v: D2AVerdict)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)
- `main(argv=None)` (function, `modules/duplicate_to_advantage/d2a_engine.py`)

### Dependencies
`d2a_engine`, `__future__`, `json`, `re`, `sys`, `dataclasses`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
