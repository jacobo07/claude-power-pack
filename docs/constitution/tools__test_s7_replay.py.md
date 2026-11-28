# Constitution -- `tools/test_s7_replay.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate: str, cond, ev: str='')`
- `sha(p: Path)`
- `tree_digest(d: Path)`
- `copy_host(dst: Path, *, records: list[str] | None=None, queue: bool=True)`
- `WriteProbe`
- `RES()`
- `run_replay(pin_path: Path)`
- `s3_of(res: dict)`
- `s2_of(res: dict)`
- `gate_pin()`
- `gate_readonly()`
- `gate_drift()`
- `gate_scope()`
- `gate_tracer(res: dict)`
- `gate_faithful()`
- `gate_realseam()`
- `gate_discover(res: dict)`
- `gate_slices(res: dict)`
- `gate_verdicts(res: dict)`
- `gate_nonewstate()`
- `gate_time()`
- `gate_idle(res: dict)`
- `gate_s8()`
- `gate_report(res: dict)`
- `gate_fc06(res: dict)`
- `gate_mutants(res: dict)`
- `gate_seeded_apart(res: dict)`
- `gate_negcontrols()`
- `make_variant(mid: str, subs: list)`
- `using(mod, path)`
- `run_groups(names)`
- `run_mutation(mid: str, groups)`
- `drills(base: dict, group_of: dict)`
- `drill_control(base: dict, group_of: dict)`
- `map_gate(names: list)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
