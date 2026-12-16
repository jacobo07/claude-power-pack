---
phase: 07-w6-compounding-execution-intelligence-priors-feeding-the-rou
verified: 2026-12-11T14:50:25Z
status: passed
score: 33/33 must-haves verified
covered_files:
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-01-PLAN.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-01-SUMMARY.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-02-PLAN.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-02-SUMMARY.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-03-PLAN.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-03-SUMMARY.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-CONTEXT.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-PLAN-CHECK.md
  - .planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-heldout.json
  - modules/durable_job/adapters/local.py
  - modules/durable_job/admission.py
  - modules/durable_job/priors.py
  - modules/durable_job/procident.py
  - modules/durable_job/router.py
  - modules/durable_job/store.py
  - tools/job.py
  - tools/test_durable_job_priors.py
  - tools/test_durable_job_remote.py
  - tools/test_durable_job_route.py
  - tools/transcript_events.py
  - vault/config/durable-job-router.json
covered_digest: "v1:sha256:115115f6a8dc73e706a9cd6fc6fa1e60e637499026af0e61c6d86f59ccae2cdf"
behavior_unverified: 0
overrides_applied: 0
deferred:
  - truth: "07-heldout.json feeds the W8 tools/uaef_donegate.py W6 row (PASS when the report exists and is honest)"
    addressed_in: "W8 (final campaign phase)"
    evidence: "Campaign plan W8 row: 'python tools/uaef_donegate.py exit 0'. tools/uaef_donegate.py does not exist yet. 07-03-PLAN lists it only as a key_link target."
---

# Phase 7: W6 Compounding execution intelligence (priors feeding the router): Verification Report

**Phase goal (campaign plan W6 row, 07-CONTEXT):** turn per-job telemetry into duration and resource priors that feed
`modules/durable_job/router.py`, with provenance and rollback. A learned prior never overrides authority or safety.
Done-gate: a prior predicts a held-out set better than the static default, or the result is reported as not better.
A fabricated or leaked evaluation fails the gate.

**Verified:** 2026-12-11T14:50:25Z against HEAD 3c43efbaf, by an independent read-only gsd-verifier subagent. Worker
epoch 16 saved this report and recomputed `covered_digest` with GSD's `computeCoveredDigest`. The working tree was
clean for every covered file.
**Status:** passed. This is the first verification of the phase.

## Observable truths

The must-haves come from the campaign W6 row, 07-CONTEXT D0 to D6, and the `must_haves.truths` in the 07-01, 07-02 and
07-03 frontmatter. No SUMMARY claim was used as evidence.

