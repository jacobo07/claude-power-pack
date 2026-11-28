# PRD (Tier 1 -- Standard Task) -- `modules/setup_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> CPP Setup OS -- BL-SETUP-OS-001 (Sprint 3).

**Files:** 8  ·  **LOC:** 1459  ·  **Public symbols:** 47

### Public interface
- `SetupBacklogEntry` (class, `modules/setup_os/backlog_generator.py`)
- `generate_backlog(path: str | None=None)` (function, `modules/setup_os/backlog_generator.py`)
- `recommend(path: str | None=None)` (function, `modules/setup_os/backlog_generator.py`)
- `render(entries: list[SetupBacklogEntry])` (function, `modules/setup_os/backlog_generator.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/backlog_generator.py`)
- `DriftItem` (class, `modules/setup_os/drift_detector.py`)
- `DriftReport` (class, `modules/setup_os/drift_detector.py`)
- `snapshot(path: str | Path | None=None)` (function, `modules/setup_os/drift_detector.py`)
- `write_baseline(path: str | Path, baseline_file: str | Path)` (function, `modules/setup_os/drift_detector.py`)
- `detect_drift(path: str | Path, baseline: dict | str | Path)` (function, `modules/setup_os/drift_detector.py`)
- `render(report: DriftReport)` (function, `modules/setup_os/drift_detector.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/drift_detector.py`)
- `Node` (class, `modules/setup_os/graph.py`)
- `Edge` (class, `modules/setup_os/graph.py`)
- `Graph` (class, `modules/setup_os/graph.py`)
- `architecture_graph(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `capability_demand_graph(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `human_dependency_map(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `risk_topology(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `detect_runtime(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `available_evidence(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `held_scopes(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `to_mission_context(profile: ProjectProfile, description: str='', budget_pressure: bool=False)` (function, `modules/setup_os/graph.py`)
- `emit_all(profile: ProjectProfile)` (function, `modules/setup_os/graph.py`)
- `summarize(emitted: dict)` (function, `modules/setup_os/graph.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/graph.py`)
- `profile_path_for(cwd: str | Path, profiles_dir: Path | None=None)` (function, `modules/setup_os/registry.py`)
- `has_profile(cwd: str | Path, profiles_dir: Path | None=None)` (function, `modules/setup_os/registry.py`)
- `save_profile(cwd: str | Path, profile_dict: dict, profiles_dir: Path | None=None)` (function, `modules/setup_os/registry.py`)
- `load_profile(cwd: str | Path, profiles_dir: Path | None=None)` (function, `modules/setup_os/registry.py`)
- `Recommendation` (class, `modules/setup_os/roi_analyzer.py`)
- `analyze(profile: ProjectProfile)` (function, `modules/setup_os/roi_analyzer.py`)
- `analyze_path(path: str | None=None)` (function, `modules/setup_os/roi_analyzer.py`)
- `render(recs: list[Recommendation])` (function, `modules/setup_os/roi_analyzer.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/roi_analyzer.py`)
- `Source(str, Enum)` (class, `modules/setup_os/scanner.py`)
- `Field` (class, `modules/setup_os/scanner.py`)
- `ProjectProfile` (class, `modules/setup_os/scanner.py`)
- `scan(path: str | Path | None=None)` (function, `modules/setup_os/scanner.py`)
- `summarize(p: ProjectProfile)` (function, `modules/setup_os/scanner.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/scanner.py`)
- `InstallStep` (class, `modules/setup_os/secure_installer.py`)
- `InstallPlan` (class, `modules/setup_os/secure_installer.py`)
- `dry_run(recommendations: list[Recommendation], root: str | Path | None=None)` (function, `modules/setup_os/secure_installer.py`)
- `dry_run_path(root: str | None=None)` (function, `modules/setup_os/secure_installer.py`)
- `render(plan: InstallPlan)` (function, `modules/setup_os/secure_installer.py`)
- `main(argv: list[str] | None=None)` (function, `modules/setup_os/secure_installer.py`)

### Dependencies
`scanner`, `__future__`, `dataclasses`, `roi_analyzer`, `hashlib`, `json`, `pathlib`, `argparse`, `sys`, `re`, `collections`, `enum`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
