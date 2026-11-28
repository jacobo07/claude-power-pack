# Architecture Spec -- `modules/keos_qwen/score`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Scoring for the KEOS-Qwen corpus.

**Files:** 2  ·  **LOC:** 339  ·  **Public symbols:** 9

### Public interface
- `strip_fence(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_same_tick(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_unqualified_import(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_invented_api(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_format_adherence(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_silent_constraints(text: str)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `self_test()` (function, `modules/keos_qwen/score/score_corpus.py`)
- `score_dir(root: Path)` (function, `modules/keos_qwen/score/score_corpus.py`)
- `main()` (function, `modules/keos_qwen/score/score_corpus.py`)

### Dependencies
`__future__`, `argparse`, `json`, `re`, `sys`, `collections`, `pathlib`

### Module type
- package
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
