---
spec: ascension-autopilot-envelope-autonomy
status: IMPLEMENTED
tier: T3 (the autopilot raises a lane's Owner envelope on its own; budget authority changes hands)
covers: [ascension-autopilot, envelope_admits, extend_envelope, reconcile_stranded, ff_worktree, branch park]
owner_decision: "Owner 2026-11-27 pane 1dd4b8cf: 'unpark everything and raise the autonomy so that this never happens again'"
---
# Ascension: lanes stop parking on their envelope and on their own bring-home

## Problem (measured 2026-11-27 ~14:00Z, GEX44)
- KSR (712.5M) and TENNIS (825M) were PARKED at their lane envelopes: 705.5M and 822.4M booked. TENNIS was still
  certifying (S484T: 17 new certificates under tennis-sportspack-handsource-v1). The Owner had raised the envelopes by
  hand with the same step each time (2026-11-20 and 2026-11-26: +112.5M).
- MKWLIB was PARKED `CHECKPOINT_ON_BRANCH` (NOT_ELIGIBLE). `reconcile_stranded` had brought S483L's work home from
  worktree-s480l, but the worktree fast-forward was refused because the worktree held an untracked copy of the packet
  file the merge adds (`vault/autopilot/S483L-PHASES.md`, same bytes). The worker then committed again on the old branch
  (78cac08e), so the checkpoint branch was no fast-forward of the product. Reconcile runs only for a terminal or
  cwd-held mission, so nothing brought the new commit home.

## Rules
1. **Envelope auto-extend.** When `envelope_admits` refuses an arm and the lane's envelope has `"auto_extend": true`,
   the envelope grows by `ENVELOPE_STEP` (112.5M, the Owner's own step). It grows by whole steps, at most
   `ENVELOPE_STEPS_MAX` (2) per arm. The change goes to lanes.json (atomic, and only if the on-disk tokens still equal
   what the tick read; an Owner edit wins) and to a ledger row `envelope_extend` (tokens 0, from/to, steps, booked,
   caps). A digest line `ENVELOPE EXTEND` follows, then the arm continues. TOTAL_CAP, DAY_CAP, the weekly gate,
   GEN_CAP, the research cap and the top-up rules are unchanged and still apply after it.
   - Not opted in, `EXTEND_OFF` in HOME, more steps needed, or a write failure: no extension, and the lane parks as
     before.
2. **Worktree ff after a bring-home.** If git refuses the ff only for untracked files, and every one of them is the
   same git blob as the merge's version, they are moved to `HOME/stranded-bak/<lane>-<ts>/` and the ff is retried once.
   One differing file, or any other refusal, moves nothing.
3. **A branch park brings stranded work home first.** When checkpoint discovery says PARK, `reconcile_stranded` runs
   under its unchanged rules (gen-prefixed commits on another worktree branch, scaffold-only product side, no shared
   path, no dirty overlap). If it merged, the lane gets the held grace and is looked at again on the next tick.
   `skip` moves nothing and the lane parks as before.

4. **A dirty `.planning` at arm time is kept, not refused forever.** Measured 16:26Z: TENNIS S499T was refused twice
   and parked (INSTRUMENT_FAIL) because the S484T worker had written a delivered Owner ruling into
   `.planning/STATE.md` and never committed it. `keep_planning_tail` commits exactly the dirty planning files as they
   are (nothing is discarded), and the arm still returns RETRY, so the next tick arms from a clean tree. A failed
   commit leaves the files as they are (the old behaviour).

## Not changed
Stagnation breaker, judge, certify.decide, policy checks, global caps.

## Acceptance
`test_autopilot.py`: V-AP-EXTEND-{ONE-STEP, NOT-OPTED-IN, ADMITS-NOOP, STEPS-BOUNDED, OWNER-EDIT-WINS, KILL-SWITCH,
WIRED, ABSENT-PARKS-AS-BEFORE}, V-AP-STRANDED-FF-{MOVES-IDENTICAL-UNTRACKED, KEEPS-DIFFERING-UNTRACKED},
V-AP-BRANCH-PARK-{BRINGS-HOME-FIRST, SKIP-STILL-PARKS}; mutants extend_never, extend_ignores_opt_in, extend_unbounded,
extend_no_disk_check, ff_plain, ff_moves_differing killed; whole gate AUTOPILOT_GATE_PASS (round 1: 252/252,
deployed 16:31Z as dafc173b, commit 693f9db95). Round 2: V-AP-DIRTY-PLANNING-{KEPT-IN-A-COMMIT, REAL-GIT}; mutants
planning_tail_dropped, planning_tail_extra_path.

## Rollout
- lanes.json: `auto_extend: true` on all 8 lane envelopes.
- One-off on 2026-11-27 ~15:57Z, before the code: KSR 712.5M -> 825M and TENNIS 825M -> 937.5M by hand; MKWLIB
  reconcile --apply (6aa6f744) plus the worktree ff after moving the identical packet file aside. All three were
  unparked through `autopilot.py answer`.

## Rollback
Touch `EXTEND_OFF` in HOME (instant), or drop `auto_extend` from lanes.json, or restore `autopilot.py` /
`test_autopilot.py` from `*.bak-1dd4-autonomy-*`.
