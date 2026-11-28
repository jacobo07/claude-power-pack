# PRD (Tier 1 -- Standard Task) -- `modules/ccf`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Creative Compilation Framework (CCF) -- Brand Identity Compiler specialization.

**Files:** 6  ·  **LOC:** 542  ·  **Public symbols:** 12

### Public interface
- `default_config()` (function, `modules/ccf/config_schema.py`)
- `validate_config(config: dict)` (function, `modules/ccf/config_schema.py`)
- `load_config(path: str)` (function, `modules/ccf/config_schema.py`)
- `CreativeSpecification` (class, `modules/ccf/contract_engine.py`)
- `detect_ambiguity(fields: dict)` (function, `modules/ccf/contract_engine.py`)
- `compile_spec(brief_text: str, extra_answers: Optional[dict]=None, mood_extractor: Optional[Callable[[str], dict]]=None)` (function, `modules/ccf/contract_engine.py`)
- `ImageArtifact` (class, `modules/ccf/model_adapter.py`)
- `ModelAdapter(abc.ABC)` (class, `modules/ccf/model_adapter.py`)
- `GPTImage2Adapter(ModelAdapter)` (class, `modules/ccf/model_adapter.py`)
- `extract_semantic_avoid(icon_description: str)` (function, `modules/ccf/prompt_compiler.py`)
- `compile_prompt(concept: dict, spec, global_fields: dict=None)` (function, `modules/ccf/prompt_compiler.py`)
- `scan(concept_id: str, icon_description: str, semantic_avoid: list=None)` (function, `modules/ccf/trademark_scanner.py`)

### Dependencies
`__future__`, `json`, `re`, `dataclasses`, `typing`, `abc`, `os`, `time`, `urllib`, `hashlib`, `difflib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
