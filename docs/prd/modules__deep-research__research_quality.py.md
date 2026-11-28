# PRD (Tier 1 -- Standard Task) -- `modules/deep-research/research_quality.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> research_quality.py — prompt builders + deterministic quality gates for

**Files:** 1  ·  **LOC:** 462  ·  **Public symbols:** 8

### Public interface
- `is_natural_question(query: str)` (function, `modules/deep-research/research_quality.py`)
- `build_serp_query_prompt(prompt: str, breadth: int, learnings: list[str] | None=None)` (function, `modules/deep-research/research_quality.py`)
- `build_query_correction_prompt(rejected: list[tuple[str, str]], breadth: int)` (function, `modules/deep-research/research_quality.py`)
- `find_code_in_learning(learning: str)` (function, `modules/deep-research/research_quality.py`)
- `build_learnings_prompt(query: str, contents_block: str)` (function, `modules/deep-research/research_quality.py`)
- `build_relevance_prompt(learnings: list[str], operator_context: str | None=None)` (function, `modules/deep-research/research_quality.py`)
- `parse_relevance_ratings(response: dict[str, Any], learning_count: int)` (function, `modules/deep-research/research_quality.py`)
- `log_discarded(rows: list[dict[str, Any]], path: Path)` (function, `modules/deep-research/research_quality.py`)

### Dependencies
`__future__`, `json`, `re`, `pathlib`, `typing`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
