# Constitution -- `tools/test_self_improve_unattended.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `gate(name, ok, detail='')`
- `g(repo, *args, check=True)`
- `cand(key='re-reads', kind='re-reads', score=50.0, **extra)`
- `World`
- `changes_with(w, status)`
- `t_apply()`
- `t_failing_first(drill=False)`
- `t_claim_not_evidence()`
- `t_diff_refused(drill=False)`
- `t_admission(drill=False)`
- `t_integrity(drill=False)`
- `t_kill()`
- `t_never_kinds()`
- `t_dirty_then_retry()`
- `t_rectify_gate()`
- `t_rectify_not_ours()`
- `t_rectify_measure()`
- `t_pure()`
- `t_dangerous_and_judge()`
- `t_tamper(drill=False)`
- `t_wrong_branch()`
- `t_flaky_not_reverted()`
- `t_dry_run_no_git()`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
