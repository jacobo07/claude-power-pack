# Liveness Ledger -- post-ship verdict (D1)

Generated 2026-11-28T07:00:23.626384+00:00 | 699 components | 497 LIVE, 202 non-LIVE (136 silent, 1 drifted, 65 orphaned, 0 unknown).

Verdict class: LIVE = recent end-to-end evidence; WIRED-BUT-SILENT = wired but no recent evidence (idle / broken producer / producer-without-consumer); DRIFTED = repo vs ~/.claude/hooks hash mismatch; ORPHANED = live artifact with no repo source.

| Component | Surface | Verdict | Evidence |
|---|---|---|---|
| `hook-dispatcher` | hooks-dir | **DRIFTED** | HASH MISMATCH repo d85c31752885 != live e97e2416f764 -- Copy-Item pending |
| `module:arch-decision/test_closed_loop` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:arch-decision/test_v_block` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:capability_runtime/agent_bundle` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:ccf/test_ccf` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:cognitive_os/corpus_delivery` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:cognitive_os/coverage` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:deployment/test_v_block` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/bind_mission` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/brief` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/contract` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/convergence` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/engine_identity` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/epoch` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/git_state` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/log` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/providers/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/providers/claude` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/providers/codex` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/providers/gate` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/providers/long_run` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/reconcile` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/goal/sweep` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/closure` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/contract` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/coverage` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/obligation` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/store` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:gsd_x/mission/structured_facts` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/experiments/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/experiments/bukkit_placement` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/experiments/extract_rules` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/goals/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/goals/fire` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/goals/seed_goals` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/ledger/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/ledger/ledger` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/probe/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/probe/agentic_loop` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/score/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:keos_qwen/score/score_corpus` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/__init__` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/boundary` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/classifier` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/cli` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/corpus_parser` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/engine3` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/eva_adapter` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/expectation` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/models` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/provenance` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/queues` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/raw_vault` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/routing` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/runlock` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/runner` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/session` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:knowledge_acquisition/store` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:session_resilience/integration` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:session_resilience/multi_window` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:session_resilience/resume_identity` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:session_resilience/ui_state` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:surface_architecture/verticals/design_md_adapter` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:surface_architecture/verticals/prd_adapter` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:surface_architecture/verticals/surface_phrases` | reachability | **ORPHANED** | no live surface reaches this module |
| `module:tower/evidence` | reachability | **ORPHANED** | no live surface reaches this module |
| `dfp-necessity-ledger` | decision-registry | **WIRED-BUT-SILENT** | newest necessity_ledger.jsonl 3330.3h ago (> 36h -- quiet) |
| `drk-kernel` | decision-registry | **WIRED-BUT-SILENT** | newest records.jsonl 3108.3h ago (> 36h -- quiet) |
| `drk-proactive` | audits | **WIRED-BUT-SILENT** | newest drk_proactive_2026-07-11.md 3346.9h ago (> 36h -- quiet) |
| `kclaude-preflight` | kclaude | **WIRED-BUT-SILENT** | newest SESSION_ZERO_2026-09-21T180853Z.md 1620.9h ago (> 36h -- quiet) |
| `ledger:anti_fragility/hacks` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 4526.8h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/agent_estate/real_boundary/s4/e2e.stream` | ledger | **WIRED-BUT-SILENT** | 41 row(s) but last written 1385.4h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/agent_estate/real_boundary/s4/ho_b.stream` | ledger | **WIRED-BUT-SILENT** | 48 row(s) but last written 1384.2h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/agent_estate/real_boundary/s4/mech.stream` | ledger | **WIRED-BUT-SILENT** | 43 row(s) but last written 1385.4h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/agent_estate/real_boundary/s4/writer.stream` | ledger | **WIRED-BUT-SILENT** | 54 row(s) but last written 1386.6h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/gh_skills_raw` | ledger | **WIRED-BUT-SILENT** | 92 row(s) but last written 4526.8h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/mydeepchat_skills_raw` | ledger | **WIRED-BUT-SILENT** | 1387 row(s) but last written 4526.8h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/plugin_skills_raw` | ledger | **WIRED-BUT-SILENT** | 27 row(s) but last written 4526.8h ago (> 720h -- writer has gone quiet) |
| `ledger:audits/sqi_redteam_ledger` | ledger | **WIRED-BUT-SILENT** | 2 row(s) but last written 3211.8h ago (> 720h -- writer has gone quiet) |
| `ledger:cognitive_os/wu_ledger` | ledger | **WIRED-BUT-SILENT** | 39 row(s) but last written 1338.0h ago (> 720h -- writer has gone quiet) |
| `ledger:craif_registry/oier` | ledger | **WIRED-BUT-SILENT** | 4 row(s) but last written 2728.9h ago (> 720h -- writer has gone quiet) |
| `ledger:dataset_first/necessity_ledger` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 3330.3h ago (> 720h -- writer has gone quiet) |
| `ledger:datasets/gsd_x/claims` | ledger | **WIRED-BUT-SILENT** | 137 row(s) but last written 1392.2h ago (> 720h -- writer has gone quiet) |
| `ledger:datasets/uwcp/external_failure_corpus` | ledger | **WIRED-BUT-SILENT** | 28 row(s) but last written 1526.6h ago (> 720h -- writer has gone quiet) |
| `ledger:decision_registry/records` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 3108.3h ago (> 720h -- writer has gone quiet) |
| `ledger:done_gate/receipts` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 3328.6h ago (> 720h -- writer has gone quiet) |
| `ledger:evals/recall/queries` | ledger | **WIRED-BUT-SILENT** | 56 row(s) but last written 810.3h ago (> 720h -- writer has gone quiet) |
| `ledger:ias/c2_opportunity_cost_ledger` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 2629.2h ago (> 720h -- writer has gone quiet) |
| `ledger:osa/never_again_log` | ledger | **WIRED-BUT-SILENT** | 30 row(s) but last written 805.1h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/cdc/evidence/C6-proof` | ledger | **WIRED-BUT-SILENT** | 3 row(s) but last written 1106.0h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/cdc/evidence/unproductive-corpus` | ledger | **WIRED-BUT-SILENT** | 18115 row(s) but last written 1105.3h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/cognitive-economy/e1/results` | ledger | **WIRED-BUT-SILENT** | 56 row(s) but last written 1287.9h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/cognitive-economy/gen2/evidence/tranche/S1-probe-pairs` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 1254.8h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/ctx-rent-obs/b1/attempt0-claude-2.1.113-refused` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 812.9h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/ctx-rent-obs/b1/probe-results` | ledger | **WIRED-BUT-SILENT** | 3 row(s) but last written 812.9h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/ctx-rent-obs/b3/probe-results` | ledger | **WIRED-BUT-SILENT** | 4 row(s) but last written 789.5h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/ctx-rent-obs/b3/probe-results-c3cd` | ledger | **WIRED-BUT-SILENT** | 6 row(s) but last written 788.5h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/d28/d12/residuals_v1` | ledger | **WIRED-BUT-SILENT** | 1797 row(s) but last written 1069.2h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/d28/d3/residuals` | ledger | **WIRED-BUT-SILENT** | 1797 row(s) but last written 1099.8h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/d28/d6/records` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 1095.0h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/w12/measure/records` | ledger | **WIRED-BUT-SILENT** | 24 row(s) but last written 1114.4h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/w12/records` | ledger | **WIRED-BUT-SILENT** | 24 row(s) but last written 1119.5h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/w3/corpus` | ledger | **WIRED-BUT-SILENT** | 60 row(s) but last written 1142.6h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/evidence/w5a/measure/records` | ledger | **WIRED-BUT-SILENT** | 24 row(s) but last written 1029.7h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/measure/claims` | ledger | **WIRED-BUT-SILENT** | 7 row(s) but last written 1141.8h ago (> 720h -- writer has gone quiet) |
| `ledger:programs/tennis-rf/measure/records` | ledger | **WIRED-BUT-SILENT** | 1 row(s) but last written 1095.0h ago (> 720h -- writer has gone quiet) |
| `ledger:reviews/patterns` | ledger | **WIRED-BUT-SILENT** | 2 row(s) but last written 4524.3h ago (> 720h -- writer has gone quiet) |
| `ledger:secret_firewall/audit` | ledger | **WIRED-BUT-SILENT** | 179 row(s) but last written 2774.4h ago (> 720h -- writer has gone quiet) |
| `ledger:sweeps/sweeps` | ledger | **WIRED-BUT-SILENT** | 5 row(s) but last written 3328.8h ago (> 720h -- writer has gone quiet) |
| `module:auto-testing/detectors` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:auto-testing/generators/_common` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:auto-testing/generators/java_gen` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:auto-testing/generators/node_gen` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:auto-testing/generators/python_gen` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:auto-testing/llm_bridge` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:autonomy_gate/__main__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:backup/runners/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:backup/runners/docker_volume_tar` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:backup/runners/pg_dump` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:backup/runners/rsync_dir` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:cascade_prevention/pre_mortem` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/economics` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/gc` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/governor` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/guarantee_ledger` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/memory` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:cognitive_os/rehydration` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/authority` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/candidate` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/intake` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/ledger` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/objects` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:craif/oier` | reachability | **WIRED-BUT-SILENT** | unreachable; declared DORMANT |
| `module:craif/runtime` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/constraint_extractor` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/decision_extractor` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/obligation_extractor` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/resume_reader` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/session_continuity_compiler` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:daif/two_arm_trial` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:dataset_first/transduction` | reachability | **WIRED-BUT-SILENT** | unreachable; declared DORMANT |
| `module:deployment/detectors` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:deployment/runners/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:deployment/runners/gh_workflow` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:deployment/runners/git_push` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:deployment/runners/scp_systemd` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:done_gate/architectural_truth` | reachability | **WIRED-BUT-SILENT** | unreachable; declared DORMANT |
| `module:external_assimilation/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:external_assimilation/node_bridge` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:fable_distillation/fd_00_gate` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:fable_distillation/fd_04_acceleration` | reachability | **WIRED-BUT-SILENT** | unreachable; declared DORMANT |
| `module:fable_distillation/fd_04_contrast` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:frontier_intelligence/session_compiler` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:frontier_intelligence/unknown_unknown_generator` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:gsd_x/goal/evidence` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:gsd_x/goal/intervention` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:gsd_x/goal/workspace` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:inference_bench/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:inference_bench/bench` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:monitoring/alert` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:parallel_mesh/pm_01_brain` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:parallel_mesh/pm_04_auction` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:parallel_mesh/pm_05_prefetch` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:refcheck/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:refcheck/linter` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:rollback/runners/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:rollback/runners/restore_docker_volume` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:rollback/runners/restore_pg_dump` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:rollback/runners/restore_rsync_dir` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:ruflo_gate/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:ruflo_gate/gate` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/__main__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/cli` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/base` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/cli` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/minecraft` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/python_daemon` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/dumpers/web` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/healer/dispatcher_bridge` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/healer/lock` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/healer/pattern_cache` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/healer/run_log` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/heartbeat` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/contract` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/engine` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/log_pattern` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/schema` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sleepless_qa/verdict/visual` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sqi/ratchet` | reachability | **WIRED-BUT-SILENT** | unreachable; declared DORMANT |
| `module:sqi/redteam_protocol` | reachability | **WIRED-BUT-SILENT** | unreachable; declared SCHEDULED |
| `module:sweep_enforcer/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:sweep_enforcer/rule_sweep` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:trace_context/__init__` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:trace_context/context` | reachability | **WIRED-BUT-SILENT** | unreachable; declared PLANNED |
| `module:uqf/gates` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:wrapper/session_namer` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `module:wrapper/verify_before_emit` | reachability | **WIRED-BUT-SILENT** | unreachable; declared LIBRARY |
| `pm-03-bus` | pm-bus | **WIRED-BUT-SILENT** | 285 producer file(s); consumer is the SessionStart hub read but emits no 'pm03_consume' signal -- consumption unmeasured |
| `sqi-runner` | audits | **WIRED-BUT-SILENT** | newest sqi_report_2026-11-20.md 182.0h ago (> 36h -- quiet) |
| `fd-07-flywheel` | stop-chain | **LIVE** | 21506 signals, freshest 10.1h ago (<= 36h) |
| `fios-token-irr` | stop-chain | **LIVE** | 22739 signals, freshest 10.1h ago (<= 36h) |
| `ledger:audits/verdicts` | ledger | **LIVE** | 37 row(s), last written 81.9h ago (<= 720h) |
| `ledger:baseline_ledger` | ledger | **LIVE** | 76 row(s), last written 652.5h ago (<= 720h) |
| `ledger:ceps/events` | ledger | **LIVE** | 6767 row(s), last written 10.2h ago (<= 720h) |
| `ledger:ceps/fires` | ledger | **LIVE** | 6912 row(s), last written 10.2h ago (<= 720h) |
| `ledger:ceps/promoted` | ledger | **LIVE** | 50 row(s), last written 5.4h ago (<= 720h) |
| `ledger:ceps/rejections` | ledger | **LIVE** | 63 row(s), last written 159.5h ago (<= 720h) |
| `ledger:compound/queue` | ledger | **LIVE** | 66 row(s), last written 5.5h ago (<= 720h) |
| `ledger:knowledge_base/cdio/elite-web-pack/03_TEMPLATES/EVIDENCE_LEDGER.template` | ledger | **LIVE** | 1 row(s), last written 392.9h ago (<= 720h) |
| `ledger:knowledge_base/cdio/web-pack/vendor/MengTo__Skills/agent-skills/codex/write-like-meng-on-x/references/tweet-corpus` | ledger | **LIVE** | 40 row(s), last written 89.5h ago (<= 720h) |
| `ledger:programs/ascension/bcap-1/b7/inherit/control.stream` | ledger | **LIVE** | 25 row(s), last written 275.7h ago (<= 720h) |
| `ledger:programs/ascension/bcap-1/b7/inherit/treated.stream` | ledger | **LIVE** | 58 row(s), last written 275.7h ago (<= 720h) |
| `ledger:programs/ascension/bcap-1/phase5/inherit/control.stream` | ledger | **LIVE** | 16 row(s), last written 276.8h ago (<= 720h) |
| `ledger:programs/ascension/bcap-1/phase5/inherit/treated.stream` | ledger | **LIVE** | 52 row(s), last written 276.8h ago (<= 720h) |
| `ledger:programs/ascension/design-gate-reblock/saas/control.stream` | ledger | **LIVE** | 16 row(s), last written 248.0h ago (<= 720h) |
| `ledger:programs/ascension/design-gate-reblock/saas/treated.stream` | ledger | **LIVE** | 347 row(s), last written 248.0h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/clinic/control.stream` | ledger | **LIVE** | 18 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/clinic/treated.stream` | ledger | **LIVE** | 261 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/saas/control.stream` | ledger | **LIVE** | 18 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/saas/treated.stream` | ledger | **LIVE** | 287 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/yoga/control.stream` | ledger | **LIVE** | 31 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/design-gate/yoga/treated.stream` | ledger | **LIVE** | 383 row(s), last written 252.1h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q1/how-do-wii-gamecube-decompilation-projects-identif.raw` | ledger | **LIVE** | 10 row(s), last written 395.2h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q10/what-blocks-matching-large-c-functions-under-mwcc-.raw` | ledger | **LIVE** | 123 row(s), last written 329.3h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q11/how-do-gamecube-wii-projects-go-from-many-individu.raw` | ledger | **LIVE** | 161 row(s), last written 329.2h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q12/do-commercial-wii-games-link-libraries-built-with-.raw` | ledger | **LIVE** | 155 row(s), last written 329.0h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q13/which-public-github-repositories-automate-matching.raw` | ledger | **LIVE** | 155 row(s), last written 163.1h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q14/which-public-github-decompilation-projects-for-gam.raw` | ledger | **LIVE** | 151 row(s), last written 163.5h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q15/what-public-tools-or-databases-identify-functions-.raw` | ledger | **LIVE** | 152 row(s), last written 163.4h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q16/how-do-large-decompilation-projects-or-tools-speed.raw` | ledger | **LIVE** | 140 row(s), last written 163.3h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q2/which-libraries-linked-into-nintendo-wii-games-rvl.raw` | ledger | **LIVE** | 81 row(s), last written 395.8h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q3/which-c-source-idioms-make-mwcceppc-codewarrior-fo.raw` | ledger | **LIVE** | 73 row(s), last written 395.7h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q4/how-does-the-metrowerks-codewarrior-powerpc-compil.raw` | ledger | **LIVE** | 98 row(s), last written 395.5h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q5/how-do-gamecube-wii-decompilation-projects-build-o.raw` | ledger | **LIVE** | 137 row(s), last written 395.4h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q6/how-does-decomp-toolkit-dtk-analyse-a-wii-gamecube.raw` | ledger | **LIVE** | 122 row(s), last written 395.2h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q7/how-do-decompilation-projects-run-automated-source.raw` | ledger | **LIVE** | 83 row(s), last written 329.8h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q8/how-do-gamecube-wii-projects-recover-per-translati.raw` | ledger | **LIVE** | 131 row(s), last written 329.6h ago (<= 720h) |
| `ledger:programs/ascension/research/drx-out/Q9/when-a-function-in-a-wii-gamecube-dol-or-rel-has-n.raw` | ledger | **LIVE** | 122 row(s), last written 329.4h ago (<= 720h) |
| `ledger:programs/ascension/research/recon-research` | ledger | **LIVE** | 437 row(s), last written 390.6h ago (<= 720h) |
| `ledger:programs/ascension/research/verdicts` | ledger | **LIVE** | 3 row(s), last written 390.6h ago (<= 720h) |
| `ledger:programs/bcap-2/ruflo/canary/adv.out` | ledger | **LIVE** | 24 row(s), last written 185.8h ago (<= 720h) |
| `ledger:programs/bcap-2/ruflo/canary/retry.out` | ledger | **LIVE** | 8 row(s), last written 185.8h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/A_experience-director/which-ux-practices-have-measured-effects-on-task-c.raw` | ledger | **LIVE** | 88 row(s), last written 388.5h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/B_conversion-strategist/what-do-controlled-experiments-and-published-a-b-t.raw` | ledger | **LIVE** | 84 row(s), last written 388.4h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/C_consumer-psychologist/what-does-peer-reviewed-research-show-about-how-tr.raw` | ledger | **LIVE** | 84 row(s), last written 388.3h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/D_art-director/what-does-empirical-research-show-about-how-visual.raw` | ledger | **LIVE** | 81 row(s), last written 388.2h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/E_motion-interaction-designer/what-is-the-measured-effect-of-ui-animation-transi.raw` | ledger | **LIVE** | 60 row(s), last written 388.2h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/F_information-architect/what-do-card-sorting-tree-testing-and-navigation-s.raw` | ledger | **LIVE** | 82 row(s), last written 388.1h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/G_frontend-experience-engineer/what-is-the-measured-relationship-between-core-web.raw` | ledger | **LIVE** | 88 row(s), last written 388.0h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/H_hospitality-brand-strategist/what-does-research-show-about-how-restaurant-and-h.raw` | ledger | **LIVE** | 86 row(s), last written 387.9h ago (<= 720h) |
| `ledger:research/cdio_elite/drx-out/I_ux-research-experimentation/what-do-methodological-studies-show-about-the-reli.raw` | ledger | **LIVE** | 89 row(s), last written 387.8h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v030/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 1 row(s), last written 398.7h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v030/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 1 row(s), last written 398.8h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v030/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 1 row(s), last written 398.7h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v031/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 49 row(s), last written 397.7h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v031/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 44 row(s), last written 398.0h ago (<= 720h) |
| `ledger:research/drx_eval/baseline_v031/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 26 row(s), last written 397.5h ago (<= 720h) |
| `ledger:research/drx_eval/v040/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 26 row(s), last written 397.1h ago (<= 720h) |
| `ledger:research/drx_eval/v040/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 23 row(s), last written 397.3h ago (<= 720h) |
| `ledger:research/drx_eval/v040/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 12 row(s), last written 397.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 40 row(s), last written 394.5h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 5 row(s), last written 393.5h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 5 row(s), last written 391.5h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 64 row(s), last written 394.1h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 38 row(s), last written 392.6h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 32 row(s), last written 390.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 27 row(s), last written 393.7h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 5 row(s), last written 391.6h ago (<= 720h) |
| `ledger:research/drx_eval/yield/A_t120_c25k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 90 row(s), last written 389.3h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 93 row(s), last written 394.9h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 90 row(s), last written 392.9h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 41 row(s), last written 391.1h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 60 row(s), last written 393.8h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 84 row(s), last written 392.3h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 87 row(s), last written 390.4h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 36 row(s), last written 393.6h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 89 row(s), last written 391.8h ago (<= 720h) |
| `ledger:research/drx_eval/yield/B_t240_c25k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 87 row(s), last written 389.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 42 row(s), last written 394.7h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 5 row(s), last written 393.5h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 50 row(s), last written 390.8h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 36 row(s), last written 394.3h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 5 row(s), last written 392.2h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 84 row(s), last written 390.1h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 5 row(s), last written 393.6h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 21 row(s), last written 391.7h ago (<= 720h) |
| `ledger:research/drx_eval/yield/C_t120_c12k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 91 row(s), last written 389.6h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/A_t120_c25k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/B_t240_c25k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m1_rep1/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m1_rep2/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m1_rep3/what-did-the-chinchilla-paper-hoffmann-et-al-2022-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m2_rep1/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m2_rep2/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m2_rep3/how-much-does-http-3-quic-reduce-page-load-time-or.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m3_rep1/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m3_rep2/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:research/drx_eval/yield_INVALID_lock_2003/C_t120_c12k/m3_rep3/what-is-the-measured-effect-of-sqlite-wal-mode-on-.raw` | ledger | **LIVE** | 2 row(s), last written 396.0h ago (<= 720h) |
| `ledger:sleepy/context_snapshots` | ledger | **LIVE** | 1502 row(s), last written 14.7h ago (<= 720h) |
| `ledger:sqi_ratchet/observations` | ledger | **LIVE** | 14 row(s), last written 176.2h ago (<= 720h) |
| `ledger:telemetry/mcp_health/mcp_state` | ledger | **LIVE** | 16 row(s), last written 160.5h ago (<= 720h) |
| `module:ads/__init__` | reachability | **LIVE** | reached from package-init of ads/doc_updater |
| `module:ads/detector` | reachability | **LIVE** | reached from tools/ads_backfill.py |
| `module:ads/doc_generator` | reachability | **LIVE** | reached from tools/ads_backfill.py |
| `module:ads/doc_updater` | reachability | **LIVE** | reached from tools/ads_sync.py |
| `module:akos_knowledge/__init__` | reachability | **LIVE** | reached from package-init of akos_knowledge/akos |
| `module:akos_knowledge/akos` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:alert_escalation/__init__` | reachability | **LIVE** | reached from tools/background_verifier_run.py |
| `module:alert_escalation/policy` | reachability | **LIVE** | reached from tools/background_verifier_run.py |
| `module:arch-decision/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:arch-decision/arch_check` | reachability | **LIVE** | reached from commands/arch-decision.md |
| `module:arch-decision/build_index` | reachability | **LIVE** | reached from commands/arch-decision.md |
| `module:architecture_horizon/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:architecture_horizon/horizon` | reachability | **LIVE** | reached from commands/architecture-horizon.md |
| `module:auto-testing/__init__` | reachability | **LIVE** | reached from package-init of auto-testing/vault_io |
| `module:auto-testing/auto_test` | reachability | **LIVE** | reached from hooks/auto-test-gate.js |
| `module:auto-testing/generators/__init__` | reachability | **LIVE** | reached from commands/auto-test.md |
| `module:auto-testing/vault_io` | reachability | **LIVE** | reached from commands/auto-test.md |
| `module:autonomy_gate/__init__` | reachability | **LIVE** | reached from hooks/gsd_stop_continuation.js |
| `module:autonomy_gate/gate` | reachability | **LIVE** | reached from modules/autonomy_gate/__init__ |
| `module:autonomy_gate/risk_facts` | reachability | **LIVE** | reached from modules/spec_gate/gate |
| `module:backlog_autopilot/__init__` | reachability | **LIVE** | reached from commands/backlog-to-capability.md |
| `module:backlog_autopilot/engine` | reachability | **LIVE** | reached from modules/pp_agents/signals/backlog |
| `module:backlog_autopilot/inventory` | reachability | **LIVE** | reached from commands/backlog-to-capability.md |
| `module:backlog_autopilot/ledger` | reachability | **LIVE** | reached from hooks/backlog_ledger_refresh.js |
| `module:backlog_autopilot/promotion` | reachability | **LIVE** | reached from commands/backlog-to-capability.md |
| `module:backlog_autopilot/stop1_queue` | reachability | **LIVE** | reached from commands/cpp-stop-ledger.md |
| `module:backlog_autopilot/tracked` | reachability | **LIVE** | reached from commands/what-now.md |
| `module:backlog_autopilot/webslice` | reachability | **LIVE** | reached from commands/backlog-to-capability.md |
| `module:backup/__init__` | reachability | **LIVE** | reached from package-init of backup/retention |
| `module:backup/backup` | reachability | **LIVE** | reached from commands/backup.md |
| `module:backup/retention` | reachability | **LIVE** | reached from modules/rollback/source_selector |
| `module:backup/test_v_block` | reachability | **LIVE** | reached from modules/backup/__init__ |
| `module:backup/verify_restore` | reachability | **LIVE** | reached from modules/backup/__init__ |
| `module:capability_runtime/__init__` | reachability | **LIVE** | reached from tools/test_capability_runtime.py |
| `module:capability_runtime/agent_resolver` | reachability | **LIVE** | reached from modules/capability_runtime/agent_telemetry |
| `module:capability_runtime/agent_resolver_cli` | reachability | **LIVE** | reached from modules/capability_runtime/agent_resolver |
| `module:capability_runtime/agent_spec` | reachability | **LIVE** | reached from live:cpp-carrier-investigator.md |
| `module:capability_runtime/agent_telemetry` | reachability | **LIVE** | reached from modules/cognitive_os/co_12_telemetry |
| `module:capability_runtime/applicability` | reachability | **LIVE** | reached from commands/capability.md |
| `module:capability_runtime/contract` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:capability_runtime/corpus_adapter` | reachability | **LIVE** | reached from commands/capability.md |
| `module:capability_runtime/derivatives` | reachability | **LIVE** | reached from tools/seed_signup_derivative.py |
| `module:capability_runtime/enrichment` | reachability | **LIVE** | reached from tools/design_gate.py |
| `module:capability_runtime/invocation` | reachability | **LIVE** | reached from modules/capability_runtime/__init__ |
| `module:capability_runtime/retirement` | reachability | **LIVE** | reached from commands/capability.md |
| `module:cascade_prevention/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:cascade_prevention/blocker` | reachability | **LIVE** | reached from modules/cascade_prevention/__init__ |
| `module:cascade_prevention/dangerous_cmds` | reachability | **LIVE** | reached from hooks/cascade_check_bash.js |
| `module:cascade_prevention/engine` | reachability | **LIVE** | reached from hooks/cascade_check_bash.js |
| `module:cascade_prevention/predictive` | reachability | **LIVE** | reached from modules/cascade_prevention/engine |
| `module:cascade_prevention/surfaces` | reachability | **LIVE** | reached from modules/cascade_prevention/__init__ |
| `module:cascade_prevention/types` | reachability | **LIVE** | reached from modules/cascade_prevention/__init__ |
| `module:cascade_prevention/verification_state` | reachability | **LIVE** | reached from hooks/cascade_check_bash.js |
| `module:ccf/__init__` | reachability | **LIVE** | reached from CLAUDE.md |
| `module:ccf/artifact_compiler` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/asset_validator` | reachability | **LIVE** | reached from modules/ccf/kit_readiness |
| `module:ccf/brand_book` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/brand_color` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/brand_release` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/brand_review` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/brand_truth` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/cli` | reachability | **LIVE** | reached from CLAUDE.md |
| `module:ccf/config_schema` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/contract_engine` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/creative_checks` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/critique` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/evaluation_engine` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/identity_set` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/kit_readiness` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/knowledge_feed` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/model_adapter` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/prompt_compiler` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/provider_policy` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/release_manager` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/techniques` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/territories` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/trace_lane` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:ccf/trademark_scanner` | reachability | **LIVE** | reached from modules/ccf/cli |
| `module:ccf/visual_dna` | reachability | **LIVE** | reached from modules/ccf/creative_checks |
| `module:cdio/__init__` | reachability | **LIVE** | reached from commands/cognitive-load.md |
| `module:cdio/bus_bridge` | reachability | **LIVE** | reached from live:cdio-core.md |
| `module:cdio/componentry_catalog` | reachability | **LIVE** | reached from live:cdio-core.md |
| `module:cdio/design_route` | reachability | **LIVE** | reached from tools/design_donegate_stop.py |
| `module:cdio/legal_surface` | reachability | **LIVE** | reached from live:cdio-core.md |
| `module:cdio/motion_patterns` | reachability | **LIVE** | reached from tools/design_gate.py |
| `module:cdio/scorer` | reachability | **LIVE** | reached from commands/liveness.md |
| `module:cdio/taste` | reachability | **LIVE** | reached from tools/design_donegate_stop.py |
| `module:cdio/telemetry` | reachability | **LIVE** | reached from tools/test_cdio.py |
| `module:cdio/ux_contracts` | reachability | **LIVE** | reached from modules/cdio/design_route |
| `module:code-review/__init__` | reachability | **LIVE** | reached from package-init of code-review/test_v_block |
| `module:code-review/code_reviewer` | reachability | **LIVE** | reached from commands/code-review.md |
| `module:code-review/test_closed_loop` | reachability | **LIVE** | reached from modules/code-review/code_reviewer |
| `module:code-review/test_combined_gate` | reachability | **LIVE** | reached from modules/code-review/code_reviewer |
| `module:code-review/test_v_block` | reachability | **LIVE** | reached from modules/intent_verified/join |
| `module:code_review/__init__` | reachability | **LIVE** | reached from live:pp-code-reviewer.md |
| `module:cognitive_load/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:cognitive_load/load` | reachability | **LIVE** | reached from commands/cognitive-load.md |
| `module:cognitive_os/__init__` | reachability | **LIVE** | reached from commands/cognitive-load.md |
| `module:cognitive_os/co_12_telemetry` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:cognitive_os/context` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |
| `module:cognitive_os/hibernate_runner` | reachability | **LIVE** | reached from tools/run_hibernation.py |
| `module:cognitive_os/hibernation` | reachability | **LIVE** | reached from modules/cognitive_os/hibernate_runner |
| `module:cognitive_os/loop_budget` | reachability | **LIVE** | reached from modules/product_demo/cli |
| `module:cognitive_os/process_governor` | reachability | **LIVE** | reached from CLAUDE.md |
| `module:cognitive_os/registry` | reachability | **LIVE** | reached from modules/cognitive_os/router |
| `module:cognitive_os/router` | reachability | **LIVE** | reached from modules/cognitive_os/co_12_telemetry |
| `module:cognitive_os/scheduler` | reachability | **LIVE** | reached from modules/cognitive_os/process_governor |
| `module:context_budget/__init__` | reachability | **LIVE** | reached from tools/gsd_epoch.py |
| `module:context_budget/meter` | reachability | **LIVE** | reached from modules/context_budget/__init__ |
| `module:contract_fabric/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:contract_fabric/side_effect_ledger` | reachability | **LIVE** | reached from modules/contract_fabric/__init__ |
| `module:cost_collapse/__init__` | reachability | **LIVE** | reached from package-init of cost_collapse/router |
| `module:cost_collapse/router` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:cpc_os/__init__` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:cpc_os/auto_reset_orchestrator` | reachability | **LIVE** | reached from commands/auto-reset.md |
| `module:cpc_os/backlog` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/beacon` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:cpc_os/context_monitor` | reachability | **LIVE** | reached from commands/auto-reset.md |
| `module:cpc_os/handoff` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/heartbeat` | reachability | **LIVE** | reached from modules/cpc_os/snapshot |
| `module:cpc_os/recovery` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/registry` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:cpc_os/restart` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/router` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/snapshot` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:cpc_os/switch` | reachability | **LIVE** | reached from modules/cpc_os/__init__ |
| `module:cpc_os/topology_reconcile` | reachability | **LIVE** | reached from modules/cpc_os/vscode_autorun |
| `module:cpc_os/vscode_autorun` | reachability | **LIVE** | reached from commands/restore-panes.md |
| `module:cpc_os/work_state_saver` | reachability | **LIVE** | reached from commands/auto-reset.md |
| `module:craif/__init__` | reachability | **LIVE** | reached from package-init of craif/diagnosis |
| `module:craif/adapter_conformance` | reachability | **LIVE** | reached from commands/craif-conformance.md |
| `module:craif/diagnosis` | reachability | **LIVE** | reached from modules/skill_router/skill_index |
| `module:dataset_first/__init__` | reachability | **LIVE** | reached from package-init of dataset_first/knowledge_sufficiency |
| `module:dataset_first/calibrator` | reachability | **LIVE** | reached from modules/dataset_first/__init__ |
| `module:dataset_first/classifier` | reachability | **LIVE** | reached from modules/dataset_first/__init__ |
| `module:dataset_first/knowledge_sufficiency` | reachability | **LIVE** | reached from modules/decision_review/decision_kernel |
| `module:dataset_first/manifest` | reachability | **LIVE** | reached from modules/dataset_first/__init__ |
| `module:dataset_first/necessity_record` | reachability | **LIVE** | reached from modules/dataset_first/__init__ |
| `module:decision_review/__init__` | reachability | **LIVE** | reached from tools/test_uceimr_residues.py |
| `module:decision_review/accountability` | reachability | **LIVE** | reached from modules/decision_review/outcome_recorder |
| `module:decision_review/decision_kernel` | reachability | **LIVE** | reached from modules/decision_review/__init__ |
| `module:decision_review/decision_record` | reachability | **LIVE** | reached from tools/test_uceimr_residues.py |
| `module:decision_review/epistemic_algebra` | reachability | **LIVE** | reached from modules/decision_review/decision_kernel |
| `module:decision_review/outcome_recorder` | reachability | **LIVE** | reached from tools/test_uceimr_residues.py |
| `module:decision_review/proactive_scanner` | reachability | **LIVE** | reached from modules/decision_review/__init__ |
| `module:decision_review/providers` | reachability | **LIVE** | reached from modules/decision_review/decision_kernel |
| `module:decision_review/recurrence` | reachability | **LIVE** | reached from modules/decision_review/decision_kernel |
| `module:dependency_sovereignty/__init__` | reachability | **LIVE** | reached from package-init of dependency_sovereignty/sovereignty |
| `module:dependency_sovereignty/sovereignty` | reachability | **LIVE** | reached from commands/dependency-sovereignty.md |
| `module:deployment/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:deployment/deploy` | reachability | **LIVE** | reached from commands/deploy.md |
| `module:deployment/healthcheck` | reachability | **LIVE** | reached from commands/rollback.md |
| `module:done_gate/__init__` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:done_gate/artifact_done_gate` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:done_gate/strength_ladder` | reachability | **LIVE** | reached from commands/surface-architecture.md |
| `module:drift_registry/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:drift_registry/registry` | reachability | **LIVE** | reached from commands/drift-registry.md |
| `module:duplicate_to_advantage/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:duplicate_to_advantage/d2a_engine` | reachability | **LIVE** | reached from hooks/d2a_gate.js |
| `module:duplicate_to_advantage/provenance` | reachability | **LIVE** | reached from modules/duplicate_to_advantage/d2a_engine |
| `module:error_prevention/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:error_prevention/premise_verifier` | reachability | **LIVE** | reached from live:pp-premise-guardian.md |
| `module:execution_env/__init__` | reachability | **LIVE** | reached from tools/pre_compact_vault_dump.py |
| `module:fable_distillation/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:fable_distillation/epistemic_ladder` | reachability | **LIVE** | reached from modules/decision_review/epistemic_algebra |
| `module:fable_distillation/fd_04_prover` | reachability | **LIVE** | reached from modules/fable_distillation/epistemic_ladder |
| `module:fable_distillation/fd_07_flywheel` | reachability | **LIVE** | reached from hooks/hook-dispatcher.js |
| `module:fable_distillation/federated_ledger` | reachability | **LIVE** | reached from modules/frontier_intelligence/token_irr |
| `module:fable_distillation/ukdl_queue` | reachability | **LIVE** | reached from commands/ukdl-queue.md |
| `module:founder_os/__init__` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:founder_os/assessment` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:founder_os/compiler` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:founder_os/evolution` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:founder_os/kernel` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:frontier_intelligence/__init__` | reachability | **LIVE** | reached from package-init of frontier_intelligence/corpus_roi |
| `module:frontier_intelligence/corpus_roi` | reachability | **LIVE** | reached from modules/decision_review/proactive_scanner |
| `module:frontier_intelligence/evolution_engine` | reachability | **LIVE** | reached from modules/duplicate_to_advantage/d2a_engine |
| `module:frontier_intelligence/question_harvester` | reachability | **LIVE** | reached from modules/akos_knowledge/__init__ |
| `module:frontier_intelligence/token_irr` | reachability | **LIVE** | reached from hooks/hook-dispatcher.js |
| `module:graphify/__init__` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:graphify/global_store` | reachability | **LIVE** | reached from tools/test_cdio.py |
| `module:graphify/indexer` | reachability | **LIVE** | reached from hooks/graph_first_gate.js |
| `module:graphify/session_writeback` | reachability | **LIVE** | reached from hooks/hook-dispatcher.js |
| `module:gsd_x/__init__` | reachability | **LIVE** | reached from tools/test_taste_absorption.py |
| `module:gsd_x/cli` | reachability | **LIVE** | reached from hooks/gsd_x_tier.js |
| `module:gsd_x/goal/__init__` | reachability | **LIVE** | reached from package-init of gsd_x/goal/judge |
| `module:gsd_x/goal/judge` | reachability | **LIVE** | reached from modules/keos_qwen/__init__ |
| `module:gsd_x/heartbeat` | reachability | **LIVE** | reached from hooks/gsd_x_tier.js |
| `module:gsd_x/mission/__init__` | reachability | **LIVE** | reached from modules/gsd_x/goal/__init__ |
| `module:gsd_x/prompt_origin` | reachability | **LIVE** | reached from tools/design_route_prompt.py |
| `module:gsd_x/recall` | reachability | **LIVE** | reached from modules/gsd_x/cli |
| `module:gsd_x/tier` | reachability | **LIVE** | reached from hooks/gsd_x_tier.js |
| `module:hard_rules/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:hard_rules/extractor` | reachability | **LIVE** | reached from tools/bug_to_hardrule.py |
| `module:hard_rules/residual` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:hard_rules/writer` | reachability | **LIVE** | reached from tools/bug_to_hardrule.py |
| `module:history_check/__init__` | reachability | **LIVE** | reached from modules/lease/store |
| `module:history_check/checkers` | reachability | **LIVE** | reached from modules/history_check/__init__ |
| `module:ias_c2/__init__` | reachability | **LIVE** | reached from package-init of ias_c2/opportunity_cost |
| `module:ias_c2/opportunity_cost` | reachability | **LIVE** | reached from commands/what-now.md |
| `module:intent_verified/__init__` | reachability | **LIVE** | reached from tools/intent_verify.py |
| `module:intent_verified/criteria` | reachability | **LIVE** | reached from modules/intent_verified/__init__ |
| `module:intent_verified/join` | reachability | **LIVE** | reached from modules/intent_verified/__init__ |
| `module:intent_verified/ratchet` | reachability | **LIVE** | reached from tools/intent_verify.py |
| `module:intent_verified/verdict` | reachability | **LIVE** | reached from modules/intent_verified/__init__ |
| `module:keos_qwen/__init__` | reachability | **LIVE** | reached from package-init of keos_qwen/outcome |
| `module:keos_qwen/outcome` | reachability | **LIVE** | reached from modules/provider_routing/router |
| `module:lease/__init__` | reachability | **LIVE** | reached from package-init of lease/store |
| `module:lease/store` | reachability | **LIVE** | reached from tools/gsdx_chain.py |
| `module:liveness/__init__` | reachability | **LIVE** | reached from tools/osr_audit.py |
| `module:liveness/callable_reach` | reachability | **LIVE** | reached from commands/liveness.md |
| `module:liveness/dispatch` | reachability | **LIVE** | reached from modules/liveness/callable_reach |
| `module:liveness/liveness_ledger` | reachability | **LIVE** | reached from commands/liveness.md |
| `module:liveness/reachability` | reachability | **LIVE** | reached from commands/liveness.md |
| `module:mirror_discovery/__init__` | reachability | **LIVE** | reached from tools/install_global_core.py |
| `module:mirror_discovery/discovery` | reachability | **LIVE** | reached from tools/drift_report.py |
| `module:monitoring/__init__` | reachability | **LIVE** | reached from commands/revenue-ready.md |
| `module:monitoring/monitor` | reachability | **LIVE** | reached from modules/uqf/auditor |
| `module:monitoring/observe` | reachability | **LIVE** | reached from live:pp-monitor.md |
| `module:one_shot/__init__` | reachability | **LIVE** | reached from commands/one-shot-compile.md |
| `module:one_shot/compiler` | reachability | **LIVE** | reached from commands/one-shot-compile.md |
| `module:one_shot/escalation` | reachability | **LIVE** | reached from commands/one-shot-compile.md |
| `module:one_shot/lock` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:one_shot/reasoning_route` | reachability | **LIVE** | reached from commands/one-shot-compile.md |
| `module:osa/__init__` | reachability | **LIVE** | reached from package-init of osa/never_again |
| `module:osa/dispatcher` | reachability | **LIVE** | reached from live:omni-singularity.md |
| `module:osa/gpu_eyes` | reachability | **LIVE** | reached from live:omni-singularity.md |
| `module:osa/never_again` | reachability | **LIVE** | reached from live:omni-singularity.md |
| `module:osa/osa_command` | reachability | **LIVE** | reached from modules/osa/dispatcher |
| `module:osa/throttle` | reachability | **LIVE** | reached from live:omni-singularity.md |
| `module:osr/__init__` | reachability | **LIVE** | reached from commands/osr.md |
| `module:osr/align` | reachability | **LIVE** | reached from tools/osr_audit.py |
| `module:osr/compare` | reachability | **LIVE** | reached from tools/osr_audit.py |
| `module:osr/model` | reachability | **LIVE** | reached from modules/osr/__init__ |
| `module:osr/ordering` | reachability | **LIVE** | reached from modules/osr/__init__ |
| `module:output_contracts/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:output_contracts/preconditions` | reachability | **LIVE** | reached from modules/output_contracts/__init__ |
| `module:output_contracts/validator` | reachability | **LIVE** | reached from modules/output_contracts/__init__ |
| `module:owner_queue/__init__` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:owner_queue/owner_queue` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:owner_queue/stop_ledger` | reachability | **LIVE** | reached from commands/cpp-stop-ledger.md |
| `module:parallel_mesh/__init__` | reachability | **LIVE** | reached from modules/cdio/bus_bridge |
| `module:parallel_mesh/pm_02_intent` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |
| `module:parallel_mesh/pm_03_bus` | reachability | **LIVE** | reached from modules/cdio/bus_bridge |
| `module:pp_agents/__init__` | reachability | **LIVE** | reached from package-init of pp_agents/proactive_dispatcher |
| `module:pp_agents/proactive_core` | reachability | **LIVE** | reached from hooks/bug-hunter-ceps-bridge.js |
| `module:pp_agents/proactive_dispatcher` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:pp_agents/signals/__init__` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/backlog` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/cascade` | reachability | **LIVE** | reached from live:pp-cascade-guard.md |
| `module:pp_agents/signals/code_quality` | reachability | **LIVE** | reached from hooks/uqf_pre_edit_gate.js |
| `module:pp_agents/signals/cost` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/error_recurrence` | reachability | **LIVE** | reached from live:pp-error-analyst.md |
| `module:pp_agents/signals/errors` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/health` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/lessons` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/premise_risk` | reachability | **LIVE** | reached from live:pp-premise-guardian.md |
| `module:pp_agents/signals/quality` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/sdd_tier` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/setup_scan` | reachability | **LIVE** | reached from modules/pp_agents/proactive_dispatcher |
| `module:pp_agents/signals/spec_compliance` | reachability | **LIVE** | reached from live:pp-spec-guardian.md |
| `module:pp_eval/__init__` | reachability | **LIVE** | reached from tools/pp_eval.py |
| `module:pp_eval/common` | reachability | **LIVE** | reached from tools/pp_eval.py |
| `module:pp_eval/floor` | reachability | **LIVE** | reached from commands/cost-autopsy.md |
| `module:pp_eval/harvest` | reachability | **LIVE** | reached from tools/pp_eval.py |
| `module:pp_eval/nightly` | reachability | **LIVE** | reached from tools/pp_eval.py |
| `module:pp_eval/runner` | reachability | **LIVE** | reached from modules/pp_eval/nightly |
| `module:pp_eval/verdict` | reachability | **LIVE** | reached from modules/pp_eval/nightly |
| `module:product_demo/__init__` | reachability | **LIVE** | reached from commands/product-demo.md |
| `module:product_demo/capture` | reachability | **LIVE** | reached from commands/product-demo.md |
| `module:product_demo/cli` | reachability | **LIVE** | reached from commands/product-demo.md |
| `module:product_demo/manifest` | reachability | **LIVE** | reached from tools/test_product_demo.py |
| `module:product_demo/runner` | reachability | **LIVE** | reached from commands/product-demo.md |
| `module:product_demo/spec` | reachability | **LIVE** | reached from tools/test_product_demo.py |
| `module:product_demo/stage` | reachability | **LIVE** | reached from tools/test_product_demo.py |
| `module:product_demo/timeline` | reachability | **LIVE** | reached from tools/test_product_demo.py |
| `module:product_demo/validate` | reachability | **LIVE** | reached from tools/test_product_demo.py |
| `module:provider_routing/__init__` | reachability | **LIVE** | reached from tools/mission_spend.py |
| `module:provider_routing/capital_authority` | reachability | **LIVE** | reached from tools/mission_spend.py |
| `module:provider_routing/ledger` | reachability | **LIVE** | reached from tools/gsd_mission.py |
| `module:provider_routing/router` | reachability | **LIVE** | reached from modules/provider_routing/__init__ |
| `module:provider_routing/workspace_registry` | reachability | **LIVE** | reached from tools/mission_spend.py |
| `module:recall_roi/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:recall_roi/recall_roi` | reachability | **LIVE** | reached from modules/recall_roi/__init__ |
| `module:repo_identity/__init__` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:repo_identity/identity` | reachability | **LIVE** | reached from tools/founder_round.py |
| `module:rollback/__init__` | reachability | **LIVE** | reached from modules/monitoring/observe |
| `module:rollback/rollback` | reachability | **LIVE** | reached from commands/rollback.md |
| `module:rollback/source_selector` | reachability | **LIVE** | reached from modules/rollback/rollback |
| `module:rollback/test_v_block` | reachability | **LIVE** | reached from modules/deployment/deploy |
| `module:rule_compiler/__init__` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:rule_compiler/compiler` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:rule_compiler/counterfactual` | reachability | **LIVE** | reached from tools/test_uceimr_residues.py |
| `module:rule_compiler/detectors` | reachability | **LIVE** | reached from modules/rule_compiler/counterfactual |
| `module:rule_compiler/digest` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:rule_compiler/effect_harness` | reachability | **LIVE** | reached from tools/test_uceimr_residues.py |
| `module:rule_compiler/parser` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:rule_compiler/reconcile` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:rule_compiler/schema` | reachability | **LIVE** | reached from tools/hardrule_compile.py |
| `module:sdd_os/__init__` | reachability | **LIVE** | reached from commands/sdd-os.md |
| `module:sdd_os/activation` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:sdd_os/prd_generator` | reachability | **LIVE** | reached from commands/prd-generate.md |
| `module:sdd_os/pre_exec_gate` | reachability | **LIVE** | reached from tools/sdd_os_cli.py |
| `module:sdd_os/readiness` | reachability | **LIVE** | reached from modules/sdd_os/pre_exec_gate |
| `module:sdd_os/scaffold` | reachability | **LIVE** | reached from tools/sdd_os_cli.py |
| `module:sdd_os/spec_binding` | reachability | **LIVE** | reached from tools/sdd_os_cli.py |
| `module:secret_firewall/__init__` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:secret_firewall/allowlist` | reachability | **LIVE** | reached from tools/secret_scan_repo.py |
| `module:secret_firewall/detector` | reachability | **LIVE** | reached from hooks/secret_firewall_gate.js |
| `module:secret_firewall/redactor` | reachability | **LIVE** | reached from tools/ceps.py |
| `module:secret_firewall/reporter` | reachability | **LIVE** | reached from modules/secret_firewall/__init__ |
| `module:session_delta/__init__` | reachability | **LIVE** | reached from package-init of session_delta/delta |
| `module:session_delta/delta` | reachability | **LIVE** | reached from hooks/session_delta_stop.js |
| `module:session_resilience/__init__` | reachability | **LIVE** | reached from tools/recovery_epoch_gate.py |
| `module:session_resilience/acceptance` | reachability | **LIVE** | reached from commands/recovery-verdict.md |
| `module:session_resilience/epoch` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:session_resilience/models` | reachability | **LIVE** | reached from tools/recovery_verdict.py |
| `module:session_resilience/power_beacon` | reachability | **LIVE** | reached from hooks/session_start_hub.js |
| `module:session_resilience/reentry` | reachability | **LIVE** | reached from tools/recovery_epoch_gate.py |
| `module:session_resilience/snapshot_versioning` | reachability | **LIVE** | reached from tools/pane_map_snapshot.py |
| `module:session_resilience/telemetry` | reachability | **LIVE** | reached from modules/session_resilience/reentry |
| `module:setup_os/__init__` | reachability | **LIVE** | reached from package-init of setup_os/registry |
| `module:setup_os/backlog_generator` | reachability | **LIVE** | reached from commands/setup-backlog.md |
| `module:setup_os/drift_detector` | reachability | **LIVE** | reached from commands/setup-drift.md |
| `module:setup_os/graph` | reachability | **LIVE** | reached from commands/capability.md |
| `module:setup_os/registry` | reachability | **LIVE** | reached from modules/pp_agents/signals/setup_scan |
| `module:setup_os/roi_analyzer` | reachability | **LIVE** | reached from commands/analyze-roi.md |
| `module:setup_os/scanner` | reachability | **LIVE** | reached from commands/scan-repo.md |
| `module:setup_os/secure_installer` | reachability | **LIVE** | reached from commands/setup-repo.md |
| `module:skill_router/__init__` | reachability | **LIVE** | reached from package-init of skill_router/intent_classifier |
| `module:skill_router/intent_classifier` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:skill_router/skill_index` | reachability | **LIVE** | reached from tools/jit_skill_loader.py |
| `module:sleepless_qa/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:sleepless_qa/healer/__init__` | reachability | **LIVE** | reached from package-init of sleepless_qa/healer/orchestrator |
| `module:sleepless_qa/healer/orchestrator` | reachability | **LIVE** | reached from modules/execution_env/__init__ |
| `module:spec_gate/__init__` | reachability | **LIVE** | reached from tools/seed_capability_contracts.py |
| `module:spec_gate/gate` | reachability | **LIVE** | reached from CLAUDE.md |
| `module:sqi/__init__` | reachability | **LIVE** | reached from tools/usea_ownership_audit.py |
| `module:sqi/baseline_guardian` | reachability | **LIVE** | reached from modules/sqi/__init__ |
| `module:sqi/environment_qualifier` | reachability | **LIVE** | reached from tools/usea_outcome_contrast.py |
| `module:sqi/floor_guard` | reachability | **LIVE** | reached from modules/skill_router/skill_index |
| `module:sqi/reconcile` | reachability | **LIVE** | reached from modules/sqi/__init__ |
| `module:sqi/repo_reality_scanner` | reachability | **LIVE** | reached from modules/sqi/__init__ |
| `module:sqi/weakening_baseline` | reachability | **LIVE** | reached from modules/sqi/__init__ |
| `module:sqi/weakening_detectors` | reachability | **LIVE** | reached from modules/sqi/__init__ |
| `module:surface_architecture/__init__` | reachability | **LIVE** | reached from tools/seed_surface_architecture_contract.py |
| `module:surface_architecture/archetypes` | reachability | **LIVE** | reached from tools/test_surface_architecture.py |
| `module:surface_architecture/boundaries` | reachability | **LIVE** | reached from tools/test_surface_architecture.py |
| `module:surface_architecture/context` | reachability | **LIVE** | reached from tools/test_surface_architecture.py |
| `module:surface_architecture/resolver` | reachability | **LIVE** | reached from commands/surface-architecture.md |
| `module:surface_architecture/verticals/__init__` | reachability | **LIVE** | reached from tools/seed_signup_derivative.py |
| `module:surface_architecture/verticals/signup` | reachability | **LIVE** | reached from commands/surface-architecture.md |
| `module:tower/__init__` | reachability | **LIVE** | reached from tools/family_baseline.py |
| `module:tower/baselines` | reachability | **LIVE** | reached from tools/family_baseline.py |
| `module:tower/capsule` | reachability | **LIVE** | reached from task:tower_capsule.py |
| `module:tower/checks` | reachability | **LIVE** | reached from tools/test_taste_absorption.py |
| `module:tower/donegate` | reachability | **LIVE** | reached from tools/family_baseline.py |
| `module:tower/families` | reachability | **LIVE** | reached from tools/family_donegate_stop.py |
| `module:tower/ratchet` | reachability | **LIVE** | reached from tools/family_baseline.py |
| `module:tower/select` | reachability | **LIVE** | reached from tools/family_baseline.py |
| `module:uqf/__init__` | reachability | **LIVE** | reached from commands/cognitive-load.md |
| `module:uqf/anti_patterns` | reachability | **LIVE** | reached from live:pp-uqf-auditor.md |
| `module:uqf/auditor` | reachability | **LIVE** | reached from tools/uqf_audit.py |
| `module:uqf/principles/__init__` | reachability | **LIVE** | reached from live:pp-uqf-auditor.md |
| `module:uqf/principles/aaa_test_pattern` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/error_never_silent` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/false_positives_catalog` | reachability | **LIVE** | reached from live:pp-code-reviewer.md |
| `module:uqf/principles/pre_report_gate` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/prompt_defense_baseline` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/proof_triad` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/severity_table` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:uqf/principles/tdd_workflow` | reachability | **LIVE** | reached from modules/skill_router/skill_index |
| `module:uqf/principles/zero_findings_valid` | reachability | **LIVE** | reached from modules/uqf/principles/__init__ |
| `module:wrapper/__init__` | reachability | **LIVE** | reached from package-init of wrapper/prelaunch |
| `module:wrapper/auto_resumer` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |
| `module:wrapper/cost_gate` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |
| `module:wrapper/prelaunch` | reachability | **LIVE** | reached from modules/cognitive_os/scheduler |
| `module:wrapper/repo_coordinator` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |
| `module:wrapper/turn_counter` | reachability | **LIVE** | reached from modules/wrapper/prelaunch |

Non-LIVE rows are the ship->silence gap made visible. A row here is the authoritative liveness fact -- not a lesson rediscovered sessions later.
