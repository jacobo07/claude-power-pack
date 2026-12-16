# Constitution -- `modules/durable_job/adapters`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Capability`
- `count_pass(rows)`
- `Submission`
- `Adapter(abc.ABC)`
- `CarrierAdapter(Adapter)`
- `LocalAdapter(Adapter)`
- `session_defaults(extra: dict | None=None)`
- `ManagedAgentsAdapter(Adapter)`
- `escape(text: str)`
- `block(tool_use_id: str, content: str, status: str | None=None, *, is_error: bool | None=None)`
- `merge_result(existing: dict | None, existing_kind: str | None, new: dict, new_kind: str)`
- `wait_tool(max_wait_seconds: int | None)`
- `make_live_transport(client_factory=None)`
- `MessagesAsyncLoop`
- `MessagesAsyncAdapter(Adapter)`
- `RemoteLinkError(Exception)`
- `RemoteFetchRefused(Exception)`
- `validate_host(host: str)`
- `validate_root(root: str)`
- `RemoteConfig`
- `job_dir(root: str, job_id: str, fence: int)`
- `quoted_command(argv)`
- `RemoteOps(abc.ABC)`
- `SshOps(RemoteOps)`
- `RemoteLaunchFailed(Exception)`
- `RemoteAdapter(Adapter)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
