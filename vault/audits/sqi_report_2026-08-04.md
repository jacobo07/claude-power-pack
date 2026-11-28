# SQI Report — claude-power-pack

> Generated 2026-08-04 16:45 UTC by `tools/run_sqi.py`. Commit `db0f463d`.
> The executable layer of the SQI corpus. Doctrine: `vault/knowledge_base/sqi/`.

## Verdict

- **Baseline guardian:** `BASELINE_PASS`
- **Weakening detectors:** `WEAKENING_REVIEW`
- **Signal integrity:** `PARTIAL_GREEN` → ontology `PARTIALLY-VERIFIED`
- **Environment:** `PARTIALLY_QUALIFIED` — verdict ceiling: per-surface; UNVERIFIED or BLOCKED for the unobserved
- **Reach under the authoritative invocation:** `MEASURED`
- **Orphaned test files:** **110** of 143 authored

## Baseline guardian (SQI-02 Part XII)

BASELINE_PASS: 426 executed across 2 root(s), 143 authored, reach=23.1% (stable)

Baseline: `sqi_baseline.json` · environment `b5ec3ed51c2f23b1` · ratcheted this run: False

## Weakening detectors (SQI-02 Part XV)

WEAKENING_REVIEW: 143 file(s) tracked, 3116 assertion(s), 1 for review, 1 advisory, 24 unknown, 11 verifying NOTHING. No assertion was lost.

The guardian above gates **counts**, so it catches deletion, the skip, and the relocation. Weakening lowers **no count at all**: the file is present, the case is collected, the case passes, and the protection is gone (§15.1). These gates read the **content** of the surviving tests.

### For review (1) — candidates, never verdicts

§15.3 and §15.4 are explicit that these produce a *candidate list for review rather than a verdict*: a broad handler is sometimes correct, and there is **no counting detector for the unreal fixture** — claiming one would be dishonest. A gate that failed a build on either would be wrong often enough to be switched off, and a switched-off gate protects nothing.

- `handlers` `tools/test_uceimr_residues.py`: 3 → 4

### Over-mocking advisories (1)

Files with ≥4 mocked collaborators. Past that point the unit under test is the only real object in the room, and the test is asserting that a function calls the stubs it was told to call (§15.6). Advisory: the smell may predate this commit, and a gate that fails a build for a condition the current change did not cause is a gate that gets disabled.

- `tests/test_sqi_engine.py`: 4 mocked collaborators

### Files that verify nothing (11)

No assertion of any recognized form, and no exit-code gate. **A test with zero assertions is not a test; it is an execution, and every runner reports it as passing** (§15.2). These are also the one population this layer can never protect: their count is zero, and **zero cannot fall**.

- `modules/auto-testing/auto_test.py`
- `tools/test_atomic_branding.py`
- `tools/test_ceps_edge_cases.py`
- `tools/test_ceps_full_cycle.py`
- `tools/test_executionos_lite.py`
- `tools/test_governance_overlay.py`
- `tools/test_karimo.py`
- `tools/test_lateral_thinking.py`
- `tools/test_mirror_parity.py`
- `tools/test_tis_core.py`
- `tools/test_tis_e2e.py`

### Assertion count inapplicable (24)

These files gate on a **non-zero exit code**, not on an assertion — the estate's results-table idiom. Recording them as zero assertions would have been the worst available answer: it would call them unprotected *and* hand the gate a number that can never raise an alarm. They are `UNKNOWN` and tracked **by content hash only** (gate C). *Zero is a measurement; this is the absence of one.*

- `_logs/_m3_backlog_signal_test.py`
- `_logs/_m4_oneshot_jit_test.py`
- `modules/arch-decision/test_closed_loop.py`
- `modules/arch-decision/test_v_block.py`
- `modules/backup/test_v_block.py`
- `modules/code-review/test_closed_loop.py`
- `modules/code-review/test_combined_gate.py`
- `modules/code-review/test_v_block.py`
- `modules/deployment/test_v_block.py`
- `modules/rollback/test_v_block.py`
- `tests/test_mistake_frequency_xplat.py`
- `tools/ghost_driver_test.py`
- … and 12 more

**Not detected here, and declared rather than faked:** the lowered threshold (§15.7) needs a threshold inventory that does not exist in this repository, and the unreal fixture (§15.4) has no counting detector by the Part's own admission. The tautological assertion (§15.8) is detectable **only** by a mutation probe — `--mutation-probe` runs it; it executes tests and mutates source, so it is never part of a default measurement.

## Findings

- INERT-IN-ROOT (4): authored test files that live INSIDE a canonical invocation's root and yield zero collected cases. They are inside the reach boundary and protect nothing. The founding audit counted these as reached, because it counted files in the directory rather than identities in the manifest: ['tests/test_globalization.py', 'tests/test_graphify_live.py', 'tests/test_hooks_registration.py', 'tests/test_mistake_frequency_xplat.py']