| # | Truth | Status | Evidence |
|---|---|---|---|
| R1 | Priors feed the router with provenance and rollback, and never override authority or safety | VERIFIED | router.py:215-259 `expected_duration`: the prior is read only after the measured branch and only through `store.active_prior(..., verdicts=("BETTER",))`. router.py:275-284: `off` and `durable-required` return before `expected_duration` runs. router.py:269: thresholds come from the config before any prior is read. Gates SAFETY-OFF, SAFETY-DURABLE-REQUIRED and SAFETY-THRESHOLDS pass. |
| R2 | The held-out result is BETTER or reported as not better, with no fabrication and no leakage | VERIFIED | 07-heldout.json re-derived by hand from its own rows (section below). V-DJ-PRIOR-HELDOUT-REPORT passes; V-DJ-PRIOR-MUT-SHUFFLE goes red under its mutant. |
| 1 | D0: class patterns anchored at a segment head; `echo npm audit`, `grep pytest x` and `git commit -m "fix build"` are unknown in Python and in JS | VERIFIED | router.py:62 `SEGMENT_HEAD`, lines 74-84 prefix every class with it; durable-job-router.json lines 12-27 carry the same prefix. V-DJ-ROUTE-ANCHOR: 6 negatives unknown, 12 positives kept. |
| 2 | D0: true positives keep their class (separators, env prefix, `&`-call, quoted python, argv list) | VERIFIED | V-DJ-ROUTE-ANCHOR. router.py:180-181 classifies an argv list via `list2cmdline`. |
| 3 | REGEX-PARITY carries the D0 negatives; CONFIG-SYNC fails when code DEFAULTS and the config differ | VERIFIED | V-DJ-ROUTE-REGEX-PARITY: 4 patterns x 34 commands agree between Python and JS; the 6 D0 negatives match nothing. V-DJ-ROUTE-CONFIG-SYNC passes. |
| 4 | The hook starts no Python for `echo npm audit`; `cd x && pytest` still gets advice | VERIFIED | V-DJ-ROUTE-HOOK-NO-MATCH-NO-SPAWN. |
| 5 | Inline `job.py run --worker remote:x` exits 2, the job stays QUEUED with 0 attempts, an honest worker is not refused | VERIFIED | job.py:172-180. V-DJ-REMOTE-NO-LOCAL-SLOT, in-process and through a subprocess. |
| 6 | MUT-INLINE-REMOTE-WORKER turns that gate red | VERIFIED | Under the mutant: "rc 0, not 2". |
| 7 | `admit` and `cmd_run` share `admission.is_remote_worker` | VERIFIED | admission.py:31-34; called at admission.py:129 and job.py:172. |
| 8 | D1: Bash and PowerShell calls mined from transcripts; background, auto-backgrounded, interrupted or rejected, unpaired and negative-duration calls excluded and counted | VERIFIED | priors.py:98-138; transcript_events.py adds `background`, `interrupted`, `backgrounded` (0d4324cbe). V-DJ-PRIOR-EXCLUSIONS: 26 calls plus 1 Read give 20 samples with exclusions counted. |
| 9 | D1: store attempts contribute (lease_expired excluded and counted); `unknown` never gets a prior | VERIFIED | priors.py:141-166, router.py:220-222. STORE-SOURCE and UNKNOWN-NEVER (a forged BETTER unknown prior is never read). |
| 10 | D1 privacy: only class, sha256 of the redacted command, value, timestamp, source kind and basename are stored; a planted token appears nowhere | VERIFIED | priors.py:133-136 hashes the already-redacted `tu["command"]` (`redact(...,300)`); source id is `fp.name`. NO-COMMAND-TEXT checks 5 tables, the show/eval JSON and the report. |
| 11 | D2: four tables; triggers refuse UPDATE and DELETE; a partial unique index allows one active version; every build writes a new active version | VERIFIED | store.py:137-178 (triggers, `prior_one_active`, `prior_version_frozen` leaving only `active` writable), store.py:509-528. IMMUTABLE (10 statements refused) and ONE-ACTIVE (IntegrityError). |
| 12 | D2: provenance carries `source_kinds`, `source_count`, `sources_sha256`, estimator and the held-out result | VERIFIED | priors.py:250-254, 261-266. PROVENANCE. |
| 13 | D2: `priors build|show|eval|rollback`; rollback in one transaction to the previously active version; with no earlier version, exit 2 naming the off switch | VERIFIED | job.py:238-262; store.py:561-580. ROLLBACK (v1->v2->rollback->v1 with identical route; v3->rollback->v1 without reviving rejected v2) and ROLLBACK-REFUSED. |
| 14 | D2: `CPP_DURABLE_JOB_PRIORS=off` ignores every prior; `CPP_DURABLE_JOB=off` still returns `off` | VERIFIED | router.py:206-208, 245-246; admission.py:50-52. OFF-SWITCH, subprocess and in-process. |
| 15 | D3: precedence measured (n>=3) > BETTER prior > static, with exact source strings | VERIFIED | router.py:241-259. PRECEDENCE: 2 measured + prior gives `prior v1 n=14`; 3 measured gives `measured n=3`; no store gives `static`. |
| 16 | D3: a NOT_BETTER or INSUFFICIENT prior is stored but ignored; a prior changes only `expected_s` | VERIFIED | store.py:530-538 filters on verdict; router.py:286-287 is the only prior write. NOT-BETTER-IGNORED, INSUFFICIENT, SAFETY-*. |
| 17 | D4: temporal 70/30 split, ties to train, every test timestamp later than every train timestamp | VERIFIED | priors.py:170-181. NO-LEAKAGE, including a 3-way boundary tie. |
| 18 | D4: train median vs static `default_s`; log1p MAE plus modality agreement; BETTER needs both; fewer than 5 test samples is INSUFFICIENT | VERIFIED | priors.py:188-218; agreement uses the routing functions `router.modality_for` and `thresholds_for` (router.py:185-198). |
| 19 | D4: `eval` recomputes and reports `reproduced`; `--report` writes only when the scrub is empty | VERIFIED | priors.py:307-321, 400-408. EVAL-REPRODUCES and REPORT-SCRUB (a dirty report exits 2 and writes nothing). |
| 20 | D6: MUT-SHUFFLE and MUT-PROMOTION turn their gates red | VERIFIED | test_durable_job_priors.py:864-879. Observed "_TEMPORAL_SPLIT=False -> red: train/test leakage" and "_REQUIRE_PROMOTED=False -> red". |
| 21 | D6: `durable_job/priors` reachable; reachability exits 0 | VERIFIED | `python modules/liveness/reachability.py` exit 0, 0 gate offenders. V-DJ-PRIOR-REACH (via tools/job.py). |
| 22 | D5: both local spawn sites sample peak RSS and record it before the terminal verb | VERIFIED | job.py:195-210; adapters/local.py `_land`; procident.py `PeakRss`. RESOURCE-TRACER (64 MB children measured at about 80 MB) and RSS-LOCAL-ADAPTER. |
| 23 | D5: absent is never 0 (psutil missing, failed read, 0/NaN/bool give NULL; JSON prints null) | VERIFIED | store.py:677-685; `PeakRss.stop` returns None. RSS-ABSENT. |
| 24 | D5: existing stores gain `peak_rss_mb` idempotently, old rows NULL | VERIFIED | store.py:214-216. RSS-MIGRATION. |
| 25 | D5: resource prior = nearest-rank p90 over >= 5 samples, else INSUFFICIENT with NULL; empty store INSUFFICIENT for every class | VERIFIED | priors.py:257-281. RESOURCE-INSUFFICIENT. Every resource row in 07-heldout.json: n=0, p90_mb null, INSUFFICIENT. |
| 26 | D5 monotone-safe: per_job_mb = max(configured, learned) | VERIFIED | admission.py:72-78. RESOURCE-ONLY-TIGHTENS: learned 500 vs configured 1500 keeps 1500. |
| 27 | Pins: CPU term, RAM floor and `CPP_RESOURCE_ADMISSION=off` unchanged by a prior; PRIORS=off ignores the resource prior | VERIFIED | admission.py:84-104. SAFETY-CPU-CAP, SAFETY-RAM-FLOOR, RESOURCE-OFF-SWITCH. |
| 28 | MUT-LOOSEN turns ONLY-TIGHTENS red | VERIFIED | Observed "_ONLY_TIGHTEN=False -> red: a learned 500 MB lowered per_job_mb to 500.0". |
| 29 | 07-heldout.json from the real build: per-class n, both metrics, verdict, reproduced true, no command text or home paths | VERIFIED | Checked by hand. Independent corroboration: the live PreToolUse hook printed "class test-suite, expected 31.605 s (prior v1 n=493)", matching the report's test-suite row. |
| 30 | HELDOUT-REPORT re-derives every verdict and the overall line, failing on inconsistency, ordering breach or scrub violation | VERIFIED | test_durable_job_priors.py:830-860. Gate passes. |
| 31 | Regression: dj, adapt, int, route, contract, remote and hook_boundary suites green | VERIFIED | Gate table below. |

