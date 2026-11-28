# Architecture Spec -- `skills/android-reverse-engineering/core/recover_kotlin_names.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> recover_kotlin_names.py -- Rebuild an (obfuscated -> real) class-name map

**Files:** 1  ·  **LOC:** 193  ·  **Public symbols:** 3

### Public interface
- `recover(src: str)` (function, `skills/android-reverse-engineering/core/recover_kotlin_names.py`)
- `write_outputs(out: str, mapping: dict[str, str], file_real: dict[str, str])` (function, `skills/android-reverse-engineering/core/recover_kotlin_names.py`)
- `main(argv: list[str] | None=None)` (function, `skills/android-reverse-engineering/core/recover_kotlin_names.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `sys`, `collections`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