## 1. Repository reality (SQI-01)

- Languages: python, javascript
- Domains: agent_system, prompt_system, content_vault, frontend_application, cli_tool, hybrid_monorepo, library
- Lock state: python=UNLOCKED, javascript=UNLOCKED
- Authored test artifacts: 148
- Discovery rule hits: `{"python:test_*.py": 130, "python:*_test.py": 13, "javascript:*.test.js": 5}`
- **Engine uncertainty:** 2 files matched no rule but live where tests live

## 2. Environment qualification (SQI-03)

| gate | result | observed |
|---|---|---|
| `host_census` | PASS | Windows 11 / py3.12.10 |
| `toolchain_presence` | PASS | present: ['python', 'javascript']; absent: [] |
| `toolchain_version` | PASS | python=Python 3.12.10; javascript=v24.15.0 |
| `dependency_resolvability` | UNKNOWN | manifest present with no resolved lock: ['python', 'javascript'] |
| `build_reachability` | PASS | pytest 9.0.3 |
| `service_availability` | UNKNOWN | no external service contract declared; not evaluated |
| `harness_containment` | UNKNOWN | requires a differential observation around a run; not performed |

## 3. Test reach reconciliation (SQI-02)

### Canonical invocation set

| oracle | command | authoritative | status | exit | files | cases | verdict |
|---|---|---|---|---|---|---|---|
| documentation | `pytest tests/` | no | `OK` | 0 | 3 | 86 | `PARTIAL_GREEN` |
| zero_arg_default | `pytest` | **yes** | `OK` | 2 | 33 | 340 | `PARTIAL_GREEN` |

Precedence (SQI-02 §9.4): a CI job is authoritative where one exists, because it is the only oracle backed by an observation rather than an intention. Where none exists, the zero-argument default is authoritative — it is what a human, a hook, or an agent with no prior context will actually type. **Documentation is never authoritative.**

### Metrics

| metric | value |
|---|---|
| Test File Reach | 23.1% (33/143) |
| Test Case Reach | UNKNOWN |
| Suite Activation Ratio | 36.4% |
| **Orphaned Test Count** | **110** (absolute) |
| Orphaned Ratio | 76.9% |
| Silent Collection Loss | 5 |
| Executed Protection Ratio | 43.6% |
| Surprise set (self-audit) | 0 |
| Hermetic runs | 3 → stable: True |

Test Case Reach is `UNKNOWN` and is not estimated. Establishing it requires parsing every orphaned file, which nothing in this pipeline has ever done. **The unknown is the finding** (SQI-02 §7.6): a repository that cannot state how many cases it has authored cannot compute the metric that would tell it how many are protecting anything, and an engine that filled the gap with an estimate would manufacture the exact false confidence it exists to destroy.

### Self-reach (mandatory — SQI-02 §5.10)

- Engine: `modules/sqi` · reached: **True** · report admissible: **True**
- exercised by `tests/test_sqi_engine.py`
- exercised by `tools/test_redteam_protocol.py`

*An auditor exempt from its own audit is not an auditor.* A report without a positive self-reach assertion is inadmissible.

### Unprotected surface (44 elements)

Module packages with **zero references from any test the canonical invocation reaches**. This is the only metric here whose denominator is risk rather than tests (SQI-02 §8.6) — the metric that catches a green suite standing beside an unprotected surface.

- `modules/agent-governance`
- `modules/agent-lightning`
- `modules/alert_escalation`
- `modules/auto-testing`
- `modules/autoresearch`
- `modules/backlog_autopilot`
- `modules/backup`
- `modules/bug-hunter`
- `modules/cascade_prevention`
- `modules/cdio`
- `modules/code-review`
- `modules/code_review`
- `modules/daemon`
- `modules/deep-research`
- `modules/design-md`
- `modules/duplicate_to_advantage`
- `modules/error_prevention`
- `modules/executionos-lite`
- `modules/fable_distillation`
- `modules/governance-overlay`
- `modules/graphify`
- `modules/hard_rules`
- `modules/ias_c2`
- `modules/infrastructure`
- `modules/karimo-harness`
- `modules/memory-engine`
- `modules/mirror_discovery`
- `modules/omnicapture`
- `modules/omniram-sentinel`
- `modules/osr`
- `modules/output_contracts`
- `modules/refcheck`
- `modules/rtk-core`
- `modules/rule_compiler`
- `modules/secret_firewall`
- `modules/session-continuity`
- `modules/session_delta`
- `modules/session_resilience`
- `modules/skill_router`
- `modules/sleepless_qa`
- `modules/sweep_enforcer`
- `modules/token-optimizer`
- `modules/universal-meta-systems`
- `modules/zero-crash`

### Orphaned test files (110)

The list, not the percentage. A reader shown 98 paths reacts differently from a reader shown a percentage, and the difference in reaction is the entire point of publishing it (SQI-02 §8.2).

