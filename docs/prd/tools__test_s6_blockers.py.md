# PRD (Tier 1 -- Standard Task) -- `tools/test_s6_blockers.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-S6-* gates: the blocker compiler -- every BLOCKED / Owner-hold park is typed (flow-compression S6, FC-08).

**Files:** 1  ·  **LOC:** 1251  ·  **Public symbols:** 72

### Public interface
- `R` (class, `tools/test_s6_blockers.py`)
- `check(name, cond, detail='')` (function, `tools/test_s6_blockers.py`)
- `uid(tag: str)` (function, `tools/test_s6_blockers.py`)
- `fresh_missions()` (function, `tools/test_s6_blockers.py`)
- `supervised_block(needs: str, tag: str='b')` (function, `tools/test_s6_blockers.py`)
- `ledger_rows(mid: str, event: str)` (function, `tools/test_s6_blockers.py`)
- `held_mission(tag: str='h')` (function, `tools/test_s6_blockers.py`)
- `tracer_gates()` (function, `tools/test_s6_blockers.py`)
- `fixture(lines=(), roadmap: bool=True, config: dict | None=None)` (function, `tools/test_s6_blockers.py`)
- `qdir()` (function, `tools/test_s6_blockers.py`)
- `batched_rows(cwd: str)` (function, `tools/test_s6_blockers.py`)
- `arm_once(cwd: str)` (function, `tools/test_s6_blockers.py`)
- `sort_ids(fd)` (function, `tools/test_s6_blockers.py`)
- `batch_gates()` (function, `tools/test_s6_blockers.py`)
- `cb(**kw)` (function, `tools/test_s6_blockers.py`)
- `class_gates()` (function, `tools/test_s6_blockers.py`)
- `rm_fx(boxes: dict, deps: dict | None=None, current=2, state: bool=True, roadmap: bool=True, ws: str='rw')` (function, `tools/test_s6_blockers.py`)
- `indep(cwd, ws, reason=HOSTGATE, **kw)` (function, `tools/test_s6_blockers.py`)
- `indep_gates()` (function, `tools/test_s6_blockers.py`)
- `tool_sources()` (function, `tools/test_s6_blockers.py`)
- `discover(sources: dict)` (function, `tools/test_s6_blockers.py`)
- `launch_violations(src: str)` (function, `tools/test_s6_blockers.py`)
- `struct_gates()` (function, `tools/test_s6_blockers.py`)
- `consumers_gates()` (function, `tools/test_s6_blockers.py`)
- `hold_gates()` (function, `tools/test_s6_blockers.py`)
- `isolation_gates()` (function, `tools/test_s6_blockers.py`)
- `census_gates()` (function, `tools/test_s6_blockers.py`)
- `swapped(obj, **attrs)` (function, `tools/test_s6_blockers.py`)
- `patched(mod, fname, *pairs, extra_globals=None)` (function, `tools/test_s6_blockers.py`)
- `source_hook(**edits)` (function, `tools/test_s6_blockers.py`)
- `m_untyped_block()` (function, `tools/test_s6_blockers.py`)
- `m_drop_intent_rule()` (function, `tools/test_s6_blockers.py`)
- `m_kill_switch_ignored()` (function, `tools/test_s6_blockers.py`)
- `m_fail_closed()` (function, `tools/test_s6_blockers.py`)
- `m_unknown_independent()` (function, `tools/test_s6_blockers.py`)
- `m_always_independent()` (function, `tools/test_s6_blockers.py`)
- `m_never_independent()` (function, `tools/test_s6_blockers.py`)
- `m_census_drops_event()` (function, `tools/test_s6_blockers.py`)
- `m_item_id_unstable()` (function, `tools/test_s6_blockers.py`)
- `m_fc06_line_not_filtered()` (function, `tools/test_s6_blockers.py`)
- `m_drop_answered()` (function, `tools/test_s6_blockers.py`)
- `m_one_queue_per_item()` (function, `tools/test_s6_blockers.py`)
- `m_not_idempotent()` (function, `tools/test_s6_blockers.py`)
- `m_policy_rule_dropped()` (function, `tools/test_s6_blockers.py`)
- `m_expand_authority()` (function, `tools/test_s6_blockers.py`)
- `m_preflight_writes()` (function, `tools/test_s6_blockers.py`)
- `m_unmeasured_read_as_zero()` (function, `tools/test_s6_blockers.py`)
- `m_drop_class()` (function, `tools/test_s6_blockers.py`)
- `m_class_control_missing()` (function, `tools/test_s6_blockers.py`)
- `m_unmeasured_as_false_reason()` (function, `tools/test_s6_blockers.py`)
- `m_stale_box_counts()` (function, `tools/test_s6_blockers.py`)
- `m_authority_hold_ignored()` (function, `tools/test_s6_blockers.py`)
- `m_fixture_only_roadmap()` (function, `tools/test_s6_blockers.py`)
- `m_nondeterministic()` (function, `tools/test_s6_blockers.py`)
- `m_ignore_autonomy_gate()` (function, `tools/test_s6_blockers.py`)
- `m_bypass_writer()` (function, `tools/test_s6_blockers.py`)
- `m_no_annotate()` (function, `tools/test_s6_blockers.py`)
- `m_launches()` (function, `tools/test_s6_blockers.py`)
- `m_new_state()` (function, `tools/test_s6_blockers.py`)
- `m_new_state_live()` (function, `tools/test_s6_blockers.py`)
- `m_consumer_breaks()` (function, `tools/test_s6_blockers.py`)
- `m_hold_untyped()` (function, `tools/test_s6_blockers.py`)
- `m_host_ledger()` (function, `tools/test_s6_blockers.py`)
- `swapped_env(key, value)` (function, `tools/test_s6_blockers.py`)
- `m_census_empty()` (function, `tools/test_s6_blockers.py`)
- `run_groups(names)` (function, `tools/test_s6_blockers.py`)
- `drills(base: dict, group_of: dict)` (function, `tools/test_s6_blockers.py`)
- `drill_control(base: dict, group_of: dict)` (function, `tools/test_s6_blockers.py`)
- `map_gate(names: list)` (function, `tools/test_s6_blockers.py`)
- `gates()` (function, `tools/test_s6_blockers.py`)
- `run_once()` (function, `tools/test_s6_blockers.py`)
- `main()` (function, `tools/test_s6_blockers.py`)

### Dependencies
`__future__`, `json`, `os`, `sys`, `tempfile`, `time`, `pathlib`, `blocker_compiler`, `gsd_long_run`, `gsd_mission`, `ast`, `contextlib`, `inspect`, `re`, `subprocess`, `textwrap`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
