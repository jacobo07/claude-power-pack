# Constitution -- `tools/test_mission_capsule.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `fingerprint(root: Path)`
- `missions_fingerprint()`
- `quiet(fn, *a, **k)`
- `git(root, *args)`
- `make_repo()`
- `record(mid='m-mcap00000001', epoch=3, **kw)`
- `transcript(name='t.jsonl')`
- `compile_(m, **kw)`
- `answers(cap: dict, obligations: list)`
- `c_oblig_recommended(m)`
- `c_oblig_partial(m)`
- `c_oblig_none_refused(m)`
- `c_identity(m)`
- `c_handoff_safe(m)`
- `c_handoff_without_note_refused(m)`
- `c_fallback_degraded_safe(m)`
- `c_fallback_children_hold_refused(m)`
- `c_fallback_children_unknown_refused(m)`
- `c_recovery_no_transcript_admitted(m)`
- `c_gsd_unavailable_refused(m)`
- `c_state_missing_refused(m)`
- `c_repo_unreadable_refused(m)`
- `c_bad_identity_raises(m)`
- `c_transcript_moved_refused(m)`
- `c_tamper_refused(m)`
- `c_wrong_epoch_no_capsule(m)`
- `c_ledger_down_unknown(m)`
- `c_bounded(m)`
- `c_roundtrip_certify(m)`
- `c_roundtrip_wrong_next(m)`
- `c_state_dir_call_time(m)`
- `load_mutant(name: str, old: str, new: str)`
- `run(m, fn)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
