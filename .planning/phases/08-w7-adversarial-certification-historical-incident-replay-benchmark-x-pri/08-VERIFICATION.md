---
phase: 08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri
verified: 2026-12-11T17:45:00Z
status: passed
score: 29/29 must-haves verified
covered_files:
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-01-PLAN.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-01-SUMMARY.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-02-PLAN.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-02-SUMMARY.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-03-PLAN.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-03-SUMMARY.md
  - .planning/phases/08-w7-adversarial-certification-historical-incident-replay-benchmark-x-pri/08-CONTEXT.md
  - modules/durable_job/adapters/messages_async.py
  - modules/durable_job/adapters/remote.py
  - modules/durable_job/admission.py
  - modules/durable_job/procident.py
  - modules/durable_job/store.py
  - tools/durable_job_remote_cert.py
  - tools/test_durable_job_adv.py
  - tools/test_durable_job_remote.py
  - tools/test_durable_job_route.py
  - tools/test_uaef_baseline.py
  - tools/uaef_baseline.py
  - tools/uaef_compare.py
  - tools/uaef_replay.py
  - tools/uaef_router_chooser.py
  - vault/plans/uaef-campaign-20261210.md
  - vault/plans/uaef-launch-findings-20261210.md
  - vault/programs/uaef/baseline-X-prime.json
  - vault/programs/uaef/baseline-X.json
  - vault/programs/uaef/benchmark-X-prime-vs-X.json
  - vault/programs/uaef/benchmark-X-prime-vs-X.md
  - vault/programs/uaef/benchmark-supplementary-first.json
  - vault/programs/uaef/replay-fixtures/liveness.json
  - vault/programs/uaef/replay-report.json
  - vault/programs/uaef/replay-report.md
covered_digest: "v1:sha256:17236f5433f0f967605405b74fe602298d2b54447aeeeb43c309fd00ae391ae1"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 8: W7 Adversarial certification, historical incident replay, benchmark X-prime vs X -- Verification Report

**Phase goal:** W7 as the packet defines it (campaign plan line 125): V-DJ-ADV-* over the locally applicable fault
list; a replay report for armed-never-started, lost children at EXPIRED, wrong-terminal delivery and green-but-dead; a
benchmark report comparing X-prime with X, n >= 3 per workload, must-not-async workloads included.
**Verified:** 2026-12-11, HEAD 5f1b42fa3 (uaef/v1)
**Status:** passed (13 non-blocking warnings, below)
**Re-verification:** No (initial). Verifier: independent read-only gsd-verifier. Truth 27 was UNCERTAIN in the
verifier's report (five suites outside its run list); the parent observed them and closed it (see "Resolution").

## Commands run (verifier, PowerShell, worktree root)

