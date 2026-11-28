# Constitution -- `tools/test_s6_blockers.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `R`
- `check(name, cond, detail='')`
- `uid(tag: str)`
- `fresh_missions()`
- `supervised_block(needs: str, tag: str='b')`
- `ledger_rows(mid: str, event: str)`
- `held_mission(tag: str='h')`
- `tracer_gates()`
- `fixture(lines=(), roadmap: bool=True, config: dict | None=None)`
- `qdir()`
- `batched_rows(cwd: str)`
- `arm_once(cwd: str)`
- `sort_ids(fd)`
- `batch_gates()`
- `cb(**kw)`
- `class_gates()`
- `rm_fx(boxes: dict, deps: dict | None=None, current=2, state: bool=True, roadmap: bool=True, ws: str='rw')`
- `indep(cwd, ws, reason=HOSTGATE, **kw)`
- `indep_gates()`
- `tool_sources()`
- `discover(sources: dict)`
- `launch_violations(src: str)`
- `struct_gates()`
- `consumers_gates()`
- `hold_gates()`
- `isolation_gates()`
- `census_gates()`
- `swapped(obj, **attrs)`
- `patched(mod, fname, *pairs, extra_globals=None)`
- `source_hook(**edits)`
- `m_untyped_block()`
- `m_drop_intent_rule()`
- `m_kill_switch_ignored()`
- `m_fail_closed()`
- `m_unknown_independent()`
- `m_always_independent()`
- `m_never_independent()`
- `m_census_drops_event()`
- `m_item_id_unstable()`
- `m_fc06_line_not_filtered()`
- `m_drop_answered()`
- `m_one_queue_per_item()`
- `m_not_idempotent()`
- `m_policy_rule_dropped()`
- `m_expand_authority()`
- `m_preflight_writes()`
- `m_unmeasured_read_as_zero()`
- `m_drop_class()`
- `m_class_control_missing()`
- `m_unmeasured_as_false_reason()`
- `m_stale_box_counts()`
- `m_authority_hold_ignored()`
- `m_fixture_only_roadmap()`
- `m_nondeterministic()`
- `m_ignore_autonomy_gate()`
- `m_bypass_writer()`
- `m_no_annotate()`
- `m_launches()`
- `m_new_state()`
- `m_new_state_live()`
- `m_consumer_breaks()`
- `m_hold_untyped()`
- `m_host_ledger()`
- `swapped_env(key, value)`
- `m_census_empty()`
- `run_groups(names)`
- `drills(base: dict, group_of: dict)`
- `drill_control(base: dict, group_of: dict)`
- `map_gate(names: list)`
- `gates()`
- `run_once()`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
