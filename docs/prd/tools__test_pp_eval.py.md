# PRD (Tier 1 -- Standard Task) -- `tools/test_pp_eval.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> PP Self-Eval gates (V-EVAL-*). Spec: vault/specs/pp-self-eval.md.

**Files:** 1  ·  **LOC:** 277  ·  **Public symbols:** 10

### Public interface
- `check(gate: str, cond: bool, detail: str='')` (function, `tools/test_pp_eval.py`)
- `sh(repo: Path, *args: str)` (function, `tools/test_pp_eval.py`)
- `commit(repo: Path, files: dict[str, str], msg: str)` (function, `tools/test_pp_eval.py`)
- `make_repo()` (function, `tools/test_pp_eval.py`)
- `s1_harvest()` (function, `tools/test_pp_eval.py`)
- `s1_drop_guard()` (function, `tools/test_pp_eval.py`)
- `s2_runner()` (function, `tools/test_pp_eval.py`)
- `s4_verdicts()` (function, `tools/test_pp_eval.py`)
- `s3_nightly(repo: Path)` (function, `tools/test_pp_eval.py`)
- `main()` (function, `tools/test_pp_eval.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
