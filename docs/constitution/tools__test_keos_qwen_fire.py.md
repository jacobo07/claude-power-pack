# Constitution -- `tools/test_keos_qwen_fire.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ok(gate: str, evidence: str)`
- `bad(gate: str, why: str)`
- `check(gate: str, cond: bool, evidence: str, why: str)`
- `fresh_root(tag: str)`
- `queue_goal(gid: str, prompt: str='say PONG', **extra)`
- `clear_queue()`
- `run_main(argv)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
