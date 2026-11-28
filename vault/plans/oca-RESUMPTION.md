# OCA + dgl/ukai-f0 continuation: resumption (2026-10-10, pane 9786d47c closed at its session breaker)

Plan: vault/plans/owner-capital-authority-2026-10-10.md. Packet: vault/plans/capital-packet-2026-10-10.json
(sha 4419ce11...). Owner approval "approve everything" is transcript uuid 35618a0c-0fb8-4840-be1a-c4c72cfe78f8
(session 9786d47c).

## Sealed
- Commits on feature/knowledge-acquisition: a30db705 (core; its mission_spend.py and ledger.py blobs were malformed
  by -U0 hunk staging), f1fe4b13 (capture hook, unregistered), 2e7d8497 and a1f5c920 (both blobs rebuilt from
  a30db705^ via update-index).
- Clean worktree at a1f5c920: OCA 14/14, GOAL_LEASE 10/10, GOAL 58/58, CHAIN 13/13, MSPEND 30/30, WS_LEASE 10/10,
  ADMIT 12/12.
- dgl: programme 37,000,000 applied by `capital-apply` from the chat approval (no terminal); the receipt cites the
  approval uuid. Replay returns "already applied". L1 closed at 17M (immutable). L2 "dgl:W3" has a 5.5M cap.
- pp-dgl commits: e1ffe906 (envelope 36M; the tick now runs the live gsdx_chain.py), 89f1d5d1 (W3 route target 5.2M).
- PP-DglChain-Tick re-enabled. W3 mission m-b86842a56634: arm hold released, estimate 5.2M, PREPARED at 20:14,
  waiting for launch by PP-GsdLongRun-Sweep (every 5 min).
- ukai-f0: capital-apply returned INVALIDATED (2,667,322 > 1,791,195 + 500K), as the packet requires. No programme
  set.
- Findings F1-F5: vault/programs/oca/FINDINGS.md. Build receipt: vault/programs/oca/BUILD-receipt.md.

## Update 2026-10-10 20:50 (pane ad653316)
- W3 stuck cause: admission recorded at arm (20:10) against route target 5.1M -> RECOMPILE (floor 5,112,072);
  89f1d5d1 raised the route to 5.2M but `admit` was never re-run, so every sweep re-read the stale verdict.
  Fix: `gsd_mission.py admit --mission m-b86842a56634 --route .../route-W3.json` -> ADMISSIBLE (need 5,112,072,
  target 5.2M, remaining 5.5M, no cap raised). Next sweep: LAUNCHING -> RUNNING epoch 1, owner 4580f4cc pid 42748.
  Lesson: after editing a route file, re-admit; the sweep never re-admits a non-ADMISSIBLE verdict by design.
- ukai-f0 zero-model route GREEN: test_recall_eval.py RECALL_EVAL_PASS=11/11 (exit 0, absolute paths, no cd).
  Committed pp-ukai-f0 ukai/f0 9f5fe9f3 (pathspec: tools/recall_eval.py tools/test_recall_eval.py vault/evals/).
  The v2 4.1M packet was NOT written: it was only "in case the no-model route fails", and it did not fail.
- Still open in F0 scope: list misses/false positives from report-baseline.json and write the F1+ decision packet.
  These need model work, so they need a capital decision (a bound packet) before any pane spends on them.

- v2 packet written: vault/plans/capital-packet-ukai-f0-v2.json sha c075d70ab2fe729857c0ed47397b6dd42bfa30590ac2e15ad5c4cb58839f7643
  (measured settled 2,667,322 open 0). Owner replied "y" -> capital-apply REJECTED, correctly: parse_approval
  (capital_authority.py:42) accepts only approve / approve everything / approve p80 / approve <goal> only /
  modify <goal> to <N>. A bare "y" is never an approval. The "Reply y" wording below was wrong; ask for
  "approve ukai-f0 only" instead.

- Queued-prompt defect: Owner approvals typed at an idle prompt arrived promptSource=queued and were refused.
  Fixed fb3ac314 (accept typed|queued; OCA 15/15, new gate V-OCA-QUEUED-OWNER-ACCEPTED red->green).
  Auto mode refused the first apply as self-modification; the Owner said "do it yourself, y" -> APPLIED,
  programme 4,100,000 (source capital:c075d70ab2fe:ukai-f0:6e06a21c...). L1 closed (succeeded), L2
  ukai-f0:F0-residual open: cap 1.2M, proof 200K.
