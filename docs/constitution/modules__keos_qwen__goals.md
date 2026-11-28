# Constitution -- `modules/keos_qwen/goals`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `say(msg: str)`
- `utc_now()`
- `sha256_text(s: str)`
- `sha256_file(p: Path)`
- `write_json_atomic(path: Path, payload: dict)`
- `load_goal(path: Path)`
- `parse_attempt_line(stdout: str, stderr: str)`
- `run_attempt(goal: dict, env_identity: dict)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
