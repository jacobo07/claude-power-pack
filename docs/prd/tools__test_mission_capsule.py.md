# PRD (Tier 1 -- Standard Task) -- `tools/test_mission_capsule.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-MCAP-* gates for tools/mission_capsule.py (spec vault/specs/mission-capsule-rollover.md, T5).

**Files:** 1  ·  **LOC:** 416  ·  **Public symbols:** 35

### Public interface
- `check(gate, cond, ev='')` (function, `tools/test_mission_capsule.py`)
- `fingerprint(root: Path)` (function, `tools/test_mission_capsule.py`)
- `missions_fingerprint()` (function, `tools/test_mission_capsule.py`)
- `quiet(fn, *a, **k)` (function, `tools/test_mission_capsule.py`)
- `git(root, *args)` (function, `tools/test_mission_capsule.py`)
- `make_repo()` (function, `tools/test_mission_capsule.py`)
- `record(mid='m-mcap00000001', epoch=3, **kw)` (function, `tools/test_mission_capsule.py`)
- `transcript(name='t.jsonl')` (function, `tools/test_mission_capsule.py`)
- `compile_(m, **kw)` (function, `tools/test_mission_capsule.py`)
- `answers(cap: dict, obligations: list)` (function, `tools/test_mission_capsule.py`)
- `c_oblig_recommended(m)` (function, `tools/test_mission_capsule.py`)
- `c_oblig_partial(m)` (function, `tools/test_mission_capsule.py`)
- `c_oblig_none_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_identity(m)` (function, `tools/test_mission_capsule.py`)
- `c_handoff_safe(m)` (function, `tools/test_mission_capsule.py`)
- `c_handoff_without_note_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_fallback_degraded_safe(m)` (function, `tools/test_mission_capsule.py`)
- `c_fallback_children_hold_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_fallback_children_unknown_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_recovery_no_transcript_admitted(m)` (function, `tools/test_mission_capsule.py`)
- `c_gsd_unavailable_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_state_missing_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_repo_unreadable_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_bad_identity_raises(m)` (function, `tools/test_mission_capsule.py`)
- `c_transcript_moved_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_tamper_refused(m)` (function, `tools/test_mission_capsule.py`)
- `c_wrong_epoch_no_capsule(m)` (function, `tools/test_mission_capsule.py`)
- `c_ledger_down_unknown(m)` (function, `tools/test_mission_capsule.py`)
- `c_bounded(m)` (function, `tools/test_mission_capsule.py`)
- `c_roundtrip_certify(m)` (function, `tools/test_mission_capsule.py`)
- `c_roundtrip_wrong_next(m)` (function, `tools/test_mission_capsule.py`)
- `c_state_dir_call_time(m)` (function, `tools/test_mission_capsule.py`)
- `load_mutant(name: str, old: str, new: str)` (function, `tools/test_mission_capsule.py`)
- `run(m, fn)` (function, `tools/test_mission_capsule.py`)
- `main()` (function, `tools/test_mission_capsule.py`)

### Dependencies
`__future__`, `contextlib`, `importlib`, `io`, `json`, `os`, `shutil`, `subprocess`, `sys`, `tempfile`, `pathlib`, `rollover`, `mission_capsule`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
