---
covers: [ascension, autopilot, self-merge, close-retry, evolve, ff_to]
owner_approval: "sí" (2026-11-28, pane abd48ae5, to proposals A, B, C)
---
# Ascension autopilot: merge over its own commits, retry its own close

## Problem (measured 2026-11-28, GEX44)
- MKWLIB S563L and WIIPARTY S540W parked "branch" (NOT_ELIGIBLE). The product's divergence from the generation
  branch was the autopilot's own commits, all by author `kobii-gex44-mission`: the arm commit ("<gen>: autopilot
  packet + archive previous milestone"), the scaffold milestone, and a settled generation's closeout.
  `evolve._merge_over_factory` admits only subjects starting with "factory F5: ".
  - MKWLIB: one file on the product side, no overlap with the branch, clean merge-tree.
  - WIIPARTY: the only overlap was `.planning/STATE.md`, and merge-tree conflicts there.
- FIFA S458F sat 26 h. gsd_mission `close` set an owner_stop hold, then refused with a CasConflict, because a
  worker took the mission in between. The arm returned RETRY, but `lane_tick` returns on any hold that is not a
  checkpoint, so no later tick touched it.

## Rules
A. A divergence where every commit is a factory-lane commit or a mission-author commit is merged under the same
   conditions as factory-only: no shared file, and a product with no tracked changes.
B. In an A merge, the only shared path admitted is `.planning/STATE.md`. If the merge conflicts only there, the
   branch side (the worker's newer state) is kept and the merge is committed. Any other conflict aborts the merge
   and the product is left untouched.
C. An owner_stop hold whose reason is the autopilot's own close ("close requested, stopping worker: Autopilot: ...")
   is retried with `close --outcome COMPLETED`, at most 3 times and 900 s apart. Each attempt writes a
   `close_retry` ledger row. After the 3rd failure the lane parks with an owner_queue line. A stop with any other
   reason is never touched.

## Kill switches and rollback
- `SELF_MERGE_OFF` next to evolve.py turns off A and B. `CLOSE_RETRY_OFF` in HOME turns off C.
- Rollback: the `*.bak-abd4-selfmerge-*` copies in ~/agora/ascension-autopilot.

## Acceptance
- V-EVO-FF-TO-SELF-DIVERGED-MERGED, V-EVO-FF-TO-SELF-STATE-CONFLICT-BRANCH-WINS, V-EVO-FF-TO-SELF-OVERLAP-REFUSED,
  V-EVO-FF-TO-SELF-OFF-REFUSED.
- V-AP-CLOSE-RETRY-AUTOPILOT-STOP, V-AP-CLOSE-RETRY-FOREIGN-UNTOUCHED, V-AP-CLOSE-RETRY-OFF,
  V-AP-CLOSE-RETRY-BOUNDED-PARKS.
- Each has a mutant in the drill, and the full gate reports AUTOPILOT_GATE_PASS with none surviving.
