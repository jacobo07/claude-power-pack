# Architecture Spec -- `tools/mutation_drill.py`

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

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
