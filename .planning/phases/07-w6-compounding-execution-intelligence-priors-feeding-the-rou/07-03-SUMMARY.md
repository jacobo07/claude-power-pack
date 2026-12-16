---
phase: 07-w6-compounding-execution-intelligence-priors-feeding-the-rou
plan: 03
subsystem: durable_job resource priors + real held-out run
tags: [uaef, w6, priors, rss, admission, done-gate]
requires: [07-02]
provides: [peak RSS telemetry, monotone-safe resource prior, 07-heldout.json (W6 done-gate evidence)]
affects: [modules/durable_job/procident.py, store.py, priors.py, admission.py, adapters/local.py, tools/job.py]
key-files:
  created:
    - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-heldout.json
  modified:
    - modules/durable_job/procident.py
    - modules/durable_job/store.py
    - modules/durable_job/priors.py
    - modules/durable_job/admission.py
    - modules/durable_job/adapters/local.py
    - tools/job.py
    - tools/test_durable_job_priors.py
key-decisions:
  - "Real build written to the DEFAULT store (~/.claude/state/durable_jobs.sqlite3): PROD-WRITE and DATA-HONESTY classes were compiled and read; they govern SaaS product surfaces (stores, Stripe, pg migrations, deploys), none this local advisory-router SQLite file. Additive immutable version; reversible via CPP_DURABLE_JOB_PRIORS=off or rollback after a later build"
  - "PeakRss is a 0.25 s daemon sampler (no poll points exist); child plus descendants; create_time-guarded; failed reads skipped, never 0"
  - "The resource learned term is global (largest SUFFICIENT class p90), entering admission only through max(configured, learned)"
metrics:
  plan_start_sha: cc98d9e5c
  commits: [a285b6623, 5786ce5b2]
  completed: 2026-12-11
---

# 07-03 Summary: resource priors and the real held-out run (W6 done-gate)

## The done-gate result (real data, this host)

`python tools/job.py priors build --json` ran on the default store, every project store under `~/.claude/projects`,
and the 30-day window. It exited 0 in 196.2 s and created **version 1**.
- **Input:** 2,326 transcript files, giving **1,043 samples**: 1,043 from transcripts and 0 from the store.
- **Exclusions:** background 1,294, interrupted 19, unpaired 4, unknown_class 37,678, negative_duration 0,
  lease_expired 0.

`priors eval --json` reports `reproduced: true`. `priors eval --report .../07-heldout.json` wrote the report. Verbatim:
- `overall`: **BETTER**
- `summary`: **"better: at least one class beat the static default on the held-out set"**

| class | n_train / n_test | prior s | static s | log1p-MAE prior / static | modality agreement prior / static | verdict |
|---|---|---|---|---|---|---|
| audit | 18 / 8 | 11.55 | 60 | 0.633 / 1.967 | 1.00 / 0.00 | BETTER |
| build | 161 / 69 | 52.25 | 180 | 1.008 / 1.811 | 0.464 / 0.464 | BETTER |
| install | 57 / 25 | 50.05 | 120 | 1.087 / 1.514 | 0.52 / 0.52 | BETTER |
| test-suite | 493 / 212 | 31.61 | 120 | 0.828 / 1.619 | 0.425 / 0.425 | BETTER |

**What the numbers say.** In all four classes the learned median predicts held-out durations better than the static
default, measured by log-MAE. Only **audit** changes the routing decision: 11.6 s routes SYNC where static 60 s routed
BACKGROUND, and the held-out modality agreement goes from 0.00 to 1.00. For build, install and test-suite the prior
is more accurate but still routes BACKGROUND, the same modality as static, so agreement is equal. Those three routing
decisions do not change.

The durations include permission and hook latency. Classification ran on the reader's redacted text, which is capped
at 300 characters. Both caveats are written into the report's notes.

**Resource priors:** all four rows are INSUFFICIENT (n 0, p90 NULL), because the store holds no attempts yet. That is
honest, not a failure. Admission keeps the configured per_job_mb 1500.

## What was built
- **`procident.PeakRss`**:
  - a daemon thread samples every 0.25 s, from `identify` until communicate returns;
  - it measures the root plus its recursive children;
  - samples stop once the root's create_time no longer matches;
  - a failed read is skipped, and `stop()` returns MB or None.
- **Both local spawn sites** (`job.py run` inline and `LocalAdapter`) record `attempt.peak_rss_mb` before any
  terminal verb. `job.py run --json` prints `peak_rss_mb`, or null when nothing was measured.
- **Store**:
  - the `peak_rss_mb` column with an idempotent ALTER migration;
  - `record_peak_rss` (fenced; writes only a positive real number);
  - `active_resource_prior` (the largest SUFFICIENT value).
- **Priors**:
  - resource samples come from store attempts;
  - a nearest-rank p90 row per class is SUFFICIENT at n>=5 and INSUFFICIENT (NULL) below that;
  - the report's `resource` rows carry class, n, p90_mb and verdict.
- **Admission**: `cap(store=, env=)` sets `per_job_mb = max(configured, learned)` and reports
  `per_job_mb_configured`, `per_job_mb_learned` and `per_job_source`. `CPP_DURABLE_JOB_PRIORS=off` ignores the
  learned value. `_ONLY_TIGHTEN` is the drill switch, and `admit` passes its store through.
- **Gates (12 new)**:
  - RESOURCE-TRACER: 5 real 64 MB children, peaks about 80 MB recorded, p90 80.2 SUFFICIENT, read by cap through
    max();
  - RSS-LOCAL-ADAPTER, RSS-ABSENT, RSS-MIGRATION;
  - RESOURCE-INSUFFICIENT, RESOURCE-ONLY-TIGHTENS;
  - SAFETY-CPU-CAP, SAFETY-RAM-FLOOR, RESOURCE-OFF-SWITCH;
  - REPORT-RESOURCE, HELDOUT-REPORT;
  - drill MUT-LOOSEN, which goes red: per_job_mb drops to 500 under the mutant.

## Verification (fresh runs)

| Suite | Result |
|---|---|
| `python tools/test_durable_job_priors.py` | 35/35; MUT-SHUFFLE, MUT-PROMOTION and MUT-LOOSEN all red under their mutants |
| dj / adapt / int / route / contract / remote / hook_boundary | 23 / 30 / 24 / 42 / 14 / 29 / 7, all exit 0 |
| `python modules/liveness/reachability.py` | exit 0 |
| acceptance one-liner on 07-heldout.json | `HELDOUT BETTER OK` |

Scope: `git diff --name-only cc98d9e5c..HEAD` lists only the plan's frontmatter files. No settings.json was edited
in this phase; the only files touched are the ones listed. No network call was made: the build reads local
transcripts, and the tests use temp stores and local children.

## Deviations
- **PeakRss is a daemon thread,** because neither spawn site has a poll loop (as planned in the D5 notes). The
  timeout and kill path are byte-for-byte unchanged.
- **The resource term is global** (plan-check I5). One heavy class tightens admission for every class, so W7 should
  revisit per-class caps.
- **No docs stubs** were hook-generated for priors.py this time, so there were none to commit.
- **Two harness snags with no code impact:** a PowerShell `Remove-Item Env:` was stopped by the
  destructive-state hook, and a check showed no overrides were set; reading the build JSON failed once on the
  redirect's BOM until it was read with utf-8-sig.

## Self-Check: PASSED
