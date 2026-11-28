# PRD (Tier 1 -- Standard Task) -- `modules/keos_qwen/probe`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Measurements that answer a question, as opposed to gates that defend one.

**Files:** 2  ·  **LOC:** 326  ·  **Public symbols:** 5

### Public interface
- `build_fixture(depth: int, filler_words: int, rng: random.Random)` (function, `modules/keos_qwen/probe/agentic_loop.py`)
- `post(payload: dict, timeout: int)` (function, `modules/keos_qwen/probe/agentic_loop.py`)
- `run(depth: int, max_turns: int, filler_words: int, ctx_ceiling: int, timeout: int, seed: int | None)` (function, `modules/keos_qwen/probe/agentic_loop.py`)
- `finish(verdict, detail, turns, secret, submitted, reads, depth)` (function, `modules/keos_qwen/probe/agentic_loop.py`)
- `main()` (function, `modules/keos_qwen/probe/agentic_loop.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `random`, `re`, `string`, `sys`, `time`, `urllib`, `datetime`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
