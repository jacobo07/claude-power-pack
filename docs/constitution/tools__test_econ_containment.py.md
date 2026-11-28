# Constitution -- `tools/test_econ_containment.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev)`
- `led(goal)`
- `journal(goal)`
- `bind(sid, goal, source='explicit')`
- `admit(e, sid, prompt, cwd)`
- `exhaust(goal, sid, cap=1000)`
- `g_ledger(e)`
- `g_guard(e)`
- `g_admission(e)`
- `g_detach(e)`
- `g_successor(e)`
- `g_raise(e)`
- `g_roles(e)`
- `ups_standalone_timeouts(settings: dict)`
- `chain_has_admission(src: str)`
- `g_wiring(e)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
