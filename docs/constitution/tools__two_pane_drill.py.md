# Constitution -- `tools/two_pane_drill.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `run_dir(runid: str)`
- `manifest_path(runid: str)`
- `read_manifest(runid: str)`
- `write_manifest(runid: str, data: dict)`
- `drill_env(runid: str)`
- `probe()`
- `arm(runid: str, pane: str, timeout: float)`
- `fire(runid: str, pane: str, timeout: float)`
- `observe(runid: str, pane: str)`
- `main(argv=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
