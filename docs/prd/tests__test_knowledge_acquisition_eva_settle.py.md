# PRD (Tier 1 -- Standard Task) -- `tests/test_knowledge_acquisition_eva_settle.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> The settle gate needs EVA's composer unlocked, not only a quiet node.

**Files:** 1  ·  **LOC:** 103  ·  **Public symbols:** 10

### Public interface
- `FakeNode` (class, `tests/test_knowledge_acquisition_eva_settle.py`)
- `FakeComposer` (class, `tests/test_knowledge_acquisition_eva_settle.py`)
- `FakeFrame` (class, `tests/test_knowledge_acquisition_eva_settle.py`)
- `make_adapter(composer)` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `fast_clock(monkeypatch)` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `test_quiet_node_with_locked_composer_is_not_settled()` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `test_quiet_node_with_unlocked_composer_settles()` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `test_await_composer_returns_once_unlocked()` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `test_composer_that_never_unlocks_is_an_adapter_error(monkeypatch)` (function, `tests/test_knowledge_acquisition_eva_settle.py`)
- `test_version_records_the_new_gate()` (function, `tests/test_knowledge_acquisition_eva_settle.py`)

### Dependencies
`pytest`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