- `_logs/_m1_secret_firewall_test.py`
- `_logs/_m3_backlog_signal_test.py`
- `_logs/_m4_cascade_prevention_test.py`
- `_logs/_m4_oneshot_jit_test.py`
- `_logs/_m5_output_contracts_test.py`
- `_logs/_m6_one_shot_test.py`
- `_logs/_m7_cost_collapse_test.py`
- `_logs/_m8_backlog_test.py`
- `_logs/_m9_cpc_os_test.py`
- `modules/arch-decision/test_closed_loop.py`
- `modules/arch-decision/test_v_block.py`
- `modules/auto-testing/auto_test.py`
- `modules/backup/test_v_block.py`
- `modules/code-review/test_closed_loop.py`
- `modules/code-review/test_combined_gate.py`
- `modules/code-review/test_v_block.py`
- `modules/deployment/test_v_block.py`
- `modules/rollback/test_v_block.py`
- `tests/test_globalization.py`
- `tests/test_graphify_live.py`
- `tests/test_hooks_registration.py`
- `tests/test_mistake_frequency_xplat.py`
- `tools/ghost_driver_test.py`
- `tools/lazarus_forensic_test.py`
- `tools/shadow_sandbox_test.py`
- `tools/test_adapter_conformance.py`
- `tools/test_ads.py`
- `tools/test_alert_escalation.py`
- `tools/test_atomic_branding.py`
- `tools/test_autoresearch_vps.py`
- `tools/test_build_everything.py`
- `tools/test_cdio.py`
- `tools/test_ceps_closed_loop.py`
- `tools/test_ceps_edge_cases.py`
- `tools/test_ceps_full_cycle.py`
- `tools/test_co12_readiness_telemetry.py`
- `tools/test_cognitive_leak_taxonomy.py`
- `tools/test_conversation_quality_audit.py`
- `tools/test_cpc_snapshot.py`
- `tools/test_crawl_os.py`
- `tools/test_daif.py`
- `tools/test_daif_session_compiler.py`
- `tools/test_daif_two_arm_trial.py`
- `tools/test_dataset_build.py`
- `tools/test_dataset_first_protocol.py`
- `tools/test_design_gate.py`
- `tools/test_duplicate_to_advantage.py`
- `tools/test_enforcement_systems.py`
- `tools/test_executionos_lite.py`
- `tools/test_fable_distillation.py`
- `tools/test_faitp_contrast.py`
- `tools/test_faitp_debts.py`
- `tools/test_frontier_intelligence_os.py`
- `tools/test_governance_overlay.py`
- `tools/test_governance_propagation.py`
- `tools/test_hard_rules.py`
- `tools/test_hook_hubs.py`
- `tools/test_ias.py`
- `tools/test_ias_c2_opportunity_cost.py`
- `tools/test_jit_performance.py`
- `tools/test_jit_triggers.py`
- `tools/test_karimo.py`
- `tools/test_lateral_thinking.py`
- `tools/test_manual_tools_automation.py`
- `tools/test_meta_systems_runtime.py`
- `tools/test_mirror_discovery.py`
- `tools/test_mirror_parity.py`
- `tools/test_monitoring.py`
- `tools/test_osa.py`
- `tools/test_osr.py`
- `tools/test_output_contract_stop.py`
- `tools/test_parallel_mesh.py`
- `tools/test_pp_activation.py`
- `tools/test_prompt_minimalism.py`
- `tools/test_reachability.py`
- `tools/test_recovery_control_plane.py`
- `tools/test_recovery_epoch.py`
- `tools/test_recovery_verdict.py`
- `tools/test_restart_and_lag.py`
- `tools/test_restart_kclear.py`
- `tools/test_restore_all_panes.py`
- `tools/test_rule_effects.py`
- `tools/test_sdd_os.py`
- `tools/test_sdd_os_activation.py`
- `tools/test_session_delta.py`
- `tools/test_session_resilience.py`
- `tools/test_session_resilience_build.py`
- `tools/test_setup_os.py`
- `tools/test_sleepy_skills.py`
- `tools/test_sovereign.py`
- `tools/test_spec_department.py`
- `tools/test_spec_driven.py`
- `tools/test_speckit.py`
- `tools/test_sqi.py`
- `tools/test_sqi_ratchet.py`
- `tools/test_strategic_gaps.py`
- `tools/test_tco.py`
- `tools/test_tco_tracking.py`
- `tools/test_tis_core.py`
- `tools/test_tis_e2e.py`
- `tools/test_token_corpus_audit.py`
- `tools/test_topology_reconcile.py`
- `tools/test_uceimr_residues.py`
- `tools/test_uqf.py`
- `tools/test_vague_lint.py`
- `tools/test_vscode_autorun.py`
- `tools/test_wave_stagger.py`
- `tools/test_weekly_burn_tracking.py`
- `tools/test_wrapper.py`
- `tools/test_zero_command.py`

## Reproduce

```
python tools/run_sqi.py
```
