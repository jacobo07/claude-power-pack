# Constitution -- `modules/keos_qwen/experiments`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `sysmsg(*rules: str)`
- `build_arms(rules: dict)`
- `messages_for(arm: dict)`
- `post(messages: list[dict], timeout: int)`
- `score_over_trigger(text: str)`
- `main()`
- `sha256_file(p: Path)`
- `find_rule(path: Path, number: str)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
