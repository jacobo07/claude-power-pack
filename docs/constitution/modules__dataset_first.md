# Constitution -- `modules/dataset_first`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ProtocolCalibrationRecord`
- `calibrate(repo_root: Path | str | None=None, window: str='all')`
- `thresholds()`
- `Signal`
- `ProjectClassification`
- `classify(description: str, name: str='', cwd: Path | str | None=None, *, reversibility: str | None=None)`
- `KnowledgeSufficiencyVerdict`
- `evaluate(description: str, name: str='', *, repo: str='claude-power-pack', reversibility: str | None=None)`
- `ImmutableDenominator(Exception)`
- `FabricationStandard`
- `Certification`
- `KnowledgeInfrastructureManifest`
- `load(path: Path | str)`
- `save(m: KnowledgeInfrastructureManifest, path: Path | str)`
- `Prediction`
- `Outcome`
- `Override`
- `DatasetNecessityRecord`
- `ledger_path(repo_root: Path | str | None=None)`
- `record(subject: str, verdict: str, decided: str, score: int, *, prediction: Prediction | None=None, override: Override | None=None, missing: list | None=None, rationale: str='', repo_root: Path | str | None=None)`
- `read_all(repo_root: Path | str | None=None)`
- `admissible(repo_root: Path | str | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
