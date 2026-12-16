# PRD (Tier 2 -- Feature / System Task) -- `modules/durable_job/adapters`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Execution adapters for durable jobs (UAEF W3). See base.py for the contract.

**Files:** 7  ·  **LOC:** 1298  ·  **Public symbols:** 26

### Public interface
- `Capability` (class, `modules/durable_job/adapters/base.py`)
- `count_pass(rows)` (function, `modules/durable_job/adapters/base.py`)
- `Submission` (class, `modules/durable_job/adapters/base.py`)
- `Adapter(abc.ABC)` (class, `modules/durable_job/adapters/base.py`)
- `CarrierAdapter(Adapter)` (class, `modules/durable_job/adapters/carrier.py`)
- `LocalAdapter(Adapter)` (class, `modules/durable_job/adapters/local.py`)
- `session_defaults(extra: dict | None=None)` (function, `modules/durable_job/adapters/managed_agents.py`)
- `ManagedAgentsAdapter(Adapter)` (class, `modules/durable_job/adapters/managed_agents.py`)
- `escape(text: str)` (function, `modules/durable_job/adapters/messages_async.py`)
- `block(tool_use_id: str, content: str, status: str | None=None, *, is_error: bool | None=None)` (function, `modules/durable_job/adapters/messages_async.py`)
- `merge_result(existing: dict | None, existing_kind: str | None, new: dict, new_kind: str)` (function, `modules/durable_job/adapters/messages_async.py`)
- `wait_tool(max_wait_seconds: int | None)` (function, `modules/durable_job/adapters/messages_async.py`)
- `make_live_transport(client_factory=None)` (function, `modules/durable_job/adapters/messages_async.py`)
- `MessagesAsyncLoop` (class, `modules/durable_job/adapters/messages_async.py`)
- `MessagesAsyncAdapter(Adapter)` (class, `modules/durable_job/adapters/messages_async.py`)
- `RemoteLinkError(Exception)` (class, `modules/durable_job/adapters/remote.py`)
- `RemoteFetchRefused(Exception)` (class, `modules/durable_job/adapters/remote.py`)
- `validate_host(host: str)` (function, `modules/durable_job/adapters/remote.py`)
- `validate_root(root: str)` (function, `modules/durable_job/adapters/remote.py`)
- `RemoteConfig` (class, `modules/durable_job/adapters/remote.py`)
- `job_dir(root: str, job_id: str, fence: int)` (function, `modules/durable_job/adapters/remote.py`)
- `quoted_command(argv)` (function, `modules/durable_job/adapters/remote.py`)
- `RemoteOps(abc.ABC)` (class, `modules/durable_job/adapters/remote.py`)
- `SshOps(RemoteOps)` (class, `modules/durable_job/adapters/remote.py`)
- `RemoteLaunchFailed(Exception)` (class, `modules/durable_job/adapters/remote.py`)
- `RemoteAdapter(Adapter)` (class, `modules/durable_job/adapters/remote.py`)

### Dependencies
`__future__`, `abc`, `dataclasses`, `shutil`, `os`, `subprocess`, `threading`, `hashlib`, `json`, `time`, `re`, `shlex`, `tempfile`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Problem: _(Owner-defined; fill in during planning.)_
- Objective (observable): _(Owner-defined; fill in during planning.)_
- Non-objectives: _(Owner-defined; fill in during planning.)_
- Users / actors: _(Owner-defined; fill in during planning.)_
- Functional requirements: _(Owner-defined; fill in during planning.)_
- Non-functional requirements: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Architecture Spec: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
