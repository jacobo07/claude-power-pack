---
phase: 03-w2-cpp-integration-of-durable-jobs
plan: 03
requirements: [UAEF-W2-D7]
status: complete
key-files:
  modified: [tools/gsd_mission.py, tools/test_rotation_invariant.py]
---

# 03-03 Summary: wall-below-fresh-floor guard (launch finding 2, CONTEXT D7)

`apply_rotation_invariant` now runs `_apply_fresh_floor` after bounding the ceiling and token wall under the
compaction line. The minimum is fresh floor x 1.5. The floor comes from the record's `fresh_floor_tokens`,
then the policy's, then the measured constant 90,091 (epoch 1 of this mission, first call), so the default
minimum is 135,136 tokens.
- Ceiling or wall below that minimum, with room under the limit: raised, ledgered as
  `rotation_invariant.floor_guard` (verdict RAISED). This is kept separate from `repaired`, so existing
  ledger contracts don't change.
- Minimum above the limit (any `--autocompact` under ~193k): verdict UNVIABLE, values left alone, and
  `arm_preflight` refuses with check `fresh_floor_guard`.
- `CPP_FRESH_FLOOR_GUARD=off` turns it off.

## Evidence (2026-12-11, epoch 7)

- `python tools/test_rotation_invariant.py`: ROT_PASS=25/25, 1 INCONCLUSIVE (V-ROT-REPLAY: worker transcript
  8ff5e205 is not on this host. Unrelated to this plan.)
- Eight new gates: FLOOR-RAISES, -ABOVE-KEPT, -UNVIABLE, -RECORD-SOURCE, -IDEMPOTENT, -KILL-SWITCH,
  -PREFLIGHT-REFUSES, -MUTATION-DRILL. In the drill, a gsd_mission.py whose guard never raises turns
  FLOOR-RAISES red.
- Regression: test_gsd_mission 248/248, test_gsd_epoch 111/111, test_mission_continuity 38/38, test_arm_preflight 23/23.

## Deviations

- V-ROT-EXPLICIT-BELOW-KEPT now uses 150k instead of 120k. A 120k operator ceiling sits under the floor
  minimum, and raising it is the point of this plan.
- Not done here: the floor is not yet re-measured from live worker transcripts (`rollover.usage_facts` could
  supply it). The record field is the hook for that, and W6 priors is its natural owner.
- `tools/test_autocompact_per_session.py` is at 33/38 on this host (V-ACPS-I/E: compaction daemon flags left
  undelivered). It never imports gsd_mission and none of its code changed, so this plan didn't cause it.
  Recorded as debt.
