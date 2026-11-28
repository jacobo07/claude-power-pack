# PRD (Tier 1 -- Standard Task) -- `tools/test_keos_qwen_fire.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-gates for the goal-firing executable that systemd unit B runs.

**Files:** 1  ·  **LOC:** 338  ·  **Public symbols:** 7

### Public interface
- `ok(gate: str, evidence: str)` (function, `tools/test_keos_qwen_fire.py`)
- `bad(gate: str, why: str)` (function, `tools/test_keos_qwen_fire.py`)
- `check(gate: str, cond: bool, evidence: str, why: str)` (function, `tools/test_keos_qwen_fire.py`)
- `fresh_root(tag: str)` (function, `tools/test_keos_qwen_fire.py`)
- `queue_goal(gid: str, prompt: str='say PONG', **extra)` (function, `tools/test_keos_qwen_fire.py`)
- `clear_queue()` (function, `tools/test_keos_qwen_fire.py`)
- `run_main(argv)` (function, `tools/test_keos_qwen_fire.py`)

### Dependencies
`__future__`, `io`, `json`, `os`, `sys`, `tempfile`, `contextlib`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
