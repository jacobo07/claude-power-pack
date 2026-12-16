# PRD (Tier 1 -- Standard Task) -- `tools/test_durable_job_adapt.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DJ-ADAPT-* gates (UAEF W3, plan 04-01): adapter contract, local adapter, carrier adapter.

**Files:** 1  ·  **LOC:** 547  ·  **Public symbols:** 25

### Public interface
- `gate(name)` (function, `tools/test_durable_job_adapt.py`)
- `store()` (function, `tools/test_durable_job_adapt.py`)
- `dead(pid: int)` (function, `tools/test_durable_job_adapt.py`)
- `mid()` (function, `tools/test_durable_job_adapt.py`)
- `tool_use(tid, name, inp=None)` (function, `tools/test_durable_job_adapt.py`)
- `resp(stop, *blocks)` (function, `tools/test_durable_job_adapt.py`)
- `Recorded` (class, `tools/test_durable_job_adapt.py`)
- `slow(inp)` (function, `tools/test_durable_job_adapt.py`)
- `make_loop(tr, **kw)` (function, `tools/test_durable_job_adapt.py`)
- `results_of(body, idx=-1)` (function, `tools/test_durable_job_adapt.py`)
- `job_state(jid)` (function, `tools/test_durable_job_adapt.py`)
- `msg1()` (function, `tools/test_durable_job_adapt.py`)
- `msg2()` (function, `tools/test_durable_job_adapt.py`)
- `msg3()` (function, `tools/test_durable_job_adapt.py`)
- `msg4()` (function, `tools/test_durable_job_adapt.py`)
- `msg5()` (function, `tools/test_durable_job_adapt.py`)
- `msg6()` (function, `tools/test_durable_job_adapt.py`)
- `msg7()` (function, `tools/test_durable_job_adapt.py`)
- `msg8()` (function, `tools/test_durable_job_adapt.py`)
- `msg9()` (function, `tools/test_durable_job_adapt.py`)
- `msg10()` (function, `tools/test_durable_job_adapt.py`)
- `msg_cap()` (function, `tools/test_durable_job_adapt.py`)
- `ma_contract()` (function, `tools/test_durable_job_adapt.py`)
- `ma_live()` (function, `tools/test_durable_job_adapt.py`)
- `main()` (function, `tools/test_durable_job_adapt.py`)

### Dependencies
`__future__`, `os`, `sys`, `tempfile`, `threading`, `time`, `pathlib`, `psutil`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
