# PRD (Tier 2 -- Feature / System Task) -- `modules/deep-research/source_guard.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> source_guard.py — trust boundary for fetched sources (DRX U2).

**Files:** 1  ·  **LOC:** 146  ·  **Public symbols:** 6

### Public interface
- `UnsafeURL(ValueError)` (class, `modules/deep-research/source_guard.py`)
- `check_url(url: str, resolver: Resolver | None=None)` (function, `modules/deep-research/source_guard.py`)
- `GuardedRedirectHandler(_ur.HTTPRedirectHandler)` (class, `modules/deep-research/source_guard.py`)
- `guarded_opener(resolver: Resolver | None=None)` (function, `modules/deep-research/source_guard.py`)
- `scan_injection(text: str)` (function, `modules/deep-research/source_guard.py`)
- `describe()` (function, `modules/deep-research/source_guard.py`)

### Dependencies
`__future__`, `ipaddress`, `re`, `socket`, `urllib`, `typing`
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
