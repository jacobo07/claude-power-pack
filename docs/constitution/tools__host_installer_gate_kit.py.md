# Constitution -- `tools/host_installer_gate_kit.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `MutantNotApplicable(AssertionError)`
- `ok(gate: str, evidence: str)`
- `fail(gate: str, diagnostic: str)`
- `unmeasured(gate: str, why: str)`
- `check(gate: str, cond: bool, evidence: str, diagnostic: str)`
- `make_temp_dir(prefix: str='hi-')`
- `make_temp_home()`
- `sanitized_path(without=('claude',))`
- `run_proc(cmd, env, cwd, timeout: float=120.0)`
- `run_cli(args, env_overrides=None, path=None, home=None, script=None, cwd=None, timeout: float=120.0)`
- `home_precondition(home: Path)`
- `run_child_code(code: str, cwd: Path, home: Path, timeout: float=120.0)`
- `tree_snapshot(root)`
- `snapshot(home)`
- `apply_mutation(base: Path, rel: str, old: str, new: str)`
- `make_temp_repo(mutate=None)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