**Score:** 33/33 verified, 0 behaviour-unverified.

## Held-out report re-derivation (by hand)

| Class | n_train / n_test | MAE prior < static | agree prior >= static | train end < test start | Derived | Reported |
|---|---|---|---|---|---|---|
| audit | 18/8 | 0.633 < 1.967 | 1.0 >= 0.0 | 1796945774 < 1796980887 | BETTER | BETTER |
| build | 161/69 | 1.008 < 1.811 | 0.4638 = 0.4638 | 1795560164 < 1795562941 | BETTER | BETTER |
| install | 57/25 | 1.087 < 1.514 | 0.52 = 0.52 | 1796032669 < 1796032705 | BETTER | BETTER |
| test-suite | 493/212 | 0.828 < 1.619 | 0.4245 = 0.4245 | 1796046481 < 1796046641 | BETTER | BETTER |

Samples sum to 1043, equal to `samples_by_source_kind.transcript` (store contributed 0). `overall` BETTER and
`better_classes` lists all 4. With background_s=30, only audit changes modality (static 60 s BACKGROUND, prior 11.6 s
SYNC); the other three tie on modality agreement.

## Gate run table (run by the verifier, foreground, worktree root)

| Gate | Result | Exit |
|---|---|---|
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR (MUT-SHUFFLE, MUT-PROMOTION, MUT-LOOSEN red under their mutants) | 0 |
| `python tools/test_durable_job_route.py` | 42/42 V-DJ-ROUTE, run twice | 0 |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT | 0 |
| `python tools/test_durable_job_remote.py` | 29/29 V-DJ-REMOTE, run twice | 0 |
| `python tools/test_durable_job.py` | 23 passed, 0 failed | 0 |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed | 0 |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT | 0 |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 | 0 |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders | 0 |