- F0 residual DONE: pp-ukai-f0 d3e64cd6 = tools/recall_miss_list.py + misses-baseline.md (18 misses, 2/6 FP)
  + vault/plans/ukai-f1plus-decision-packet.md (options A/B/C). test_recall_eval 11/11.
- dgl W3 COMPLETED (unit_done check exit 0, receipt 4d70887e); L2 dgl:W3 closed at 4,271,922 of 5.5M. Chain
  self-advanced to W4: L3 dgl:W4 cap 6.4M, used 5,178,483 + open 1,102,690 at ~21:30 -> watch W4 near its cap.
  Programme 37M, total used 20,604,483.
- NEXT for ukai: Owner picks A, B or C in the decision packet; F1+ needs its own capital packet (goal ukai closed).

## Update 2026-10-11 ~10:30 (pane ad653316, Owner "go ahead")
- W4 m-abdc6e9e9470 sat BLOCKED since 21:45 on the goal-budget hook (L3: used + an open 1.1M reservation ~ cap).
  No new capital packet: the 37M programme already covers it. Path taken: `gsd_mission.py hold` -> stop_owner
  (host: stopped, DEAD) -> supervisor settled HALTED -> steward wrote W4.md.residual.md -> chain closed L3 at
  MEASURED 4,676,191 (26 calls, ~180K/call; the 1.1M was a reservation, not spend).
- pp-dgl 78dc65f9: chain.json W4 max_residuals 1 + route_ladder [route-W4, route-W4-r1]; route-W4-r1 = 15 calls,
  target 3.0M, stop 3.4M (admission floor 2,142,630).
- Chain armed residual m-ae7267be37dc; lease L4 dgl:W4:r1 cap 3.4M open. Programme settled 20,102,191 / 37M.
- Gates at stop: GOALCRASH 11/11, AUTOPSY 10/10, GOALAUTOPSY 5/5, GOALDRAIN 5/6 (V-DRAIN-DENIES-SPAWN-AT-EDGE red:
  the remaining-0 refusal answers before DRAIN). Left: that gate, commits, mutation drill, regression, receipt, W5 packet.
- If r1 stops short again the chain reports residual_exhausted -> Owner decides (no second residual).
- ukai option A chosen. Packet vault/plans/capital-packet-ukai-f3lite.json sha 0c8d2ff0416f...; Owner "approve ukai-f3 only"
  -> APPLIED programme 2.5M. Goal ukai-f3 declared (cap 2.1M, root Apps\pp-ukai-f3, worktree branch ukai/f3 from d3e64cd6).
  pp-ukai-f3 209c01ba = WU packet vault/plans/ukai-f3lite.md + route (10 calls, 1.9M/2.1M). Armed m-5cccff5ecd51,
  ADMISSIBLE (need 1,366,020 <= remaining 2.1M), PREPARED for the sweep. F4 needs its own packet sized from F3-lite's cost.

## Next 3 actions (pre-20:50, items 1-2 done above)
1. `gsd_mission.py status`: has m-b86842a56634 left PREPARED? If it is still PREPARED after 2 sweeps, diagnose the
   sweep. Never re-arm by hand.
2. ukai-f0: first try the zero-model route. Run tools/test_recall_eval.py in pp-ukai-f0 (absolute paths, no cd).
   If green, commit tools/recall_eval.py tools/test_recall_eval.py vault/evals/ by pathspec and record the
   attribution. Otherwise one refreshed Owner packet: about 4.1M programme (2.67M spent + 1.2M + 0.2M proof).
3. Owner-only:
   (a) Register hooks/owner_capital_capture.js in the dispatcher UserPromptSubmit-chain. Auto-mode denied it.
   (b) Protect state/capital-authority/ in session-file-guard.js.
   (c) Decide on the ukai +7.1M pre-bind overstatement (F2).

## Owner decision 2026-10-10 (after the session tripped its breaker)
- The Owner answered "y" to: "Should I give ukai-f0 a 4.1M total now in case the no-model route fails?"
- That reply is NOT capsule-applicable. The question carried no packet sha, so `capital-apply` will refuse it, and
  that refusal is correct. This is a coordinator error: an Owner capital question must always show a packet hash.
