---
phase: 07-w6-compounding-execution-intelligence-priors-feeding-the-rou
plan: 02
subsystem: durable_job priors + router + store + job CLI + transcript reader
tags: [uaef, w6, priors, held-out, rollback]
requires: [07-01]
provides: [versioned duration priors, temporal held-out evaluation, router precedence, priors CLI, scrubbed report]
affects: [modules/durable_job/router.py, modules/durable_job/store.py, tools/job.py, tools/transcript_events.py]
key-files:
  created:
    - modules/durable_job/priors.py
    - tools/test_durable_job_priors.py
  modified:
    - modules/durable_job/store.py
    - modules/durable_job/router.py
    - tools/job.py
    - tools/transcript_events.py
key-decisions:
  - "Code for all three tasks written in one pass and committed together (0d4324cbe); the gates are grouped by task in the suite. Deviation from per-task commits, no behaviour change"
  - "Rollback follows an append-only prior_activation log (plan-check W2), so a version already rolled back is never revived"
  - "Both drill probes run in-process (plan-check W1); the job.py subprocess check sits only in the gate body"
metrics:
  plan_start_sha: 47c608aaa
  commits: [0d4324cbe]
  completed: 2026-12-11
---

# 07-02 Summary: duration priors with provenance, held-out test and rollback

The W6 machinery exists end to end. Bash/PowerShell calls from transcripts, plus finished store attempts, become
versioned priors. Each prior is judged on a temporal 70/30 split against the static class default, and the router
uses only priors judged BETTER. 07-03 adds resource priors and the real build on this host.

## What was built
- **`modules/durable_job/priors.py`** (new):
  - Telemetry: `transcript_samples` and `store_samples`.
  - Evaluation: `temporal_split` (ties go to train) and `evaluate_class`. The metrics are log1p-MAE and modality
    agreement, computed with the router's own `modality_for`.
  - Versions: `build`, `show`, `evaluate_version` (recomputes, sets `reproduced`) and `rollback`.
  - Report: `build_report`, `scrub_violations` (allowlist; returns paths only) and `write_report` (refuses a
    dirty report).
  - Constants: `ESTIMATOR = w6-median-temporal70-log1p/1`, `MIN_TEST = 5`. Drill switch: `_TEMPORAL_SPLIT`.
- **`store.py`**, additive schema:
  - tables `prior_sample`, `prior_version`, `prior`, `prior_version_sample` and `prior_activation`, with immutability
    triggers on all five (prior_version is immutable except `active`) and a partial unique index allowing one active
    version;
  - verbs `insert_prior_samples`, `prior_samples`, `write_prior_version`, `active_prior`, `prior_versions`,
    `prior_rows`, `version_samples` and `rollback_prior`.
- **`router.py`**:
  - new functions `thresholds_for`, `modality_for` (decide uses both) and `priors_off`;
  - `CPP_DURABLE_JOB_PRIORS=off` ignores every prior, and `_REQUIRE_PROMOTED` is the drill switch;
  - expected-duration precedence: measured n>=3, then a BETTER active prior, then static;
  - the source reads `prior v<N> n=K`. The `unknown` class keeps its early return.
- **`tools/job.py`**: `priors build|show|eval|rollback` with `--json`, `--projects-dir`, `--project`,
  `--since-days` (30), `--version` and `--report`. The module is imported by name, so liveness sees it.
- **`tools/transcript_events.py`**, additive keys only:
  - tool_use `background` (run_in_background);
  - tool_result `interrupted` (toolUseResult.interrupted, or an is_error result whose text starts with
    `REJECTED_PREFIX`) and `backgrounded` (toolUseResult.backgroundTaskId).
  Both markers were checked as real on this host: the rejection prefix appears 15 times in 6 transcripts, and
  backgroundTaskId 391 times in 88.

## Verification (fresh runs)

| Suite | Result |
|---|---|
| `python tools/test_durable_job_priors.py` | 23/23, exit 0 (MUT-SHUFFLE red, MUT-PROMOTION red) |
| `python tools/test_durable_job_route.py` | 42/42 |
| `python tools/test_durable_job.py` | 23 passed |
| `python tools/test_durable_job_adapt.py` | 30/30 |
| `python tools/test_durable_job_int.py` | 24 passed |
| `python tools/test_durable_job_contract.py` | 14/14 |
| `python tools/test_durable_job_remote.py` | 29/29 |
| `python tools/test_hook_boundary.py` | 7/7 |
| `python tools/test_analyze_transcripts.py` | 30/30 (baseline before the reader edit: 30/30) |
| `python tools/test_reader_robustness.py` | 9/9 (baseline: 9/9) |
| `python modules/liveness/reachability.py` | exit 0; `durable_job/priors` REACHABLE via tools/job.py |

The plan expected 12 named gates for Task 2 and 9 for Task 3. The suite has the tracer, 11 lifecycle gates, 9
hygiene/safety gates and 2 drills, for 23 in total.

The first run showed 4/23 because of a test-side argv bug: `--project` was inserted between `--projects-dir` and its
value. After fixing the test helper the suite read 23/23, with no change to the code under test.

## Deviations
- **One commit for three tasks.** The module was written whole because Task 2 and Task 3 verbs share its internals.
  The gates are still grouped by task.
- **Extra immutability.** The activation log is also immutable and covered by V-DJ-PRIOR-IMMUTABLE (10 statements).
- **Store verb.** `prior_samples(kind)` was added; the plan's verb list did not name it, but build needs it to read
  persisted samples back.
- **Plan-check I3** (counting truncated commands) was not done. The report note on the 300-character bound covers it.

## Self-Check: PASSED
