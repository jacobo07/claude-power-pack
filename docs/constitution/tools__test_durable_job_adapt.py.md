# Constitution -- `tools/test_durable_job_adapt.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `gate(name)`
- `store()`
- `dead(pid: int)`
- `mid()`
- `tool_use(tid, name, inp=None)`
- `resp(stop, *blocks)`
- `Recorded`
- `slow(inp)`
- `make_loop(tr, **kw)`
- `results_of(body, idx=-1)`
- `job_state(jid)`
- `msg1()`
- `msg2()`
- `msg3()`
- `msg4()`
- `msg5()`
- `msg6()`
- `msg7()`
- `msg8()`
- `msg9()`
- `msg10()`
- `msg_cap()`
- `ma_contract()`
- `ma_live()`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
