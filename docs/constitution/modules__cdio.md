# Constitution -- `modules/cdio`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `publish_findings(repo: str, score_result, *, sid: str='', state_dir=None)`
- `consult(repo: str, criterion: str, *, state_dir=None)`
- `known_design_findings(repo: str, *, state_dir=None)`
- `Verdict`
- `ScoreResult`
- `score_review(verdicts)`
- `contrast_ratio(fg_hex: str, bg_hex: str)`
- `check_contrast(fg_hex: str, bg_hex: str, *, large: bool=False, criterion: str='contrast')`
- `check_tap_target(size_px: float, *, criterion: str='tap-target-size')`
- `check_mobile_font(size_px: float, *, criterion: str='mobile-body-font')`
- `check_type_levels(count: int, *, criterion: str='type-levels')`
- `check_line_measure(chars: int, *, criterion: str='line-measure')`
- `check_spacing_system(values, *, base: int=DEFAULT_SPACING_BASE, criterion: str='spacing-system')`
- `check_single_primary_cta(count: int, *, criterion: str='single-primary-cta')`
- `check_family_declared(family, *, criterion: str='aesthetic-family-declared')`
- `check_font_stack(fonts, family, *, criterion: str='font-stack-intent')`
- `check_palette_cliche(colors, *, background=None, criterion: str='palette-cliche')`
- `check_design_md_exists(path, *, criterion: str='design-md-present')`
- `record_review(repo: str, score_result, *, sid: str='', state_dir=None, now=None)`
- `cdio_readiness(repo: str | None=None, *, state_dir=None, bus_state_dir=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
