---
spec: ascension-autopilot-adaptive-envelopes
status: IMPLEMENTED (pending deploy)
tier: T2 (autopilot behaviour change: the size of a generation is no longer only the planner's)
covers: [ascension-autopilot, plan_and_arm, generation caps]
owner_decision: "Owner 2026-11-27 pane 1dd4b8cf: 'Yes, x2' (adaptive generation envelopes)"
---
# Ascension: a capital-starved generation is followed by a bigger one

## Problem
The planner writes each phase's `cap <N>M`; the sum is the generation's authority (<= GEN_CAP 25M, <= 10M in RESEARCH).
A generation that spends its whole authority while it is still producing commits is cut off before its checkpoint, gets
at most 2 x 6M top-ups, and the next plan is free to ask the same size again, so the lane starves the same way.

## Rule (deterministic, no model)
At `plan_and_arm`, after the policy and EVO packet checks pass and before the envelope and budget gates, the previous
generation of the lane is **capital-starved** when all of these hold:
- the lane has a previous mission and a booked `authority` > 0;
- this plan is not a COST BREAKER re-plan (`breaker_replan_for == key`: the breaker fires only on NO proven progress);
- its measured spend (`mission_spend`) is known and >= `STARVED_SHARE` (0.95) of that authority;
- the generation branch has >= 1 commit since the generation's base (`branch_commits(product, base, gen_head(rec))`).

Then `target = min(GROW_FACTOR (2) x previous authority, ceiling)`, where the ceiling is `evolve.RESEARCH_GEN_CAP` in
RESEARCH/REPAIR mode and `GEN_CAP` otherwise. If `target` exceeds this plan's caps, every phase's first `cap <N>M` is
scaled by `target / caps`, rounded DOWN to 0.1M, so the sum never exceeds the target. Never shrinks a plan.

The grown plan is admitted only if it passes, unchanged, the same policy check, the EVO packet check, the lane envelope
and the day/weekly budget. Otherwise the planner's own plan arms, as before, and the reason is logged. A refusal
caused by growth never parks or delays a lane.

Ledger row `envelope_grow` (tokens 0): gen, previous mission, previous authority, spend, commits, from caps, to caps.
Digest line `ENVELOPE GROW`.

## Unchanged
TOTAL_CAP, DAY_CAP, GEN_CAP, RESEARCH_GEN_CAP, lane envelopes, TOPUP and MAX_TOPUPS. Growth is bounded by the ceilings
the Owner already set. Kill switch: `GROW_OFF` file in the autopilot home (no growth; plans arm as written).

## Acceptance
`test_autopilot.py`: V-AP-GROW-{STARVED-DOUBLES, CEILING, RESEARCH-CEILING, NOT-STARVED, NO-COMMITS, BREAKER-SKIPS,
UNMEASURED-SKIPS, NEVER-SHRINKS, ENVELOPE-FALLBACK, KILL-SWITCH, SCALE-FLOOR, WIRED}; mutants grow_never,
grow_ignores_spend, grow_unbounded (ceiling removed), grow_no_fallback (admission skipped) killed; whole gate
AUTOPILOT_GATE_PASS. The commit and breaker conditions are pinned by checks only (NO-COMMITS, BREAKER-SKIPS).

## Evidence (2026-11-27, pane 1dd4b8cf)
- Gate on a GEX44 scratch copy: 480/480 checks, 231/231 mutants killed (227 before + 4), AUTOPILOT_GATE_PASS.
  3 mutants are still killed by a crash rather than a check (dry_writes_real, prearm_never_called,
  evo_escape_no_novelty); that is old debt.
- Deployed 2026-11-27T12:41:25Z under flock cron.lock: autopilot.py c2184f2f -> a6e9dd1e, test b36c3434 ->
  ec7657fb; rollback `*.bak-1dd4-grow-20261127T124125Z`. Smoke `autopilot.py conservation` rc 0 (433/433 conserved).
- First arm after the deploy: WSR S482R at 12:41:58Z, 9M without growth (S460R spent 7.6M of 15M: not starved), no
  error in cron.out. The growth path has not fired live yet.
- Replay over the live ledger: 19 of 438 closed or settled generations spent >= 95% of their authority. The rule
  would have fired at most 19 times (commit condition not replayed).
- Gate trap fixed in the same change: test_autopilot.py took AP_PP from HERE.parents[3], which is "/" in any GEX44
  copy, so 10 halt/arm checks failed with no reason given. It now falls back to ~/.claude/skills/claude-power-pack.

## Rollback
Touch `GROW_OFF` in the autopilot home (instant), or restore autopilot.py / test_autopilot.py from
`*.bak-1dd4-grow-*` on GEX44.
