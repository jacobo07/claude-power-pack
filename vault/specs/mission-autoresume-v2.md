---
spec: mission-autoresume-v2
tier: T2
status: LIVE on GEX44 2026-12-10 (Owner "y"); laptop PP port tracked separately
covers: [mission-autoresume, amr-unit-lease, stall-hold-recovery, new-milestone-decision, autoresume-pass-perf]
origin: Owner 2026-12-10 "haz que el autopilot o el guardian o algo hagan globalmente que esto no vuelva a pasar nunca"
gate: python tools/test_mission_autoresume.py + tools/test_mission_autoresolve.py (V-AUTORES2-*)
---

# Mission auto-resume v2: no more laptop renewals for mechanical stops

## Problem (measured, HAPE lineage on GEX44, 2026-12-08..10)

Three stops in 48 h. Each needed a laptop session to renew the mission by hand; none was an Owner decision.

| # | Stop | Lost | Root cause (read in code) |
|---|------|------|---|
| 1 | `cost breaker: N processed since the work tree last changed` -> `recovery_boundary EXECUTOR_STALL` (m-d74bd48ece70) | 13 h (00:17 -> 13:25Z) + 2 more | Work happened outside the worktree (9.8 GB model download). The hold is not a HALT, so `mission_autoresume` (HALTED only) never looks at it. |
| 2 | Owner decision opens a NEW milestone on a roadmap GSD reads ALL_COMPLETE (m-e0252ef74c0f) | 1 epoch + manual ROADMAP surgery | The unit selector took `root/phase-01` (stale verification) and the decision "crossed the closed-twice boundary once" into Phase 1; the worker re-proved it and quit; then NO_PHASES. |
| 3 | `relay re-admission DEFER: the unit lease cannot fund another epoch` -> HALTED (m-e0252ef74c0f, 14:12Z) | ~1 h | (a) the unit-advance transition (`recovery_unit_leased`, gsd_mission.py ~4761) writes an AMR lease into `token_estimate` but does not set `token_estimate_src="amr"` (the `recovery_leased` path at ~4672 does), so R1 of mission-autoresolve (admit against authority) is skipped. (b) `mission_autoresume._last_halt` reads only `mission_halted` events; this halt is `unit_lease_exhausted`, so auto-resume never saw it. |

## Requirements

- **R1** Unit advance marks its estimate machine-set: `token_estimate_src="amr"` on `recovery_unit_leased`, like `recovery_leased`.
- **R2** Auto-resume reads every terminal halt event (`mission_halted`, `unit_lease_exhausted`) and resumes a
  `unit_lease_exhausted` halt when lineage authority minus spend minus closeout reserve covers one lease.
- **R3** Auto-resume also covers a RUNNING mission parked on `recovery_owner_boundary` for EXECUTOR_STALL / EXECUTOR_OVERRUN,
  worker dead, >= 5 min, when the bound worktree has a commit newer than the hold's previous auto-renewal (real progress).
  One renewal per hold; the successor gets a fresh stall budget. A second stall with no new commit = parked for the Owner
  and notified (the loop is bounded by one stall budget).
- **R4** A pending Owner decision on a roadmap GSD reads ALL_COMPLETE compiles a `milestone-open` unit: the packet tells the
  worker to open the milestone the decision names (`/gsd-new-milestone`, old phases archived in `<details>`, STATE
  `milestone:` set). It never leases a closed phase (no re-verification of shipped phases).
- **R5** Ceiling: at most 3 auto-renewals per lineage per 24 h; the 4th stop is parked and notified.

## Invariants (never)

- Never raises token authority, wall-clock ceiling, or any money cap (hfx, el, Apify). Renewal carries the Owner's receipts unchanged.
- Never releases a hold whose reason starts with `owner:` or an Owner-class stop (credential, publish, push, deploy, live write).
- Every renewal or refusal is ledgered (`autoresume_renewed|refused`) and notified with the reason.
- Kill switch `CPP_MISSION_AUTORESUME=off` (existing) covers R2-R5; `CPP_AUTORESUME_HOLDS=off` disables R3 alone.

## Acceptance

- Replay fixtures built from the three real ledgers above: before = stuck, after = renewed once, bounded.
- Mutants: R1 without the src flag -> DEFER halt reappears; R3 without the new-commit check -> renews a no-progress stall
  (must fail); R5 removed -> 4th renewal happens (must fail); an `owner:` hold -> must stay parked.
- Existing suites green: test_mission_autoresume, test_mission_autoresolve, test_gsd_mission*.
- Live: GEX44 sweep runs it; laptop PP port tracked as its own item (same as mission-autoresolve).

## Found while deploying (R6, perf)

`autoresume_pass` called `ledger_events(mid)` (a full parse of the 69 MB ledger, 1.2 s) for each of 711 HALTED records:
~14 min per pass. The sweep's mission stage has a 600 s limit, so from 2026-12-06 it was killed on almost every pass
(202 `SWEEP_STAGE_TIMEOUT stage=mission`, 50-59/day since 12-08) and auto-resume, which runs at the END of the stage,
mostly never ran. R6: one ledger read per pass (`events_index`). Dry run on the real state: 2.27 s, 0 renewals.
First live pass (15:43Z) completed the mission stage in ~4 min.

## Evidence

- tools/test_mission_autoresume_v2.py: 14/14; mutants M1-M9 each caught by its gate.
- Unchanged suites: test_mission_autoresume 18/18, test_mission_autoresolve 11/11, envelope 67/67, lineage 21/21,
  goal_control 27/27, close 17/17. owner_hold 47/49, mission_gate 27/62, mission_recovery 70/72 fail identically
  without the patch (sandbox layout), so they are not caused by it.