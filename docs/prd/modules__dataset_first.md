# PRD (Tier 1 -- Standard Task) -- `modules/dataset_first`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Dataset First Protocol (DFP) -- the Knowledge-Necessity axis of Claude Power Pack.

**Files:** 6  ·  **LOC:** 1048  ·  **Public symbols:** 22

### Public interface
- `ProtocolCalibrationRecord` (class, `modules/dataset_first/calibrator.py`)
- `calibrate(repo_root: Path | str | None=None, window: str='all')` (function, `modules/dataset_first/calibrator.py`)
- `thresholds()` (function, `modules/dataset_first/calibrator.py`)
- `Signal` (class, `modules/dataset_first/classifier.py`)
- `ProjectClassification` (class, `modules/dataset_first/classifier.py`)
- `classify(description: str, name: str='', cwd: Path | str | None=None, *, reversibility: str | None=None)` (function, `modules/dataset_first/classifier.py`)
- `KnowledgeSufficiencyVerdict` (class, `modules/dataset_first/knowledge_sufficiency.py`)
- `evaluate(description: str, name: str='', *, repo: str='claude-power-pack', reversibility: str | None=None)` (function, `modules/dataset_first/knowledge_sufficiency.py`)
- `ImmutableDenominator(Exception)` (class, `modules/dataset_first/manifest.py`)
- `FabricationStandard` (class, `modules/dataset_first/manifest.py`)
- `Certification` (class, `modules/dataset_first/manifest.py`)
- `KnowledgeInfrastructureManifest` (class, `modules/dataset_first/manifest.py`)
- `load(path: Path | str)` (function, `modules/dataset_first/manifest.py`)
- `save(m: KnowledgeInfrastructureManifest, path: Path | str)` (function, `modules/dataset_first/manifest.py`)
- `Prediction` (class, `modules/dataset_first/necessity_record.py`)
- `Outcome` (class, `modules/dataset_first/necessity_record.py`)
- `Override` (class, `modules/dataset_first/necessity_record.py`)
- `DatasetNecessityRecord` (class, `modules/dataset_first/necessity_record.py`)
- `ledger_path(repo_root: Path | str | None=None)` (function, `modules/dataset_first/necessity_record.py`)
- `record(subject: str, verdict: str, decided: str, score: int, *, prediction: Prediction | None=None, override: Override | None=None, missing: list | None=None, rationale: str='', repo_root: Path | str | None=None)` (function, `modules/dataset_first/necessity_record.py`)
- `read_all(repo_root: Path | str | None=None)` (function, `modules/dataset_first/necessity_record.py`)
- `admissible(repo_root: Path | str | None=None)` (function, `modules/dataset_first/necessity_record.py`)

### Dependencies
`__future__`, `sys`, `dataclasses`, `pathlib`, `hashlib`, `re`, `json`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
