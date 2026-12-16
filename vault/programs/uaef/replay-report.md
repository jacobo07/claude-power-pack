# UAEF W7 historical incident replay (uaef.replay/1)

Generated 2026-12-16T11:37:37Z at git head `79abd0d0eaba` by the replay tool (tools/uaef_replay.py). Every verdict is computed from the row's evidence; this file is rendered from the JSON report and never edited by hand.

| case | class | verdict | evidence summary | W8 finding |
|---|---|---|---|---|
| `armed-never-started` | armed, never started | **DETECTED** | held_while_unstarted=False; recoverable_after=True; recovered_state=QUEUED; running_while_unstarted=0 |  |
| `lost-children-at-expired` | lost children at EXPIRED | **PREVENTED** | children_lost=[]; children_recoverable=[toolu_adv_lost]; held=False; obligations_registered=1 |  |
| `wrong-terminal-delivery` | wrong-terminal delivery | **PREVENTED** | a_held=True; a_unconsumed_names_result=True; b_lists_result=False; wrong_consumer_acks=2 |  |
| `green-but-dead` | green-but-dead | **DETECTED** | fixture_verdicts=[launch-014283a9e-mcp-dialog:GREEN_BUT_DEAD, healthy:LIVE, starting:STARTING, stopped:NOT_WORKING, stale-call:GREEN_BUT_DEAD, unmeasured:UNMEASURED]; fixtures=6; matched=6 |  |
| `launch-014283a9e` | green-but-dead launch: an unanswerable host dialog is invisible to liveness | **NOT_COVERED** | commit_exists=True; liveness_verdict=GREEN_BUT_DEAD; on_branch=True |  |
| `launch-a68836237` | identity gap between launch and acknowledgement | **NOT_COVERED** | commit_exists=True; on_branch=True |  |
| `launch-7d1603178` | wall below the fresh-session floor | **NOT_COVERED** | commit_exists=True; on_branch=True; wall_guard={factor=1.5, fresh_floor=90091, min_wall=135137, ok=True, verdict=OK, wall=175000} | the x1.5 guard does not refuse the recorded 175k wall over a 90,091 fresh floor (min wall 135137); the factor is locked by D2 and not changed in W7 |
| `launch-20ff285e4` | packet parser over-matches prose | **NOT_COVERED** | commit_exists=True; extra=3; extra_line_numbers=[68, 71, 74]; labelled_w=9; line_map_consistent=True; on_branch=True; phases_total=12 | 20ff285e4 corrected the ROADMAP by hand; phases_from_packet still reads numbered prose lists as phases (tools/gsd_milestone_scaffold.py:26,44-63) |

Counts: PREVENTED 2, DETECTED 2, FIXED_ELSEWHERE 0, NOT_COVERED 4

- Every verdict is computed by the replay from the evidence in its row; none is typed in.
- plan rows: PREVENTED or DETECTED when the replayed fabric behaviour holds, NOT_COVERED otherwise.
- launch rows fixed on another branch: FIXED_ELSEWHERE only when a read-only git lookup finds the fixing commit object and it is not an ancestor of HEAD; no row claims the fix is on uaef/v1.
- launch-20ff285e4 is on this branch and replayed directly: PREVENTED only when the scaffolder reads no extra phases from the campaign plan.
- NOT_COVERED rows and every w8_finding are honest gaps and go to W8 as findings.