| Command | Result | Exit |
|---|---|---|
| `python tools/test_durable_job_adv.py` | 43/43 V-DJ-ADV, all PASS | 0 |
| `python tools/test_durable_job.py` | 23 passed, 0 failed | 0 |
| `python tools/test_durable_job_int.py` | 24 passed, 0 failed | 0 |
| `python tools/test_durable_job_route.py` | 44/44 V-DJ-ROUTE | 0 |
| `python tools/test_durable_job_remote.py` | 33/33 V-DJ-REMOTE (INPUT-VALIDATION 23 refused) | 0 |
| `python tools/test_uaef_baseline.py` | 31 passed, 0 failed | 0 |
| `python modules/liveness/reachability.py` | 571 modules, 412 reachable, 0 unknown, 0 gate offenders | 0 |
| `python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X-prime.json` | 13 PASS, instrument_sha_matches_current=True | 0 |
| `python tools/uaef_baseline.py --check vault/programs/uaef/baseline-X.json` | 13 PASS, instrument_sha_matches_current=True | 0 |
| `Get-FileHash tools/uaef_baseline.py` | cc32d2eb...0249, equal to instrument.sha256 in X (:128) and X-prime (:125) | - |
| `git log -- tools/uaef_baseline.py` | last change 40af1544f (X's git_head): untouched in phase 8 | - |
| `git cat-file -t` / `merge-base --is-ancestor` / `branch -a --contains` on 014283a9e, a68836237, 7d1603178 | each a commit; not an ancestor of HEAD; only on feature/knowledge-acquisition | - |
| same on 20ff285e4 | commit, ancestor of HEAD, on uaef/v1 | - |
| `git diff --name-only 4bf432824..HEAD` filtered for envelope, mission_remedies, watchdog, gsd_milestone_scaffold, gsd_mission | no match: launch-finding code not re-fixed on uaef/v1 | - |
| live store stat (never opened) | durable_jobs.sqlite3 487424 bytes, no -wal | - |

### Resolution of truth 27 (parent, epoch 17)

| Command | Result | Exit | HEAD |
|---|---|---|---|
| `python tools/test_durable_job_adapt.py` | 30/30 V-DJ-ADAPT | 0 | 1687639cf |
| `python tools/test_durable_job_contract.py` | 14/14 V-DJ-CONTRACT | 0 | 1687639cf |
| `python tools/test_durable_job_priors.py` | 35/35 V-DJ-PRIOR | 0 | 1687639cf |
| `python tools/test_hook_boundary.py` | HOOK_PASS=7/7 | 0 | 1687639cf |
| `python tools/test_gsd_epoch.py` | EPOCH_PASS=111/111 | 0 | 5f1b42fa3 |

`git diff --stat 1687639cf HEAD -- modules tools hooks` is empty (5f1b42fa3 changed only VERIFICATION reports), so the
1687639cf runs speak for HEAD.

## Observable truths

| # | Truth | Status | Evidence |
|---|---|---|---|
| R1 | Packet W7 acceptance holds, evidence committed | VERIFIED | ADV 43/43 observed; replay-report.json/.md (20cc4c9a9); benchmark-X-prime-vs-X.json/.md + baseline-X-prime.json (7c6e12066), n=5 per workload, short_sync chosen sync and CORRECT. One must-not-async workload under the D3 exception (W2). |
| R2 | Launch findings replayed FIXED_ELSEWHERE, not re-fixed on uaef/v1; wall-below-fresh-floor guard exists | VERIFIED | replay-report.json:87-133 `on_branch: false`; verifier's git checks agree; no envelope/mission_remedies/watchdog file in the phase diff; guard uaef_replay.py:88-107. |
| 1 | 08-01 fault 1: real job.py worker tree killed whole, lease recovered, reclaimed at fence 2, stale write refused in- and cross-process | VERIFIED | test_durable_job_adv.py:193-259 |
| 2 | 08-01 fault 2: seven stale-fence verbs refused; effectful lapse OUTCOME_UNKNOWN; cross-process write refused | VERIFIED | adv:356-393; store.py:735-738 |
| 3 | 08-01 fault 3: idempotent enqueue in-process, sequential CLI and 4 concurrent; no rerun after terminal; new input_version invalidates | VERIFIED | adv:416-473; store.py:378-380 |
| 4 | 08-01 drills KILL-TREE, RECLAIM, FENCE, DEDUPE red under mutant | VERIFIED | adv:286, 303, 393, 473; procident.py:24,162,168-177; store.py:36-37,717,735 |
| 5 | ADV suite prints N/N, exits nonzero on failure, temp stores only, LIVE-STORE stat-only | VERIFIED | adv:28-34, 45-57, 95-107, 1783 |
| 6 | D0 05-W3 global deferral event on first deferred job, with drill | VERIFIED | admission.py:26,152-157; test_durable_job_route.py:538,870 |
| 7 | D0 06-W3 per-job cert-link attribution, with drill | VERIFIED | durable_job_remote_cert.py:64,264-296; test_durable_job_remote.py:842,920 |
| 8 | D0 06-W4 alnum-led segments, `\Z` anchors, with drill | VERIFIED | remote.py:48,91-96,114-121; remote test 907-913,921 |
| 9 | D0 06-W2 `_HARD_TIMEOUT=False` mutant no longer uses subprocess.run; POSIX-SIM non-vacuous | VERIFIED | remote.py:60-72; remote test 883-904 (Windows simulation, W8) |
| 10 | 08-02 faults 4-13 two-pole gates and 16 drills | VERIFIED | adv:539-1399 |
| 11 | Fault 4 forged identity never alive; kill_tree refuses; no HOLD | VERIFIED | adv:521-572; procident.py:25,65; drill spot-checked |
| 12 | Fault 5 effectful-unsafe timeout OUTCOME_UNKNOWN, never re-queued; pure FAILED, may retry | VERIFIED | adv:615-644; store.py:38-39,210,832 |
| 13 | Fault 7 torn body CORRUPT, never current/unconsumed; verify_result flags mismatch | VERIFIED | store.py:285-299,305-355,357-368,866; adv:741-826 |
| 14 | Fault 10 W4 semantics (cycle refused, only CANCELLED cascades, closure invalidated) | VERIFIED | adv:1070-1133; store.py:44,475 |
| 15 | Fault 13 async loop: repeat = one job, wait answers at once, end-early stops in code, BLOCKED computed | VERIFIED | adv:1374-1399; messages_async.py:38-39,222,301 |
| 16 | D2 replay report written only by uaef_replay.py, 8 computed verdicts, FIXED_ELSEWHERE after read-only git check | VERIFIED | uaef_replay.py:170-178,291-303,394+; counts 2/2/3/1 |
| 17 | D2 wall guard refuses below ceil(floor x 1.5), fails closed, drill, envelope untouched | VERIFIED | uaef_replay.py:72,88-107; adv:1538-1552 |
| 18 | D2 liveness detector separates host-says-working from tool-call-since-launch; drill; sweep untouched | VERIFIED | uaef_replay.py:74,110-136; liveness.json; adv:1564-1586 |
| 19 | V-DJ-ADV-REPLAY-REPORT re-derives the report, refuses scrub violations | VERIFIED | adv:1481 |
| 20 | D3 instrument unchanged; sha matches in X and X-prime | VERIFIED | hash + git log above |
| 21 | D3 one record run, never re-run | VERIFIED | baseline-X-prime.json label/trials 5/sleep 2.0/git_head 9ad35d43c; single commit 7c6e12066 (W7) |
| 22 | D3 n=5 every workload; `--check` passes; short_sync sync CORRECT | VERIFIED | 13 PASS; baseline-X-prime.json:158,166 |
| 23 | Chooser asks router.decide then modality_for/thresholds_for; never opens a store | VERIFIED | uaef_router_chooser.py:49-70; V-DJ-ADV-CHOOSER, MUT-CHOOSER-OFF red |
| 24 | long_sleep WRONG_SYNC reported, not tuned | VERIFIED | baseline-X-prime.json:199,207; benchmark .md:42 |
| 25 | Comparison carries medians, caller-blocked ms, verdicts, deltas, per-fact flips, supplementary rows, must_not_async.instrument_covers 1 | VERIFIED | benchmark-X-prime-vs-X.md:5-34; uaef_compare.py:267-290 |
| 26 | V-DJ-ADV-BENCH-REPORT re-derives the comparison and catches tampering; 43/43 | VERIFIED | adv:1722 |
| 27 | Full regression green; live store unchanged; no paid call, no push | VERIFIED | verifier observed 7 of 12; parent observed the other 5 (Resolution table) |

**Score:** 29/29.

## Required artifacts

All VERIFIED: tools/test_durable_job_adv.py (43 rows); procident.py (`_KILL_DESCENDANTS`, `_CHECK_CREATE_TIME`);
store.py (10 switches, CORRUPT, verify_result); admission.py (`_NOTE_GLOBAL_DEFERRAL`, `_REFUSE_ON_RAM`);
adapters/remote.py (`\Z` regexes); adapters/messages_async.py (`_HOLD_ONLY_WHEN_RUNNING`, `_CANCEL_ON_STOP`);
durable_job_remote_cert.py (`_ATTRIBUTE_LINK_PER_JOB`); uaef_replay.py; uaef_router_chooser.py; uaef_compare.py; the
committed vault/programs/uaef evidence files, each re-derived by a gate.

## Key links

| From | To | Status |
|---|---|---|
| ADV fault 1 | job.py run/recover + procident.kill_tree | WIRED (adv:199-229) |
| store attempt verbs | StaleFence | WIRED (store.py:735-738) |
| cert.certify | per-job f1/f2 | WIRED (cert:264-290) |
| uaef_replay lost-children | gsd_epoch.decide_turn_end + integration.store_verdict | WIRED (uaef_replay.py:226-249) |
| uaef_replay launch rows | git object store (read-only) | WIRED (uaef_replay.py:144-178) |
| store result status | current_result / unconsumed | WIRED (store.py:366,866) |
| uaef_baseline `--chooser` | uaef_router_chooser -> router | WIRED |
| uaef_compare.measure_supplementary | measure_repeat_call + job.py `--db` | WIRED (uaef_compare.py:267-290) |
| benchmark json | W8 uaef_donegate row | DEFERRED to W8 by plan |

## Mutation drill spot-checks (verifier, read and reasoned)

1. V-DJ-ADV-MUT-PID-IDENTITY (adv:526-537,572): with `_CHECK_CREATE_TIME=False`, a forged identity kills the real
   sleeper; setup failure raises RuntimeError, so it cannot count as red. Would turn red: yes.
2. V-DJ-ADV-MUT-ACK-CONSUMER (adv:1219-1229,1270): dropping the consumer term lets another consumer's ack clear the
   owning mission's unconsumed list; probe raises AssertionError. Would turn red: yes.

## Warnings (non-blocking, carried to W8)

- W1 Fault 9 does not prove cross-process claim contention: verifier run split claims `[0,0,0,0,0,25]`; V-DJ-ADV-09
  never asserts >= 2 claimers. Defence evidenced in-process + MUT-DOUBLE-CLAIM + store.py:701 single-statement guard.
- W2 One must-not-async workload (short_sync), allowed by D3 to keep the instrument sha fixed; `instrument_covers: 1`.
- W3 The x1.5 wall guard would not have caught 7d1603178 (175k wall over a 90,091 floor; minimum 135,137); guard not
  yet wired into `envelope --autocompact`.
- W4 green-but-dead DETECTED comes from constructed fixtures; detector not wired into the sweep (by D2).
- W5 Fault 7 false-green: a torn delivered-unconsumed result turns HOLD into an unnamed CLEAR.
- W6 Fault 8: a superseded child keeps running; only its write is refused.
- W7 "Run once" is narration plus history; the first supplementary measurement was refused by the scrub before write.
- W8 POSIX-SIM is a Windows simulation; no real POSIX host ran HARD-TIMEOUT.
- W9 probe_kill_tree (adv:270) / probe_reclaim (adv:293) use `assert` for setup; prefer RuntimeError.
- W10 08-03's one-off 41/42 ADV red is unidentified and not reproduced (43/43 here); full-output soak recommended.
- W11 Bookkeeping: drill split is 4 (08-01) + 18 (08-02), not 6 + 16; total right.
- W12 The router PreToolUse hook writes advice rows to the live store between runs; a concurrent session can honestly
  turn LIVE-STORE red.
- W13 F1-F3 flips come from W1's in-place fixes, not modules/durable_job; CHILD_WAIT unflipped by construction; median
  deltas are host noise; no speed improvement claimed.

## Gaps

None.

---
_Verified: 2026-12-11. Verifier: Claude (gsd-verifier), read-only; truth 27 closed by the parent (epoch 17)._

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
