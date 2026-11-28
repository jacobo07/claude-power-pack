# Constitution -- `tools/kresume_courier.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ancestor_pids(pid: int)`
- `resolve(predecessor: str, ancestors: set[int] | None=None)`
- `find_process(predecessor: str, ancestors: set[int] | None=None)`
- `arm_once(successor: str, cwd: str, transcript: str)`
- `arm(successor: str, cwd: str, transcript: str)`
- `successor_transcript(predecessor_transcript: str, successor: str)`
- `run(predecessor: str, cwd: str, transcript: str, registry_file: str='', identity: str='')`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