- Next pane:
  1. Write vault/plans/capital-packet-ukai-f0-v2.json with goal ukai-f0, measured_at_packet settled 2,667,322
     open 0, ceilings P50 3.8M / P80 4.1M / P95 4.5M, default P80, the same F0-only scope, exclusions F1+ and goal
     ukai, proof 200,000, expiry 7 days.
  2. Show its sha in the message.
  3. Ask exactly once ("Reply y to apply ukai-f0 4.1M").
  4. Run capital-apply.
  5. Close L1. Open L2 with succession id "ukai-f0:F0-residual" and a 1.2M cap plus 0.2M proof reserve.
  6. Run the F0 residual: zero-model route first; F1+ stays excluded.
- UKDL candidate: "every Owner capital question carries its packet hash; an unbound yes cannot be applied".

## Do not
Touch the econ-contain hunks (pane claude-power-pack-11 owns econ-contain). Raise any lease cap. Start F1+.

## Update 2026-10-11 afternoon (pane ad653316, Owner "y both" + "do it yourself")
- F3-lite DONE (pp-ukai-f3 4d25e7a0): recall@5 0.64->0.72, MRR 0.586->0.679, FP 0.333 flat; q19/q48/q17/q49 flipped; q18 indexed
  but outranked (F4). Settled 1,567,130 / 2.1M, ~14 calls (~112K/call). Open: p95 latency 181->481 ms (single cold run).
- W4 r1 m-ae7267be37dc: breaker tripped at 31 calls; hold + stop_owner -> HALTED, L4 settled 3,515,527. Economic fence then
  blocked every write to pp-dgl (exhausted lease); Owner "do it yourself" -> goal-lease-open L5 dgl:W4:r2 cap 2.0M (no
  authority required, inside the 37M programme). pp-dgl 65dfdfd2: max_residuals 2, route-W4-r2 (10 calls, 1.8M/2.0M),
  W4-r1-handoff.md (worker had written over RESUMPTION_FILE.md; restored). Residual file carries a pointer to the handoff.
- APR-3 regression fixed, PP 3484a095: forecast() raised FileNotFoundError on unrouted successors (route-W5.json), so
  every dgl tick crashed. Gate V-APR3-UNROUTED-UNIT-NOT-A-CRASH red->green; chain test files all green. Dry-run: arm W4 r2.
- F4 packet written: vault/plans/capital-packet-ukai-f4.json sha 0987991dd9027314a314f3ba6007855b69fb78a3eeb5f240a0fcec053bffdb08
  (P80 3.2M, L1 2.8M + 0.4M proof). Needs Owner "approve ukai-f4 only"; then worktree pp-ukai-f4 from ukai/f3 4d25e7a0.
## Update 2026-10-11 evening (pane ad653316)
- F4: capital APPLIED 3.2M (approve ukai-f4 only, sha 0987991d); goal ukai-f4 L1 2.8M root Apps\pp-ukai-f4 (ukai/f4 from 4d25e7a0);
  pp-ukai-f4 15e2e5c4 + a535ab3c (route 19 calls, 2.65M/2.8M; packet text still says 22). m-53270329468a RUNNING.
- W4 r2 m-7faa88740868: stall breaker (983K w/o tree change) at 22 calls, L5 settled 2,156,254, nothing committed; 2 green test
  edits left uncommitted in pp-dgl. Owner 'go ahead' -> L6 dgl:W4:r3 2.5M; pp-dgl 47e2258e max_residuals 3, route-W4-r3
  (16 worker calls = admission max at 2.5M, envelope calls 20). Residual file: commit-first pointer. Dry-run: arm W4 r3.

## Update 2026-10-11 late (pane ad653316, Owner y)
- W4 DONE: pp-dgl 379c7338 (receipt + W5.md + route-W5.json + test_goal_budget_admission 54/54). r3 m-77ecef4d7c1c held+stopped, L6 settled 2,725,916.
- W5 (DEPLOY into live PP checkout) arm REFUSED: route-W5 28 calls needs 3,959,256 > target 3.0M; held mission m-afd50917585a PREPARED. Owner picks: thin to 22 calls or widen.
- F4 m-53270329468a held+stopped, settled 3,180,887 (~167K/call). Residual packet vault/plans/capital-packet-ukai-f4-v2.json (P80 4.8M, L2 1.4M+0.2M) needs 'approve ukai-f4 only'.
