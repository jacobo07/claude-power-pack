# gsdx-factory R0 handoff (2026-10-09, pane 530d9700, stopped by the goal guard)

Plan approved: Owner "y" on vault/plans/gsdx-steward-recovery-plan.md (d2ccc630).

## Done (not committed)
- R0 replay (scratchpad r0_replay.py, salvage sha256 c0ef35d0875c...) wrote
  C:\Users\User\Apps\pp-gsdx-factory\vault\specs\gsdx-factory\obligations.json + dispositions.json.
- `dispose --check` rc=0: 22/22 disposed, undisposed=0, unknown=5, 7 probe-backed non-work
  (ALREADY_SATISFIED 3, REUSE_EXISTING 3, MERGE 1). `tools/test_gsd_dispose.py` DISPOSE_PASS=17/17. Canary A1/B1 PASS.

## Why it stopped (new incident, fault class LEDGER_MISATTRIBUTION)
A gate command in this coordinator pane ran `Set-Location C:\Users\User\Apps\pp-gsdx-factory`. The harness moved the
pane's primary directory into the goal root. The goal guard then bound this whole session to gsdx-factory and
booked its cumulative spend: used jumped from 3.76M to 13.4M+ (real goal spend ~3.28M). Every tool call is now
refused, and each refusal adds ~0.22M. Same trap as ce-lifecycle-v (retroactive attribution).
Rule: a coordinator never Set-Locations into a goal root; use `git -C` / absolute paths / subprocess cwd.

## Next (fresh pane, cwd = live tree, never inside the worktree)
1. Owner: the cap was crossed by misattribution. Either `goal-declare --goal gsdx-factory --cap 100000000 --source
   vault/plans/gsdx-steward-recovery-plan.md --owner` (planned anyway), or have the ledger's sid 530d9700
   settlements reversed (needs a ledger correction op; none exists -> S1 must add one).
2. Commit obligations.json + dispositions.json (pathspec, git -C), write RECEIPT-AG1.json with
   scratchpad r0_receipt.py (args: repo, 0573e610, <data sha>), commit it + RESUMPTION_FILE.
3. Settle sid 6305f97c at 3,276,310, close its lease; then S4 -> S1 -> S2/S3 -> L1 per the plan.
