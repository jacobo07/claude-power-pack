# Constitution -- `modules/keos_qwen/probe`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `build_fixture(depth: int, filler_words: int, rng: random.Random)`
- `post(payload: dict, timeout: int)`
- `run(depth: int, max_turns: int, filler_words: int, ctx_ceiling: int, timeout: int, seed: int | None)`
- `finish(verdict, detail, turns, secret, submitted, reads, depth)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
