---
phase: 05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog
plan: 01
subsystem: testing
tags: [gate, backlog-autopilot, hermetic, distillation, tracer]
requires:
  - phase: 04-flywheel-cycle
    provides: tools/test_hfpe_flywheel.py (tripwire HOME, list_files, scan_home)
  - phase: 03-orca-x-reference-slice
    provides: 03-DISPOSITIONS.md rows and verdict carried by name
provides:
  - tools/test_hfpe_distillation.py (V-DIST gate, tracer plus carry-forward legs and seven mutants)
  - saved baselines for plan 05-05
affects: [05-02, 05-03, 05-04, 05-05]
actuals:
  tokens: 4941
  tasks: 3
  commits: 2
plan_head_before: 75ae5af652d284050c76a5a08bbf18a0e80317e3
tech-stack:
  added: []
  patterns: [import the prior gate first for the single tripwire HOME, pure functions driven by planted data, mutant runner requiring FAIL not UNKNOWN]
key-files:
  created: [tools/test_hfpe_distillation.py]
  modified: []
key-decisions:
  - "Effort is M for every epic row (the table has no sizing); impact follows priority P0 Critical, P1 High, P2 Medium (documented in the gate)"
  - "A mutant counts as caught only when the leg returns FAIL; UNKNOWN does not count"
status: complete
completed: 2026-12-05
---

# Phase 5 Plan 01: Distillation gate tracer and baselines Summary

A hermetic V-DIST gate that runs the epic table through the real Backlog Autopilot prioritizer, reads RED on the one thing Phase 5 must still add (a dispositions section), and pins the Phase 3 carry-forwards by name with seven planted corruptions each observed red.

## Commits

The `commits: 2` in the frontmatter is the measured count of code commits before this summary commit (`git rev-list --count` from the phase base).

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 23ffa8988 | test(05-01): add the distillation gate tracer, red until the backlog dispositions exist |
| 2 | 66453cf95 | test(05-01): carry the eleven deferred Phase 3 rows by name in the gate |
| 3 | this commit | docs(05-01): record the distillation tracer and baselines |

## Gate counter lines observed

- Tracer (Task 1): `DIST_PASS=5/6 FAIL=1 UNKNOWN=0`, exit 1. Legs OK: V-DIST-ISOLATION-CONTROL, V-DIST-BACKLOG-PARSE-CONTROL, V-DIST-BACKLOG-PARSE (rows=25, P0=11, P1=9, P2=5), V-DIST-BACKLOG-WHATNOW (nothing done recommends HF-01 with 1 actionable row; with HF-01 done it recommends HF-02, a P0 whose dependencies are all done), V-DIST-HF-DISPOSITIONS-CONTROL. Leg FAIL: V-DIST-HF-DISPOSITIONS ("no dispositions section").
- Expanded (Task 2): `DIST_PASS=16/17 FAIL=1 UNKNOWN=0`, exit 1. The only FAIL is still V-DIST-HF-DISPOSITIONS.

The dispositions leg is red by design: the epic file has no `## 6. Dispositions` section yet. Plan 05-03 writes it and turns the leg green; nothing in this plan may hide or skip it.

## Carried by name (D-03)

Deferred eleven, compared to the Phase 3 table (Planned DEFER, with the Phase 3 reason): OX-HF-05, OX-HF-06, OX-HF-07, OX-HF-11, OX-HF-12, OX-HF-13, OX-HF-14, OX-HF-15, OX-HF-16, OX-HF-17, OX-HF-18.

Stay UNKNOWN: OX-HF-04 and OX-HF-08 (reason NEEDS_REAL_DEVICE). Verdict stays NO_PRODUCER. OX-HF-10 stays PARTIAL with its residual record (real effect receipt PARTIAL, PRODUCER_STATE NO_LIVE_PRODUCER) read from the Phase 3 verification text.

Mutants, each observed `RED observed` against the named leg with verdict FAIL: DF1 (one deferred name dropped), DF2 (an extra row flipped to DEFER), DF3 (a deferred row flipped to IMPLEMENT), UK1 (OX-HF-04 to PARTIAL), UK2 (OX-HF-08 to IMPLEMENT), UK3 (verdict to a pass-like value), UK4 (OX-HF-10 to IMPLEMENT). UK4 is one more than the plan asked for. The unmodified-copy control keeps both legs OK. The UNKNOWN branch is shown reachable (residual record removed, verification text absent, no rows parsed: all three return UNKNOWN), so the gate can exit 2.

