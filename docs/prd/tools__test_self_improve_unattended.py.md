# PRD (Tier 1 -- Standard Task) -- `tools/test_self_improve_unattended.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-SIU-* gates for the autonomous self-improve loop (spec: vault/specs/self-improve-unattended.md).

**Files:** 1  ·  **LOC:** 551  ·  **Public symbols:** 24

### Public interface
- `gate(name, ok, detail='')` (function, `tools/test_self_improve_unattended.py`)
- `g(repo, *args, check=True)` (function, `tools/test_self_improve_unattended.py`)
- `cand(key='re-reads', kind='re-reads', score=50.0, **extra)` (function, `tools/test_self_improve_unattended.py`)
- `World` (class, `tools/test_self_improve_unattended.py`)
- `changes_with(w, status)` (function, `tools/test_self_improve_unattended.py`)
- `t_apply()` (function, `tools/test_self_improve_unattended.py`)
- `t_failing_first(drill=False)` (function, `tools/test_self_improve_unattended.py`)
- `t_claim_not_evidence()` (function, `tools/test_self_improve_unattended.py`)
- `t_diff_refused(drill=False)` (function, `tools/test_self_improve_unattended.py`)
- `t_admission(drill=False)` (function, `tools/test_self_improve_unattended.py`)
- `t_integrity(drill=False)` (function, `tools/test_self_improve_unattended.py`)
- `t_kill()` (function, `tools/test_self_improve_unattended.py`)
- `t_never_kinds()` (function, `tools/test_self_improve_unattended.py`)
- `t_dirty_then_retry()` (function, `tools/test_self_improve_unattended.py`)
- `t_rectify_gate()` (function, `tools/test_self_improve_unattended.py`)
- `t_rectify_not_ours()` (function, `tools/test_self_improve_unattended.py`)
- `t_rectify_measure()` (function, `tools/test_self_improve_unattended.py`)
- `t_pure()` (function, `tools/test_self_improve_unattended.py`)
- `t_dangerous_and_judge()` (function, `tools/test_self_improve_unattended.py`)
- `t_tamper(drill=False)` (function, `tools/test_self_improve_unattended.py`)
- `t_wrong_branch()` (function, `tools/test_self_improve_unattended.py`)
- `t_flaky_not_reverted()` (function, `tools/test_self_improve_unattended.py`)
- `t_dry_run_no_git()` (function, `tools/test_self_improve_unattended.py`)
- `main()` (function, `tools/test_self_improve_unattended.py`)

### Dependencies
`__future__`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `self_improve_guard`, `self_improve_policy`, `self_improve_unattended`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
