# Architecture Spec -- `modules/keos_qwen/experiments`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Bounded experiments against the pinned local model.

**Files:** 3  ·  **LOC:** 434  ·  **Public symbols:** 9

### Public interface
- `sysmsg(*rules: str)` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `build_arms(rules: dict)` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `messages_for(arm: dict)` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `post(messages: list[dict], timeout: int)` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `score_over_trigger(text: str)` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `main()` (function, `modules/keos_qwen/experiments/bukkit_placement.py`)
- `sha256_file(p: Path)` (function, `modules/keos_qwen/experiments/extract_rules.py`)
- `find_rule(path: Path, number: str)` (function, `modules/keos_qwen/experiments/extract_rules.py`)
- `main()` (function, `modules/keos_qwen/experiments/extract_rules.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `os`, `sys`, `time`, `urllib`, `datetime`, `pathlib`, `re`

### Module type
- package
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
