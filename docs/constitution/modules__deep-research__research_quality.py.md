# Constitution -- `modules/deep-research/research_quality.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `is_natural_question(query: str)`
- `build_serp_query_prompt(prompt: str, breadth: int, learnings: list[str] | None=None)`
- `build_query_correction_prompt(rejected: list[tuple[str, str]], breadth: int)`
- `find_code_in_learning(learning: str)`
- `build_learnings_prompt(query: str, contents_block: str)`
- `build_relevance_prompt(learnings: list[str], operator_context: str | None=None)`
- `parse_relevance_ratings(response: dict[str, Any], learning_count: int)`
- `log_discarded(rows: list[dict[str, Any]], path: Path)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
