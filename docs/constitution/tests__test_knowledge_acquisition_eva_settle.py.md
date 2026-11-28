# Constitution -- `tests/test_knowledge_acquisition_eva_settle.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `FakeNode`
- `FakeComposer`
- `FakeFrame`
- `make_adapter(composer)`
- `fast_clock(monkeypatch)`
- `test_quiet_node_with_locked_composer_is_not_settled()`
- `test_quiet_node_with_unlocked_composer_settles()`
- `test_await_composer_returns_once_unlocked()`
- `test_composer_that_never_unlocks_is_an_adapter_error(monkeypatch)`
- `test_version_records_the_new_gate()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
