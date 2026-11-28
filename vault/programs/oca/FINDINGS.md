# OCA findings (2026-10-10, session 9786d47c)

## F1. Ghost "final" holds hid real overshoot (HARD_CAP_OVERSHOOT, UNKNOWN_SPEND_TREATED_AS_ZERO): CONFIRMED
- Symptom: ukai-f0 reported used 1,791,195 = settled 1,475,800 + open 315,395 (two `final` holds of 165,395 and
  150,000, with no tombstones).
- After `goal-settle` on both sids (transcript-measured), used = 2,667,322 against the 1.5M cap: +78%, not +19%.
  Per goal-autopsy: 0df9bb9c 2,061,449 / 14 calls; 84569b92 605,873 / 4 calls. Both bound, pre_bind 0.
- Cause: a `final` hold is sized at one call (per_call). It stays RESERVED until a later settle, so the ledger shows
  the reservation instead of what the session actually spent after it was refused. Nothing settles a dead pane: the
  chain settles only chain-mission sids.
- Economic effect: the visible overshoot understated the real one by 876K on ukai-f0 alone.
- Fix owner: dgl W3 (terminal reconciliation of dead sids by measured transcript). Guard: the economic ghost
  detector (an exhausted or dead sid with an open hold older than the leak window gets settled by the reaper).
- Universal pattern: a reservation is a lower bound on the spend of a pane that was refused, never its value.

## F2. goal-settle books pre-binding history as goal spend (MISATTRIBUTION): CONFIRMED, caused by this session
- `mission_spend.py goal-settle --goal ukai --session 3c6351ff...` booked 8,442,220. goal-autopsy splits it as
  pre_bind 7,105,700 / bound 1,336,520. ukai used went from 5,874,197 to 13,424,919.
- Cause: goal-settle settles the cumulative transcript measure. The prebind watermark exists in the ledger
  (`prebind` op) but settle does not subtract it.
- Current state: ukai's ledger overstates spend by about 7.1M. That is the safe direction, since overstated spend never
  authorizes spend, and ukai is closed and outside the approved scope. Correcting it lowers a mark, which raises
  headroom, so it is an Owner action (ledger `correct`, authority required). Not done.
- Fix: goal-settle must settle `measured - prebind[sid]`, or use autopsy's bound figure. Regression test:
  pre_bind > 0 must not raise used.
- Universal pattern: a settle that measures a session must measure only the part bound to the goal.

## F3. ukai-f0 approval INVALIDATED by its own invalidator (working as designed)
- The packet bound ukai-f0 at settled+open = 1,791,195. The invalidator is "settled+open at apply exceeds that by
  more than 500,000". The true figure is 2,667,322 (+876,127). The excess is previously hidden spend (F1), not new
  spend, but the invalidator is literal.
- The P80 3.2M ceiling would now leave 0.53M for L2, below the F0 residual P80 of 1.2M plus the 0.2M proof reserve.
  A refreshed ceiling needs a new Owner decision. dgl is unaffected: settled 11,154,078, open 0, both unchanged.

## F4. Self-escalation hole in set_programme: CONFIRMED (fix in the OCA build)
- ledger.py `set_programme` admits a FIRST programme value from inside the agent with no upper bound, and
  `lease_open` trusts it.

## F5. gsdx_chain envelope reads the current lease's spend, not total: CONFIRMED (fix in the OCA build)
- `_live_state` returns `g["used"]`, which becomes current-lease spend once L2 exists.
