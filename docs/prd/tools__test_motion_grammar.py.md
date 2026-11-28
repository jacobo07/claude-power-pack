# PRD (Tier 1 -- Standard Task) -- `tools/test_motion_grammar.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Done-gate for motion grammar (V-MGRAM-*): reference -> pattern -> decision -> render.

**Files:** 1  ·  **LOC:** 589  ·  **Public symbols:** 20

### Public interface
- `check(gate, cond, evidence, diagnostic)` (function, `tools/test_motion_grammar.py`)
- `ids(r)` (function, `tools/test_motion_grammar.py`)
- `pred_positive(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_discriminates(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_contract_discriminates(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_abstain(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_exclusion(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_reduced_motion_floor(resolve)` (function, `tools/test_motion_grammar.py`)
- `pred_unassessed(resolve)` (function, `tools/test_motion_grammar.py`)
- `mutant_everything_applies(experience, surface, corpus_dir=mp.CORPUS_DIR)` (function, `tools/test_motion_grammar.py`)
- `mutant_ignores_floors(experience, surface, corpus_dir=mp.CORPUS_DIR)` (function, `tools/test_motion_grammar.py`)
- `lane_corpus()` (function, `tools/test_motion_grammar.py`)
- `lane_decision()` (function, `tools/test_motion_grammar.py`)
- `lane_rank_drift()` (function, `tools/test_motion_grammar.py`)
- `lane_gate()` (function, `tools/test_motion_grammar.py`)
- `lane_hook()` (function, `tools/test_motion_grammar.py`)
- `lane_provenance(served)` (function, `tools/test_motion_grammar.py`)
- `lane_mutation()` (function, `tools/test_motion_grammar.py`)
- `lane_production(evidence_dir)` (function, `tools/test_motion_grammar.py`)
- `main(argv=None)` (function, `tools/test_motion_grammar.py`)

### Dependencies
`__future__`, `json`, `os`, `re`, `shutil`, `statistics`, `subprocess`, `sys`, `tempfile`, `time`, `uuid`, `tools`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