Live-store isolation: the priors suite sets `CPP_DURABLE_JOB_DB` to a mkdtemp path and every CLI call passes `--db`.
`~/.claude/state/durable_jobs.sqlite3` was not opened.

## Key links

| From | To | Status |
|---|---|---|
| router.expected_duration | store.active_prior (BETTER while _REQUIRE_PROMOTED) | WIRED (router.py:249) |
| priors.py | transcript_events select_files / events_from_file | WIRED |
| priors.evaluate_class | router.modality_for / thresholds_for | WIRED |
| tools/job.py | priors module | WIRED |
| job.py cmd_run / LocalAdapter | store.record_peak_rss | WIRED |
| admission.cap | store.active_resource_prior via max() | WIRED |
| config patterns | hooks/durable_job_route_advisory.js | WIRED (REGEX-PARITY, HOOK-REGISTERED-REAL) |
| 07-heldout.json | W8 tools/uaef_donegate.py | DEFERRED to W8 (file not yet built) |

The verifier's marker scan found no deferred-work markers and no stub returns in modules/durable_job/** or the changed tools.

## Warnings (non-blocking)

- **W1: suites need a resolvable home directory.** Under an MSYS `timeout` wrapper, `Path.home()` raised and the
  suites went red (priors crashed at import via transcript_events.py:41 `DEFAULT_PROJ_BASE = Path.home()...`). Without
  the wrapper all are green. The W8 done-gate must pass USERPROFILE/HOME through. The failure is loud, not silent.
- **W2: live rollback has nowhere to go.** The live store holds only v1, so `priors rollback` there exits 2 by design;
  the live escape is `CPP_DURABLE_JOB_PRIORS=off`. Rollback is proven on temp stores.
- **W3: what BETTER buys.** For build, install and test-suite, BETTER is lower log-MAE with modality agreement tied.
  Only audit changes the routed modality (BACKGROUND to SYNC). The test-suite prior (31.6 s) still routes BACKGROUND.
- **W4: `reproduced: true` was not recomputed against the live store** (the verifier was told not to open it). A
  read-only `python tools/job.py priors eval --json` on the live store would close it.
