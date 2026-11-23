# Constitution -- `tools/host_installer_gates_safety.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `tracer_skill()`
- `base_repo()`
- `new_env(repo=None)`
- `cli(env, *flags, repo=None)`
- `tree(ch)`
- `digest(t: dict)`
- `mtimes(ch)`
- `manifest(ch)`
- `mutant_repo(g: str, label: str, fname: str, old: str, new: str)`
- `child(repo, ch, home, body: str)`
- `writes_under(recs, ch)`
- `gate_manifest()`
- `gate_idempotent()`
- `gate_rollback()`
- `gate_drift()`
- `gate_atomic()`
- `gate_configblock()`
- `gate_authguard()`
- `gate_noclaudewrite()`
- `gate_subset()`
- `gate_ps1()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
