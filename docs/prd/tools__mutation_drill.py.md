# PRD (Tier 1 -- Standard Task) -- `tools/mutation_drill.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Mutation drill on an ISOLATED copy: prove the clean copy passes, then mutate, run the test,

**Files:** 1  ·  **LOC:** 197  ·  **Public symbols:** 4

### Public interface
- `HarnessError(Exception)` (class, `tools/mutation_drill.py`)
- `gate_line(gate: str, word: str, out: str)` (function, `tools/mutation_drill.py`)
- `drill(spec: dict, timeout_s: int=900)` (function, `tools/mutation_drill.py`)
- `main(argv=None)` (function, `tools/mutation_drill.py`)

### Dependencies
`__future__`, `hashlib`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
