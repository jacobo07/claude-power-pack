# Constitution -- `modules/daif`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Constraint`
- `extract_constraints(project_path: str | Path, include_global: bool=True)`
- `main(argv: list[str] | None=None)`
- `Obligation`
- `extract_obligations(session_path: str | Path)`
- `main(argv: list[str] | None=None)`
- `read_package(package_path: str | Path)`
- `main(argv: list[str] | None=None)`
- `compile_session(project_path: str | Path, session_path: str | Path)`
- `write_package(package: dict[str, Any], project_path: str | Path, out: str | Path | None=None)`
- `main(argv: list[str] | None=None)`
- `ArmResult`
- `TrialResult`
- `session_source_text(session_path: Path)`
- `ungrounded_citations(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])`
- `adjudicate_clause_3(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])`
- `adjudicate_clause_4(parsed: dict[str, Any])`
- `adjudicate_invention(parsed: dict[str, Any], pack_ids: set[str], pack_texts: list[str], pack_wordsets: list[set[str]])`
- `measure_session_overhead()`
- `run_trial(session_path: str | Path, overhead: int | None=None)`
- `write_trial(result: TrialResult, out: str | Path | None=None)`
- `main(argv: list[str] | None=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