- **I1:** a separator inside quotes still counts as a segment start (`git commit -m "x; make"` reads as build); plan-check
  I2, documented in the config `_doc`.
- **I2:** `cmd_sha256` of short commands (e.g. `npm audit`) is dictionary-recoverable; the plan allows it, no raw text stored.
- **I3:** `build` evaluates every persisted `prior_sample` of a class; `window_days` bounds one build's scan, not the
  evaluated set, so the report's `window_days: 30.0` label reads narrower than it is.

## Gaps

None. The only open item is the W8 done-gate link, deferred because W8 is not built yet.

_Verifier: gsd-verifier subagent, read-only. Saved by worker epoch 16._

## Re-verification addendum (epoch 17, 2026-12-11, after plan 08-01)

Plan 08-01 (commits c968386d9, 04cc62504, 44a83b1c7) changed covered code, which turned this report `stale`:
`modules/durable_job/store.py` (+6), `modules/durable_job/admission.py` (+7), `modules/durable_job/procident.py`,
`modules/durable_job/adapters/remote.py` (alnum-led root segments), `tools/durable_job_remote_cert.py`,
`tools/test_durable_job_remote.py` (+V-DJ-REMOTE-MUT-SEGMENT-HEAD and siblings) and `tools/test_durable_job_route.py`
(+V-DJ-ROUTE global-deferral gates). The changes add a global deferral event, per-job cert-link attribution and a
stricter remote-root grammar; none removes or weakens a gate this phase relies on.

Gates re-run on HEAD 0f0fe7286, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 44/44 V-DJ-ROUTE |
| `python tools/test_durable_job.py` | 23 passed, 0 failed |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |
| `python tools/test_durable_job_remote.py` | 33/33 V-DJ-REMOTE |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 |
| `python tools/test_durable_job_adv.py` | 8/8 V-DJ-ADV |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.

## Re-verification addendum 2 (epoch 17, 2026-12-11, after plans 08-02 and 08-03)

Plans 08-02 (d2fb2bac0..95094fe02) and 08-03 (9ad35d43c..1687639cf) changed covered code again:
`modules/durable_job/store.py` (CORRUPT result status, `verify_result`), `procident.py`, `admission.py`,
`adapters/messages_async.py`, `adapters/remote.py` (validators anchored with `\Z`) and the durable-job suites. These add
refusals and detection; none removes or weakens a gate this phase relies on.

Gates re-run on HEAD 1687639cf, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 44/44 V-DJ-ROUTE |
| `python tools/test_durable_job.py` | 23 passed, 0 failed |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed |
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR |
| `python tools/test_durable_job_remote.py` | 33/33 V-DJ-REMOTE |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 |
| `python tools/test_durable_job_adv.py` | 43/43 V-DJ-ADV |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.

## Re-verification addendum (2026-12-11, HEAD faa68367f)

GSD reported this verification `stale`: covered files changed after the previous re-verification, namely
`modules/durable_job/store.py` (acks `ORDER BY at, rowid` tie-break fix) and ADV hardening in
`tools/test_durable_job_adv.py`. No must-have changed; the fix removes an ordering ambiguity and adds checks.

Gates re-run on HEAD faa68367f, foreground from PowerShell, worktree root, all exit 0:

| Command | Result |
|---|---|
| `python tools/uaef_donegate.py --only dj_core,dj_int,dj_route,dj_adapt,dj_priors,dj_remote,dj_contract,hook_boundary,dj_adv,uaef_baseline,gsd_epoch` | 11/11 PASS (dj_core 23/23, dj_int 24/24, dj_route 44/44, dj_adapt 30/30, dj_priors 35/35, dj_remote 33/33, dj_contract 14/14, dj_adv 45/45, hook_boundary 7/7, uaef_baseline 31/31, gsd_epoch 111/111) |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 gate offenders |

Verdict unchanged: **passed**. `covered_digest` recomputed over the same `covered_files` with GSD's own
`computeCoveredDigest`.
