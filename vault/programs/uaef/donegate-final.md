# UAEF done-gate table

- git_head: `5d50c9fe07c7e5c16834a56b2bc7df53e32ca333`
- generated_at: 2026-12-11T22:55:33Z
- partial run: False
- exit code: 0

**COMPLETE EXCEPT BLOCKED: live API certification**
**NOT PROVEN (UNVERIFIED): remote_live_gex44, priors_live_recheck, posix_hard_timeout, wall_guard_wired, adv_flake_41_42**

| status | row | mandatory | count | detail |
|---|---|---|---|---|
| PASS | dj_core | yes | 23/23 | 23/23 |
| PASS | dj_int | yes | 24/24 | 24/24 |
| PASS | dj_route | yes | 44/44 | 44/44 |
| PASS | dj_adapt | yes | 30/30 | 30/30 |
| PASS | dj_priors | yes | 35/35 | 35/35 |
| PASS | dj_remote | yes | 33/33 | 33/33 |
| PASS | dj_contract | yes | 14/14 | 14/14 |
| PASS | dj_adv | yes | 45/45 | 45/45 |
| PASS | hook_boundary | yes | 7/7 | 7/7 |
| PASS | uaef_baseline | yes | 31/31 | 31/31 |
| PASS | gsd_epoch | yes | 111/111 | 111/111 |
| PASS | gsd_milestone_scaffold | yes | 18/18 | 18/18 |
| PASS | gsd_mission | yes | 248/248 | 248/248 |
| PASS | mission_continuity | yes | 38/38 | 38/38 |
| PASS | cpp_gsd_long_routing | yes | 9/9 | 9/9 |
| PASS | uaef_fixes | yes | 8/8 | 8/8 |
| PASS | donegate_selftest | yes | 31/31 | 31/31 |
| PASS | w8_ukdl | yes | 23/23 | 23/23 |
| PASS | w8_detector | yes | 12/12 | 12/12 |
| PASS | w8_ratchet | yes | 7/7 | 7/7 |
| PASS | w8_inheritance | yes | 11/11 | 11/11 |
| PASS | tower_chain | yes | - | exit 0 (this row's only evidence; the command prints no count) |
| PASS | fresh_agent_record | yes | - | vault/programs/uaef/inheritance-fresh-agent.md present with 3 required item(s) |
| PASS | handoff_present | yes | - | .planning/UAEF-RESUMPTION.md present with 4 required item(s) |
| PASS | instruction_lint | yes | - | 4 source(s) linted (claude_md, resumption, tower_b2, ukdl), 0 findings |
| PASS | reachability | yes | - | 0 offenders; 571 modules, 412 reachable |
| PASS | reconciliation | yes | - | branch uaef/v1; 20ff285e4 ancestor; 3 fixed-elsewhere commits present and not ancestors; no remote-tracking ref holds HEAD; no merge commit since 5b136558b; index empty; campaign-owned paths clean; unrelated dirty (listed, never staged): vault/knowledge_base/session_lessons.md, vault/progress.md, .pp-capabilities, LEARNINGS_PENDING.md |
| BLOCKED | live_messages_async | no | - | no ANTHROPIC_API_KEY / auth token and no ant CLI: live certification cannot run |
| BLOCKED | live_managed_agents | no | - | no ANTHROPIC_API_KEY / auth token and no ant CLI: live certification cannot run |
| UNVERIFIED | remote_live_gex44 | no | - | canonical record row='UNVERIFIED' recorded 2026-12-11T12:44:48+00:00; the donegate never re-runs the live host, so a recorded result is quoted here and never counted as PASS |
| UNVERIFIED | priors_live_recheck | no | - | the donegate never opens the live store; the Owner has not allowed a live read (read-only command for the Owner: python tools/job.py priors eval --json) |
| UNVERIFIED | posix_hard_timeout | no | - | hard-timeout kill on POSIX is a Windows simulation here (platform win32); no POSIX host was available |
| UNVERIFIED | wall_guard_wired | no | - | 7d1603178 is not an ancestor of HEAD; wiring uaef_replay.wall_guard into envelope --autocompact is outside W8 (D5); the insertion point is recorded in the handoff |
| UNVERIFIED | adv_flake_41_42 | no | - | one-off 41/42 red in 08-03 unidentified and not reproduced; soak result is recorded by 09-03 |
