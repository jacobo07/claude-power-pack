# Constitution -- `tools/test_s9_redteam.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate: str, cond, ev: str='')`
- `sha(p)`
- `run(cid: int)`
- `sub(cid: int, name: str)`
- `gate_registry()`
- `gate_closed_set()`
- `gate_judge()`
- `gate_readonly()`
- `gate_patch_restored()`
- `gate_c14()`
- `gate_c10()`
- `gate_c7()`
- `gate_c8()`
- `gate_c4()`
- `gate_c9()`
- `gate_c11()`
- `gate_c6()`
- `gate_c13()`
- `gate_c15()`
- `gate_c12()`
- `gate_c3()`
- `gate_c5()`
- `gate_c1()`
- `gate_c2()`
- `gate_allattacked()`
- `gate_reuse()`
- `gate_pin()`
- `gate_det()`
- `gate_repro()`
- `make_variant(mid: str, subs: list)`
- `using(mod)`
- `run_groups(names)`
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
