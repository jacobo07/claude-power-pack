# CCR v5 continuity and scheduling - Master Plan backup (Reality Delta 2026-10-16 ~17:10 local)

Status: PLAN ONLY. Chat is the approval surface; this file is the backup. Nothing armed, no lease spent, no mission touched, no scheduled task changed, no commit.
All numbers below were read from live commands today (16:55-17:05 local) unless marked UNVERIFIED.

## 1. Reality (what the prompt got right and wrong)
Right: m-44dde27a3f1c (epoch 1) and m-a43d0aa7ce28 (epoch 2) are stored RUNNING with owners DEAD ("host lists session stopped"); L17 is open, cap 13,000,000, used 461,508; supervisor sweep alive; Env 0 not started.
Wrong or incomplete:
- The planner already decides on these missions: `plan_next` returns `none` with "recovery owner boundary: authority exhausted: -5,019,507 left of 12,000,000" (m-44dde) and "-2,107,834 left of 66,000,000" (m-a43d). `plan_next` has a `replace: owner dead` rule (gsd_mission.py:669) but the hold at :555 pre-empts it. The missions are over their OWN authority; L17 is a different, goal-level lease.
- A zero-model deterministic scheduler already exists: `tools/gsdx_chain.py tick` (receipt -> next unit, one unit per tick, bounded residuals, ledger in `~/.claude/state/gsdx-chain.jsonl`), 12 programme tick tasks Ready (Apr, Autonomy, Cdc, Cp50, Cpx, Dgl, Evc, Ewc, Gsdx, Pcc, QlExec, Trf, every 5-15 min) plus `PP-GoalSweep` and `PP-GsdLongRun-Sweep` every 5 min. For ccr: `PP-CcrChain-Tick` is DISABLED since 2026-10-13 (paused by coordinator e10a9f08 on a stop-loss), and only `stage2/` and `stage3/` chain.json exist; there is NO v5 chain.json.
- Root cause of "nothing arms": (a) no v5 chain.json and no compiled Env 0 packet; (b) the chain's one-writer rule (`gsdx_chain.py:9,371`) refuses to arm while any non-terminal mission has its cwd on the programme root, and the two zombie missions are non-terminal; (c) the tick is disabled. A coordinator pane was never the only way to arm; the deterministic path lacks its inputs.
- No CLI verb terminalizes a held mission (CLI: arm, arm-chain, session-start, handoff, directive, hold, release, bind, obligation, topology, authority, protocol, envelope, admit, supervise, status). Whether `supervise` can ever halt them: UNVERIFIED (reading `plan_next` says it returns `none`).

## 2. Lineage and capital (goal ccr)
Goal ccr: programme ceiling 251,000,000; settled 233,379,193; open 1,033,575; `executable` 15,587,232 (mission_spend programme-status).
Leases: L13 `ccr:v5` cap 79.0M used 80.60M (over by 1.60M); L14 `ccr:v5-stageA` cap 12.0M used 17.02M (over by 5.02M); L15 `ccr:v5-kernel` cap 13.0M used 0, closed; L16 `ccr:v5-coord-backbook` 22.0M used 21.98M (booking of d124ce03); **L17 `ccr:v5-kernel-env0-3` cap 13.0M used 0.46M OPEN, recovery reserve 1.0M, bound to no mission**. goal-status: remaining 12,538,492.
Reading: L17 is unspent by design, not stranded by a dead owner; it is unbound (no mission). Headroom outside L17: executable 15.59M - L17 remaining 12.54M = ~3.05M.
Both v5 overshoots (L13, L14) and the two incidents in section 5 share one cause: the breaker is asynchronous. Env 0 (synchronous next-call gate, sweep breaker priority) is the fix, and it has not landed.

## 3. Envelope 0 exact state (from ccr-v5 plan, `ccr-v5-economic-kernel-2026-10-15.md`)
Land exactly 9 files path-scoped into PP main (phase_lease.py, hooks/lib/mission_gate.js, session_budget_guard.js +5, gsd_mission.py +103, mission_spend.py +35, 4 test files), tests, revert on any failure. P50 2.5M / P80 3.5M / P95 4.5M / hard 4.0M. All inputs exist durably (commits 5bfce1df..9288c829 on ccr/v5, plan section 5). The one thing missing is the compiled packet file in the format of `stage3/WU-*.md` (format spec `vault/specs/mission-envelope-and-compiled-wu.md`: UNREAD).
Semantic decisions left: none for Env 0 itself (scope, files, gate are fixed by the approved plan). The packet is authoring work, not a decision.

