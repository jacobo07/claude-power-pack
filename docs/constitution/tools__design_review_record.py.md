# Constitution -- `tools/design_review_record.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `counts_as_failed(url: str, failure: str | None)`
- `facts_verdicts(facts: dict)`
- `render(files: list)`
- `render_url(url: str, files: list)`
- `is_single_page(files: list)`
- `record(verdicts_path: str, files: list, screenshot: str | None=None, experience: str | None=None)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