## Baselines saved before the first file change (D-08)

Each gate ran under a fresh temporary HOME and USERPROFILE; the tree stayed clean after all six. For the last two gates the Orca X worktree and base variables were set (base 60dfe963bca94e1219fdbe27133147837c2c0928).

| Gate | Exit | Final counter line |
|------|------|--------------------|
| tools/test_ceps_full_cycle.py | 1 | `CYCLE_PASS=false  failed: V-FULL-7, V-FULL-8` (pytest package absent, pre-existing) |
| tools/test_ceps_closed_loop.py | 0 | `CEPS_PASS=10/10  threshold=>=7/10` |
| tools/test_human_first_value.py | 1 | `HF_PASS=70/71  threshold=71/71` (liveness leg, pre-existing) |
| tools/test_tower_hf_candidate.py | 0 | `TCAND_PASS=61/61` |
| tools/test_orcax_reference_slice.py | 0 | `OXRS_PASS=17/17 FAIL=0 UNKNOWN=0` |
| tools/test_hfpe_flywheel.py | 0 | `FLY_PASS=37/37 FAIL=0 UNKNOWN=0` |

Liveness scan (modules/liveness/reachability.py): exit 1 (pre-existing), `modules: 550  |  REACHABLE: 328  |  ORPHAN: 222  |  UNKNOWN: 0  |  gate offenders: 68`.

Saved values (files under the baseline directory of the job scratch area):

- Phase base commit: 75ae5af652d284050c76a5a08bbf18a0e80317e3 (the diff fence of plan 05-05 starts here).
PHASE5_BASE 75ae5af652d284050c76a5a08bbf18a0e80317e3

(The line above is read by the diff fence of the gate; it was added by plan 05-05 because plan 05-01 recorded the same sha only in prose.)

- vault/ceps/events.jsonl lines: 80.
- vault/knowledge_base/ukdl-universal.md: 988221 bytes, sha256 d0e604e08c617afde264d9caf3786b9c24e127c53801824e6d59ea49c12bab56.
- vault/backlog/2026-12-04_human-first-product-experience.md: 20952 bytes, sha256 d01599e8763e2cda45829ba82de5aaa8c10debb22d26feaa4efbeebcc50f4f2d (identical to the planning-head values in the plan).
- Tree status at the base: clean.

## Deviations from Plan

1. **[Rule 3 - blocking, minor] status-before.txt holds a one-line note, not raw porcelain output.** The tree was clean, so the raw output is an empty file, and the plan's own verify requires every baseline file to be non-empty. The file records the sentence "git status --porcelain at phase-5 base: empty (clean tree)".
2. **[Rule 1 - plan marker absent] OX-HF-10 residual marker.** The plan names the strings NEEDS_LIVE_PRODUCER or "real leg" next to OX-HF-10 in the Phase 3 verification text. Neither appears there. The recorded residual is the truth-5 row (bound to a real effect receipt, PARTIAL, PRODUCER_STATE=NO_LIVE_PRODUCER). The gate accepts either the plan's markers or that row, and answers UNKNOWN when none is present (proven reachable). No carried row was converted to a pass.
3. The mutant runner counts a mutant as caught only on FAIL (the plan said non-OK); stricter, so an UNKNOWN cannot masquerade as a caught corruption.

No fix attempts were needed beyond two small corrections of the gate's own date helper while writing Task 1.

## Known Stubs

None.

## Threat Flags

None. The gate has no network access and reads only committed files.

## Self-Check: PASSED

- tools/test_hfpe_distillation.py exists; commits 23ffa8988 and 66453cf95 exist on the branch with the planned subjects.
- Baseline files exist and are non-empty: phase5-base.txt, events-lines.txt, ukdl-before.txt, epic-before.txt, liveness-before.txt, status-before.txt.
- No file outside the gate and this summary changed; STATE.md and ROADMAP.md untouched.
