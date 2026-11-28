# PRD (Tier 1 -- Standard Task) -- `modules/cdio`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> CDIO -- Chief Design Intelligence Officer (deterministic core).

**Files:** 4  ·  **LOC:** 591  ·  **Public symbols:** 20

### Public interface
- `publish_findings(repo: str, score_result, *, sid: str='', state_dir=None)` (function, `modules/cdio/bus_bridge.py`)
- `consult(repo: str, criterion: str, *, state_dir=None)` (function, `modules/cdio/bus_bridge.py`)
- `known_design_findings(repo: str, *, state_dir=None)` (function, `modules/cdio/bus_bridge.py`)
- `Verdict` (class, `modules/cdio/scorer.py`)
- `ScoreResult` (class, `modules/cdio/scorer.py`)
- `score_review(verdicts)` (function, `modules/cdio/scorer.py`)
- `contrast_ratio(fg_hex: str, bg_hex: str)` (function, `modules/cdio/scorer.py`)
- `check_contrast(fg_hex: str, bg_hex: str, *, large: bool=False, criterion: str='contrast')` (function, `modules/cdio/scorer.py`)
- `check_tap_target(size_px: float, *, criterion: str='tap-target-size')` (function, `modules/cdio/scorer.py`)
- `check_mobile_font(size_px: float, *, criterion: str='mobile-body-font')` (function, `modules/cdio/scorer.py`)
- `check_type_levels(count: int, *, criterion: str='type-levels')` (function, `modules/cdio/scorer.py`)
- `check_line_measure(chars: int, *, criterion: str='line-measure')` (function, `modules/cdio/scorer.py`)
- `check_spacing_system(values, *, base: int=DEFAULT_SPACING_BASE, criterion: str='spacing-system')` (function, `modules/cdio/scorer.py`)
- `check_single_primary_cta(count: int, *, criterion: str='single-primary-cta')` (function, `modules/cdio/scorer.py`)
- `check_family_declared(family, *, criterion: str='aesthetic-family-declared')` (function, `modules/cdio/scorer.py`)
- `check_font_stack(fonts, family, *, criterion: str='font-stack-intent')` (function, `modules/cdio/scorer.py`)
- `check_palette_cliche(colors, *, background=None, criterion: str='palette-cliche')` (function, `modules/cdio/scorer.py`)
- `check_design_md_exists(path, *, criterion: str='design-md-present')` (function, `modules/cdio/scorer.py`)
- `record_review(repo: str, score_result, *, sid: str='', state_dir=None, now=None)` (function, `modules/cdio/telemetry.py`)
- `cdio_readiness(repo: str | None=None, *, state_dir=None, bus_state_dir=None)` (function, `modules/cdio/telemetry.py`)

### Dependencies
`__future__`, `sys`, `pathlib`, `os`, `dataclasses`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
