# PRD (Tier 2 -- Feature / System Task) -- `modules/founder_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Founder OS: business-intelligence layer over the repo-scoped evidence journal.

**Files:** 5  ·  **LOC:** 349  ·  **Public symbols:** 9

### Public interface
- `assess(view: dict)` (function, `modules/founder_os/assessment.py`)
- `lenses()` (function, `modules/founder_os/compiler.py`)
- `compile_context(view: dict, lens: str, principles: list[dict], baseline_stamp: str='')` (function, `modules/founder_os/compiler.py`)
- `states(events: list[dict])` (function, `modules/founder_os/evolution.py`)
- `live_count(events: list[dict])` (function, `modules/founder_os/evolution.py`)
- `check_write(events: list[dict], kind: str, payload: dict)` (function, `modules/founder_os/evolution.py`)
- `bottleneck(view: dict)` (function, `modules/founder_os/evolution.py`)
- `build_view(events: list[dict], as_of: datetime | None=None, ttl_days: int=DEFAULT_TTL_DAYS)` (function, `modules/founder_os/kernel.py`)
- `plan_round(view: dict)` (function, `modules/founder_os/kernel.py`)

### Dependencies
`__future__`, `datetime`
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
