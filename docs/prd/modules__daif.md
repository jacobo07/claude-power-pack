# PRD (Tier 1 -- Standard Task) -- `modules/daif`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> DAIF runtime — the executable half of the D2A Institutional Fabric corpus.

**Files:** 6  ·  **LOC:** 1538  ·  **Public symbols:** 22

### Public interface
- `Constraint` (class, `modules/daif/constraint_extractor.py`)
- `extract_constraints(project_path: str | Path, include_global: bool=True)` (function, `modules/daif/constraint_extractor.py`)
- `main(argv: list[str] | None=None)` (function, `modules/daif/constraint_extractor.py`)
- `Obligation` (class, `modules/daif/obligation_extractor.py`)
- `extract_obligations(session_path: str | Path)` (function, `modules/daif/obligation_extractor.py`)
- `main(argv: list[str] | None=None)` (function, `modules/daif/obligation_extractor.py`)
- `read_package(package_path: str | Path)` (function, `modules/daif/resume_reader.py`)
- `main(argv: list[str] | None=None)` (function, `modules/daif/resume_reader.py`)
- `compile_session(project_path: str | Path, session_path: str | Path)` (function, `modules/daif/session_continuity_compiler.py`)
- `write_package(package: dict[str, Any], project_path: str | Path, out: str | Path | None=None)` (function, `modules/daif/session_continuity_compiler.py`)
- `main(argv: list[str] | None=None)` (function, `modules/daif/session_continuity_compiler.py`)
- `ArmResult` (class, `modules/daif/two_arm_trial.py`)
- `TrialResult` (class, `modules/daif/two_arm_trial.py`)
- `session_source_text(session_path: Path)` (function, `modules/daif/two_arm_trial.py`)
- `ungrounded_citations(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])` (function, `modules/daif/two_arm_trial.py`)
- `adjudicate_clause_3(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])` (function, `modules/daif/two_arm_trial.py`)
- `adjudicate_clause_4(parsed: dict[str, Any])` (function, `modules/daif/two_arm_trial.py`)
- `adjudicate_invention(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])` (function, `modules/daif/two_arm_trial.py`)
- `measure_session_overhead()` (function, `modules/daif/two_arm_trial.py`)
- `run_trial(session_path: str | Path, overhead: int | None=None)` (function, `modules/daif/two_arm_trial.py`)
- `write_trial(result: TrialResult, out: str | Path | None=None)` (function, `modules/daif/two_arm_trial.py`)
- `main(argv: list[str] | None=None)` (function, `modules/daif/two_arm_trial.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `re`, `sys`, `dataclasses`, `pathlib`, `typing`, `subprocess`, `datetime`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
