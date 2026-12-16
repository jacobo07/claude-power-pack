# 08-PLAN-CHECK: Phase 8 (W7), adversarial certification, incident replay and benchmark X-prime

**Plans checked:** 08-01 (wave 1), 08-02 (wave 2, depends on 08-01), 08-03 (wave 3, depends on 08-02)
**Checked at:** HEAD 65ed8a071 (uaef/v1), by an independent read-only gsd-plan-checker. Saved by worker epoch 16.
**Issues:** 0 blockers, 4 warnings, 5 info. **Verdict: PASS_WITH_WARNINGS.** All four warnings and info items I1, I2
and I4 were applied before execution (see "Revisions applied").

## Citation spot-check (14 against the code, all match)

| Citation | Result |
|---|---|
| store.py:31-35 drill switches (`_FENCE_CHECK`, `_CHECK_INPUT_VERSION`, `_REQUIRE_DELIVERED_BEFORE_CONSUMED`, `_CHECK_CYCLES`, `_INVALIDATE_CLOSURE`) | OK |
| store.py `result()` selects `r.*`; `_result_status` 275; `current_result` 289 filters on CURRENT | OK |
| store.py `_guarded_update` 664 raises StaleFence; fences `record_process` 670, `record_peak_rss` 677, `heartbeat` 699, `progress` 704, `put_result` 713, `finish` 731 | OK |
| store.py triggers `result_no_update` / `result_no_delete` use `CREATE TRIGGER IF NOT EXISTS` (124/126) | OK |
| store.py `claim` 621, `recover_expired` 640, `_cascade_cancel` 403, `_refuse_cycle` 358, `blocking_deps` 428, `unconsumed` 778 | OK |
| procident.py `same_process` 58-63, `kill_tree` 149-178 (taskkill `/T` 169, killpg 165, "not the recorded process") | OK |
| remote.py switches 45-47, `run_bounded` 52 (mutant `subprocess.run` 59-60), `validate_root` 97 | OK |
| admission.py switches 24-25, `admit` 121 | OK |
| messages_async.py switches 35-37, `_stop_running` 216, `_loop` 273, wait-hold 298 | OK |
| router.py `_HONOR_OFF_SWITCH` 42, `load_config` 133, `thresholds_for` 185, `modality_for` 192, `decide` 262; unknown never guessed long 220-222 | OK |
| uaef_baseline.py payload 339, scoring 362-365, `measure_repeat_call(trials, dispatch=None)` 410, `build_report` 453-454, `probe_child_wait` AST 229-271 | OK |
| job.py `enqueue --timeout/--depends-on`, `run --lease`, `cmd_run` timeout path kill_tree 199 then `st.timeout` 205 | OK |
| gsd_epoch.py `durable_children` 442, `decide_turn_end` 457 with `store_children` injectable | OK |
| Baseline counts: remote 29, route 42, so targets 29->33 and 42->44 are consistent | OK |

ADV gate arithmetic is consistent across tasks: 4, 8, 9, 21, 35, 39, 42, 43.

## Code-falsified premises (planner) and how the plans handle them

| # | Premise | Verdict |
|---|---|---|
| 1 | 20ff285e4 is docs-only; replay expects NOT_COVERED | Honest: verdict from a real `phases_from_packet` run; scaffolder not edited |
| 2 | x1.5 guard accepts 175000 over 90091 (min wall 135137) | Honest: factor unchanged, boundary pole 135136/135137, W8 finding |
| 3 | FAILED dependency leaves dependents WAITING_DEP; only CANCELLED cascades | Honest; now recorded under D1 (W1 fix) |
| 4 | repeat_call fabric row via `measure_repeat_call(dispatch=...)`, instrument sha kept | Honest; rerun loophole closed (W3 fix) |
| 5 | long_sleep reads WRONG_SYNC | Honest; not tuned |
| 6 | CHILD_WAIT evidenced by a replay case | Now stated in the comparison (W2 fix) |
| 7 | New result status CORRUPT, `verify_result` | Contract-safe: schema result `status` is a free string (job_v1.schema.json 44, 85); state enum unchanged. Mission-hold effect now asserted (W4 fix) |
| 8 | Superseded child keeps running | Honest; W8 finding |

## Constraint checks

- Live store never opened (mkdtemp `CPP_DURABLE_JOB_DB`, `--db` on every call, stat-only LIVE-STORE gate last; replay
  uses a mkdtemp `GSD_LONG_RUN_STATE_DIR`; the CHILD_WAIT probe parses source only; chooser has a must-not-create pole).
- Only self-spawned processes are killed, after a `same_process` identity check.
- No envelope or scaffolder edits, no paid call, no push.
- X-prime: Task 1 measures nothing; Task 2 runs the record once, rerun only after a crash.
- Every drill can go red (in-process probes; helper passes only on AssertionError; POSIX-SIM not vacuous).
- Waves are sequential, so shared files (store.py, procident.py, admission.py, ADV suite) cannot conflict.

## Warnings

- **W1 (08-02 T3, context_compliance):** fault 10 certifies 05-CONTEXT:52 against D1's "a failed dependency
  cascades"; the amendment was visible only in plan and SUMMARY.
- **W2 (08-03 T1-2, context_compliance):** F1/F3/CHILD_WAIT probes read pre-fabric targets; the comparison must say
  per fact what is measured and that the D3 re-pin route was declined.
- **W3 (08-03 T2, verification):** rerunning step 3 after a write refusal re-measured the supplementary rows.
- **W4 (08-02 T2, coverage):** `unconsumed()` keeps only CURRENT (store.py:789), so a delivered result that becomes
  CORRUPT could turn HOLD into a silent CLEAR; the effect on `store_verdict` was unasserted.

## Info

- **I1:** `--timeout` is an enqueue flag (job.py:274), not a `run` flag.
- **I2:** the CORRUPT check must precede the `_CHECK_INPUT_VERSION` early return (store.py:276).
- **I3:** optional contract pole validating a `--json` results emission with `status: "CORRUPT"` (no schema change needed).
- **I4:** line 125 says "workloads"; the single must-not-async case is D3's allowed exception and the SUMMARY should
  quote D3.
- **I5:** 08-02 is the heaviest plan (4 tasks, about 150k tokens, low confidence); commit per task and stop on a red task.

## Revisions applied (worker epoch 16, before execution)

| Item | Change |
|---|---|
| W1 | 08-CONTEXT D1 item 10: dated amendment citing 05-CONTEXT:52; STATE decision; W8 carry |
| W2 | 08-03 T1: per-fact `measured_target` and `by_construction`; a D3 re-pin-declined note; `check_comparison` requires both; SUMMARY states them |
| W3 | 08-03: `--supplementary-out` persists the first supplementary run; reruns use `--supplementary-from`; new file in T2 `<files>` |
| W4 | 08-02 T2 fault 7: mission-hold pole on `store_verdict` / `safe_verdict` for a delivered then torn result; CLEAR, if honest, becomes a W8 finding |
| I1 | 08-02 fault 5: `--timeout 1` named as an enqueue flag |
| I2 | 08-02 T2 action: CORRUPT check placed before the store.py:276 early return |
| I4 | 08-03 SUMMARY quotes D3 for the single must-not-async case |
| I3, I5 | Not changed: I3 is optional; I5 is already the plan's rule (commit per task) |

Plan frontmatter re-validated after the patch (`frontmatter validate --schema plan`: valid for 08-02 and 08-03).
