# PRD (Tier 1 -- Standard Task) -- `tools/design_review_record.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Recorder for cdio-reviewer: binds a review verdict to the exact bytes it judged (spec design-surface-router.md).

**Files:** 1  ·  **LOC:** 449  ·  **Public symbols:** 7

### Public interface
- `counts_as_failed(url: str, failure: str | None)` (function, `tools/design_review_record.py`)
- `facts_verdicts(facts: dict)` (function, `tools/design_review_record.py`)
- `render(files: list)` (function, `tools/design_review_record.py`)
- `render_url(url: str, files: list)` (function, `tools/design_review_record.py`)
- `is_single_page(files: list)` (function, `tools/design_review_record.py`)
- `record(verdicts_path: str, files: list, screenshot: str | None=None, experience: str | None=None)` (function, `tools/design_review_record.py`)
- `main(argv=None)` (function, `tools/design_review_record.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `sys`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
