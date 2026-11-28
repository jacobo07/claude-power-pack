# Constitution -- `tools/test_agent_run_accounting.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev)`
- `guarded_record(kind, payload, *, state_dir=None, now=None)`
- `Capture`
- `events(name: str)`
- `result_of(evs: list)`
- `stream(evs: list, sid: str | None=None)`
- `Replay`
- `usage_contract()`
- `run_paths(t: Path)`
- `audit_gates(t: Path, evs: list, mission: str)`
- `resolve_first(t: Path)`
- `shutil_copy(src: Path, dst: Path)`
- `metrics(t: Path)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
