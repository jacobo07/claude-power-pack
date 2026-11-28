# PRD (Tier 1 -- Standard Task) -- `skills/android-reverse-engineering/core/lookup_name.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> lookup_name.py -- Query the mapping produced by recover_kotlin_names.py.

**Files:** 1  ·  **LOC:** 143  ·  **Public symbols:** 6

### Public interface
- `load(mapping_dir: str)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)
- `search(reverse: dict[str, list[str]], query: str)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)
- `by_obf(mapping: dict[str, str], reverse: dict[str, list[str]], obf: str)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)
- `by_pkg(reverse: dict[str, list[str]], pkg: str)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)
- `grep_annotated(mapping: dict[str, str], pattern: str, sources: str)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)
- `main(argv: list[str] | None=None)` (function, `skills/android-reverse-engineering/core/lookup_name.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `sys`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
