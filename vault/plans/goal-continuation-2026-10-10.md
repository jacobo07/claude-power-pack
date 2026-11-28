# Goal Continuation: resume dgl W3-W8, then UKAI F0 on a successor lease (2026-10-10)

Status: AWAITING OWNER (one capital decision). Replaces the partial scan in
`Apps\pp-ukai-f0\vault\plans\goal-continuation-2026-10-10-reality-delta.md`.

## Reality delta (measured 2026-10-10, main checkout, no cwd bind)
| item | value | source |
|---|---|---|
| ukai | cap 5.0M, used 6,105,859, open 457,107, lease L1 not closed, programme null | `mission_spend.py goal-lineage --goal ukai` |
| ukai-f0 | cap 1.5M, used 1,791,195 (+19%), open 315,395, L1 not closed, programme null | same, `--goal ukai-f0` |
| dgl | cap 17M, used 11,154,078, remaining 5,845,922, programme null, single lease L1 | same, `--goal dgl` |
| dgl chain | W1, W1b, W2 DONE. W3 refused 8 times: envelope 16.0M - used 11.15M = 4.85M < need 5.1M | gsdx-chain.jsonl `refuse_envelope` rows |
| pp-ukai-f0 | branch ukai/f0, HEAD d5466867; untracked tools/recall_eval.py, tools/test_recall_eval.py, vault/evals/, RESUMPTION; hook-generated docs/* (not F0 scope) | `git status` |
| recall-eval test | written, never run | ukai-f0-RESUMPTION.md |

## Root cause (source-confirmed)
- `modules/provider_routing/ledger.py:322` and `hooks/session_budget_guard.js:239` both say "a crossed cap is never
  raised -- declare a new goal id". The only continuation offered is a new goal id. That is Owner mechanics.
- The lease machinery is already live: `goal-lease-open`, `goal-lineage`, `programme-status` and `goal-programme`
  came from dgl W1. But every goal still runs on a single L1 whose cap equals the goal cap, and none has a programme.
  Nothing opens L2 automatically: atomic succession is W3 and is not built.
- Evidence of lineage fragmentation: ukai -> ukai-f0 was a new goal id where a lease should have rotated. Five more
  lineages were fragmented the same way (dgl memory).
- Dead continuation: the crossed ukai/ukai-f0 L1 leases are `closed:false`, with open reservations of 457K and 315K.
  No continuation class is recorded.

## Owner map (HR-NOVELTY-001)
| responsibility | verdict | owner |
|---|---|---|
| durable goal vs lease, immutable crossed lease, programme envelope, reserve fields | ALREADY_DONE (W1) | ledger.py, mission_spend.py |
| workspace writer CAS / fencing / cwd = observe | ALREADY_DONE in pp-dgl, NOT INSTALLED (W2 -> W5) | workspace_registry.py, goal_binding.js |
| terminal reconciliation, UNKNOWN_RESERVED TTL, exactly-once succession, residual packet | IMPLEMENT = W3 | new tools/goal_succession.py |
| predictive drain, reserve enforcement in guard, crash matrix, dead-continuation detection | EXTEND = W4 | guard + chain tick |
| guard text "new goal id" -> "successor lease opened / AUTHORITY_REQUIRED" | EXTEND = W5 install | session_budget_guard.js |
| self-host on a real lineage | W6 + W7 (verify-only) | live CLI |
| cross-domain canary, UKDL/FIOS/CBR, retire manual successor instructions | W8 | vault |
| Goal Intent Compiler / Goal Factory | EXTEND, minimal: dedup check in `goal-declare` inside W8; no new OS | mission_spend.py |
| separate Goal Liveness Guardian | NO_WORK: chain tick + W4 dead-continuation check | gsdx_chain tick |

## Sequence (no coordinator pane; zero-model tick arms each unit)
1. Owner raises programme authority (below). I then set chain.json envelope = programme minus 1.0M proof reserve,
   re-enable PP-DglChain-Tick, and exit this pane. This pane never cwd's into pp-dgl.
2. W3 -> W4 -> W5 (install) -> W6 -> W7 -> W8. Each unit writes the next packet from measured cost.
3. After W5 is live: UKAI F0 continues as `ukai-f0` lease L2. The successor tool seals L1 as immutable, settles the 315K,
   and opens L2. The packet for L2 = the F0 residual only:
   (a) run `python tools/test_recall_eval.py`, expecting 11/11; on RED, fix only the local defect;
   (b) list misses and false positives from report-baseline.json;
   (c) commit by pathspec `tools/recall_eval.py tools/test_recall_eval.py vault/evals/` (no hook docs/*);
   (d) write the F1+ decision packet and STOP.
   This run is the production canary for MDG 1-4, 7 and 23.

## Budget (tokens, processed; per-unit sizing from W3 route 5.1M and W1-W2 actual 11.15M / 3 units)
| block | SLB | LOWER | P50 | P80 | P95 |
|---|---|---|---|---|---|
| A architecture (W3, W4) | 3.0M | 7.0M | 10.5M | 12.5M | 14.5M |
| B install/self-host/verify/CBR (W5-W8) | 4.0M | 8.0M | 11.5M | 13.5M | 16.0M |
| C UKAI F0 residual (lease L2) | 0.4M | 0.6M | 0.9M | 1.2M | 1.6M |
| total | 7.4M | 15.6M | 22.9M | 27.2M | 32.1M |
Decomposition of P50: novel architecture 6M; deterministic implementation 5M; proof/canaries/adversarial 6M;
closeout/recovery 1.5M; cross-domain 1.5M; CBR/UKDL 1.5M; UKAI 0.9M. The meta-optimization tax is this planning pane
(about 0.3M) plus zero coordinator. Confidence is low-medium: W2 spend was NOT MEASURED. W1-W2 cost 3.7M per unit
including misattribution.
HARD STOP = the programme value. A unit refused by the envelope produces one AUTHORITY_REQUIRED notification, then the
chain waits.

## Owner decision (the only one)
dgl used 11.15M. Blocks A+B at P80 (25.9M) plus the 1.0M proof reserve = 26.9M still needed.
- dgl programme 38,000,000 (17M already granted plus 21M new)
- ukai-f0 programme 3,400,000 (1.79M already spent plus a 1.6M L2 at P95)
Commands (each one asks you to type the goal id; an interactive terminal is required):
  python tools/mission_spend.py goal-programme --goal dgl --value 38000000 --source "Owner 2026-10-10 goal-continuation" --owner
  python tools/mission_spend.py goal-programme --goal ukai-f0 --value 3400000 --source "Owner 2026-10-10 goal-continuation" --owner
F1+ stays out of scope.
