# Architecture Spec -- `skills/android-reverse-engineering/core/lookup_name.py`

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

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