## 4. What d124ce03 did that the runtime could not (partly UNVERIFIED)
Deterministic: read goal/lease state, pick the next envelope, write packet, `arm-chain` (arm --no-launch + envelope + admit, hold on failure), bind lease/worktree, book spend. Semantic: author packet text from the plan, judge DONE_WITH_LIMITS. The runtime already does the deterministic half for programmes that have a chain.json. v5 never got one.

## 5. Other incidents (read from `~/.claude/state/economic-incidents`)
Both belong to workstream survivalsmp-spawn (KobiiCraft Core Files), not to ccr.
- m-28ab89fff085, MISSION_AUTHORITY, 2026-10-15T14:21:08Z: spent 156,097,796 vs authority 155,000,000 (trip threshold = authority - 1,000,000 closeout reserve). Overshoot 1,097,796 above authority, i.e. 97,796 beyond the closeout reserve: this is invalid overshoot (detection latency), NOT bounded closeout use. Worker 68124f18 (also the most expensive KobiiCraft session in the 10-14..16 token audit). Unacknowledged. Action taken: cost hold, in-turn tool calls denied.
- m-ace6b0ef2472, STALL, 2026-10-16T12:21:08Z: 4,701,750 processed since the work tree last changed vs stall budget 3,750,000; spent 13,231,959 of 15,000,000 (1.77M under authority); estimate 7.5M. Detection fired before authority exhaustion: this is the stall breaker working. Worker 9f3ee6dc. Next safe action per incident: recompile the work unit before release.
Classification: same async-breaker family as v5's L13/L14. Neither is a liveness gap.

## 6. Design: reuse, not rebuild
| Prompt component | Reality | Action |
|---|---|---|
| Actionable Frontier | `gsdx_chain` already computes "next unit whose receipt/after/wait are satisfied" | reuse; add a read-only `frontier` view only if needed |
| Work Unit Compiler/Validator | packets are authored `.md`; `arm-chain` + `admit` (route_admission) validate route | write the Env 0 packet once; add a deterministic validator for required packet fields only if the unread spec lacks one |
| Zero-model arming | `gsdx_chain tick` | give v5 a chain.json; re-enable a tick |
| Event-driven | UNVERIFIED (chain ticks are timers; sweep every 5 min) | out of this tranche; measure missed-event latency first |
| Sweep as anti-entropy | `PP-GoalSweep`/`PP-GsdLongRun-Sweep` exist; zombie reconciliation absent | add a supersede verb |
| Continuation Object | capsule/rollover specs exist (`mission-capsule-rollover.md`, UNREAD) | later tranche |
| Capital liveness / stranded lease | `goal-lineage`, `programme-status` give the facts | detect-only report later |
| CCR estate controller | `agent_estate_audit.py`, `estate_shadow.py` exist (UNREAD) | later tranche; CCR itself is in shadow on 2.1.299+ (see master plan CORRECTION) |

## 7. Tranche S (the smallest authority)
S1 SUPERSEDE: new file `tools/mission_supersede.py` (not gsd_mission.py, which Env 0 edits) + test: `supersede <mission> --by <mission|none> --reason`, append-only ledger row, state to a terminal value that `gsdx_chain` already reads as TERMINAL, authority and evidence preserved, refuses a mission with a LIVE owner, dry-run default. Applies to m-44dde27a3f1c (superseded by m-a43d0aa7ce28) and m-a43d0aa7ce28 (superseded by the Env 0 mission once armed; terminal HALTED/ORPHANED with proof kept).
S2 V5 CHAIN: `vault/programs/ccr/v5/chain.json` (units Env0 -> Env1 -> Env2 -> Env3, `max_residuals` 1, route ladder from the Env table) + compiled Env 0 packet + `receipt` path; register it in the generic chain tick (`vault/programs/chains.json`, UNVERIFIED how it is consumed) or re-point `PP-CcrChain-Tick`.
S3 CANARY: `gsdx_chain tick --dry-run` must show Env 0 as the only armable unit; then one real tick arms it with zero model calls (receipt in gsdx-chain.jsonl). Env 0 then runs under L17 as a slim packet-bound unit (already funded: P50 2.5M, hard 4.0M, not part of this request).

