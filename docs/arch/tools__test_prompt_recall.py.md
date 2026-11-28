# Architecture Spec -- `tools/test_prompt_recall.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-RECALL-* gates for Prompt Recall and the memory catalog (vault/specs/prompt-recall.md).

**Files:** 1  ·  **LOC:** 189  ·  **Public symbols:** 4

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_prompt_recall.py`)
- `mem(name, desc, body)` (function, `tools/test_prompt_recall.py`)
- `build_corpus(d: Path)` (function, `tools/test_prompt_recall.py`)
- `main()` (function, `tools/test_prompt_recall.py`)

### Dependencies
`__future__`, `json`, `os`, `subprocess`, `sys`, `tempfile`, `time`, `pathlib`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
