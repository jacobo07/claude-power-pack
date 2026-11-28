# Constitution -- `modules/setup_os`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `SetupBacklogEntry`
- `generate_backlog(path: str | None=None)`
- `recommend(path: str | None=None)`
- `render(entries: list[SetupBacklogEntry])`
- `main(argv: list[str] | None=None)`
- `DriftItem`
- `DriftReport`
- `snapshot(path: str | Path | None=None)`
- `write_baseline(path: str | Path, baseline_file: str | Path)`
- `detect_drift(path: str | Path, baseline: dict | str | Path)`
- `render(report: DriftReport)`
- `main(argv: list[str] | None=None)`
- `Node`
- `Edge`
- `Graph`
- `architecture_graph(profile: ProjectProfile)`
- `capability_demand_graph(profile: ProjectProfile)`
- `human_dependency_map(profile: ProjectProfile)`
- `risk_topology(profile: ProjectProfile)`
- `detect_runtime(profile: ProjectProfile)`
- `available_evidence(profile: ProjectProfile)`
- `held_scopes(profile: ProjectProfile)`
- `to_mission_context(profile: ProjectProfile, description: str='', budget_pressure: bool=False)`
- `emit_all(profile: ProjectProfile)`
- `summarize(emitted: dict)`
- `main(argv: list[str] | None=None)`
- `profile_path_for(cwd: str | Path, profiles_dir: Path | None=None)`
- `has_profile(cwd: str | Path, profiles_dir: Path | None=None)`
- `save_profile(cwd: str | Path, profile_dict: dict, profiles_dir: Path | None=None)`
- `load_profile(cwd: str | Path, profiles_dir: Path | None=None)`
- `Recommendation`
- `analyze(profile: ProjectProfile)`
- `analyze_path(path: str | None=None)`
- `render(recs: list[Recommendation])`
- `main(argv: list[str] | None=None)`
- `Source(str, Enum)`
- `Field`
- `ProjectProfile`
- `scan(path: str | Path | None=None)`
- `summarize(p: ProjectProfile)`
- `main(argv: list[str] | None=None)`
- `InstallStep`
- `InstallPlan`
- `dry_run(recommendations: list[Recommendation], root: str | Path | None=None)`
- `dry_run_path(root: str | None=None)`
- `render(plan: InstallPlan)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
