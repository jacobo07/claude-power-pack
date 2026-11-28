# Constitution -- `modules/ccf`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `default_config()`
- `validate_config(config: dict)`
- `load_config(path: str)`
- `CreativeSpecification`
- `detect_ambiguity(fields: dict)`
- `compile_spec(brief_text: str, extra_answers: Optional[dict]=None, mood_extractor: Optional[Callable[[str], dict]]=None)`
- `ImageArtifact`
- `ModelAdapter(abc.ABC)`
- `GPTImage2Adapter(ModelAdapter)`
- `extract_semantic_avoid(icon_description: str)`
- `compile_prompt(concept: dict, spec, global_fields: dict=None)`
- `scan(concept_id: str, icon_description: str, semantic_avoid: list=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