## 8. Budgets (processed tokens incl. cache reads; unit costs from measured Stage 3 slim units 1.7-6.4M; confidence LOW-MED)
| Env | Scope | LB | Lower | P50 | P80 | P95 | Hard | Conf |
|---|---|---|---|---|---|---|---|---|
| S0 | this Reality Delta (spent) | 0.5 | 0.8 | 1.5 | 2.2 | 3.0 | spent | med |
| S1 | supersede verb + zombies + test | 0.5 | 0.8 | 1.2 | 1.8 | 2.5 | 1.8 | med |
| S2 | v5 chain.json + Env 0 packet + tick wiring | 0.5 | 0.8 | 1.2 | 1.8 | 2.5 | 1.8 | med |
| S3 | dry-run + one real arm (zero model) | 0.1 | 0.2 | 0.4 | 0.8 | 1.2 | 0.8 | med |
| S4 | continuation object | 1.0 | 1.5 | 2.5 | 4.0 | 5.5 | not requested | low |
| S5 | event-driven trigger + missed-event repair | 0.8 | 1.2 | 2.0 | 3.2 | 4.5 | not requested | low |
| S6 | capital-liveness report (detect only) | 0.4 | 0.6 | 1.0 | 1.6 | 2.2 | not requested | low |
| S7 | CCR estate anomalies | 0.8 | 1.2 | 2.0 | 3.2 | 4.5 | not requested | low |
| S8 | other-incident canaries | 0.4 | 0.6 | 1.0 | 1.6 | 2.2 | not requested | low |
| S9 | KV/FIOS/UKDL/CBR + CI | 0.6 | 1.0 | 1.5 | 2.5 | 3.5 | not requested | low |
Immediate request S1+S2+S3 hard authority = **4.4M** (S1 1.8 + S2 1.8 + S3 0.8), plus a 0.4M recovery reserve = 4.8M. Headroom outside L17 is ~3.05M, so ~1.75M exceeds it: either (a) lend 1.75M from L17 (leaving 10.8M against Env 0-3 P80 11.3M: tight) or (b) raise the programme ceiling 251M -> 253M. Recommendation: (b) +2.0M, so L17 stays whole for v5 Env 0-3.
Capital law check: the bill to prove (4.8M) vs the rent it prevents: v5 spent 2 overshoots worth 6.6M (L13 1.6M + L14 5.0M) and 22M of unbooked coordinator rent (L16) because arming and breaking were manual and asynchronous.
Time ceiling 6 h wall; stop-loss: any S unit above 1.5x its P50 twice -> Owner.

## 9. Fallback and bootstrap
Bootstrap does not depend on the new feature: S1-S3 use only prior-generation pieces (`gsdx_chain`, `arm-chain`, `admit`, ledger). If S3 cannot arm deterministically (e.g. packet fields missing), allow ONE fresh slim arming epoch (clean context, inputs = goal id, Env 0 id, packet path, lease, worktree; no coordinator transcript; cap 0.8M) and record the missing field as a first-class defect. Never the old coordinator, never this pane.

## 10. Mode by workstream
Reality Delta: EXECUTION (done). S1 supersede: EXECUTION. S2 chain+packet: EXECUTION. S3 canary: EXECUTION. S4 continuation, S5 event, S7 estate: PLAN then EXECUTION. S6, S8: EXECUTION. No ULTRA-PLAN: ownership is canonical (gsdx_chain owns arming; gsd_mission owns state).

## 11. Micro-commits (path-scoped; ccr/v5 worktree for new tools and vault; never the dirty main tree)
(1) mission_supersede + test; (2) v5 chain.json + packet; (3) tick wiring; (4) incident receipts/KV. Verify `git log -1 --format=%s` after each.

## 12. Done-gates
Zombie RUNNING count for ccr = 0; `gsdx_chain tick --dry-run` lists Env 0 as sole armable unit; real tick arms with model calls = 0 (ledger row); armed mission effective state RUNNING with LIVE owner; L17 bound to that mission; Env 0 result settled; next tick selects Env 1 without any pane. Mutation drills: supersede refuses a LIVE owner; a chain with a non-terminal mission on the root refuses to arm.

## 13. What returns to the Owner
A programme ceiling above 253M; any settings.json/hook registration; Env 4+ productive work; DONE_WITH_LIMITS judgment on Env 0; an acknowledgement decision on the two KobiiCraft incidents (not part of this tranche).
