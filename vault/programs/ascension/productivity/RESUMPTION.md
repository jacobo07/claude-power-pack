# Ascension productivity addendum: resumption (updated 2026-11-29 ~17:20Z, laptop pane b3dccdb2)

**Goal.** Plan `vault/plans/ascension-productivity-addendum-20261129.md` (Owner APPROVED R1-R5, P50 9M / cap 12M pane
tokens, 0 GEX44 ledger). Parent obligations folded in: `vault/plans/cdf-epistemology-authority-20261129.md` D3/D5/D6/D7.

**Done (git-verified).**
- CAPITAL-AUTH-004 closed. Worktree `C:\Users\User\Apps\pp-mission-capital` (gsd/mission-capital): 381371d0e tests,
  4106448b9 option A (declared standing turns). Deployed GEX44 md5 cbadc012b0a4; backup `~/backups/auth004c-20261129T162708Z`;
  registry `~/.claude/state/standing-delegations.json` (3 autopilot turns). Live: T2 ceiling 70M, 8 lanes None, capy 600M.
- R1 autopsy: 32d1cd3eb (`productivity_autopsy.py`, V-PA 13/13, `productivity/autopsy-2026-11-29.md`).

**Next (in order).**
1. R2 KSR gate: Owner chose "ruling to the lane". Delivered as KSR ruling **fc62384f** (2026-11-29 ~18:03Z, 963 chars,
   refines 087b57b8). A wrong first draft, 84f58277, was reverted before any tick consumed it (answers_seen 21; backup
   `answers.jsonl.bak-b3dc-ksrgate-20261129T180141Z`). NEXT: confirm `owner_ruling_delivered` for fc62384f in ledger.jsonl,
   then the KSR generation's judge verdict: S664K must stay red and the S689K index must go green. Done-gate B = a judge
   AGREE on that repair.
   19:05Z: `owner_ruling_delivered` fc62384f to m-85d3cf276f75 at 18:05Z confirmed (answers_seen 22/22). No KSR generation yet:
   every lane is in "budget wait" since the daily 1.0B cap filled at 14:33Z (resets 00:00Z).
   21:01Z Owner "raise the daily limit +200M": DAY_CAP 1.0B -> 1.2B deployed (live md5 3199367b353d, test pin updated,
   suite 567/567 on a copy first, backup ~/backups/daycap1200-20261129T210102Z, ledger owner_rule row). TOTAL_CAP 7.7B
   unchanged (~784M left: it becomes the binding limit).
   21:05Z judge AGREE on S693K residual (pre-ruling gen): class INSTRUMENT_FAIL (SA control 2<12, SB pool 6<40) -> REPAIR.
   21:09Z S696K armed (m-892576168725, 9.4M); its Phase 2 = instrument repair per fc62384f, Phase 6 re-runs
   test_s662k_freeze / test_ksr_s677k_pool. Done-gate B = judge AGREE on the S696K checkpoint (pending).
   MKWLIB: Owner "+400M" (21:41Z): state.json research_cap 212.5M -> 612.5M under autopilot.lock (backup
   state.json.bak-b3dc-mkwlib400-20261129T214130Z), ledger owner_rule row, ruling 97d127cf (keeps 0bbc3391 scope).
   21:50Z tick: PARKED -> WAITING, cap intact. NEXT: its first generation must report net-new ids vs match/MKW.json.
   KSR S696K judged AGREE 21:51Z: gate repair landed (pool 1741/40, control 1574/12; test_ksr_spent_v2 pins S689K
   green and S664K red with M1-M4). Done-gate B met. Next blocker: permuter positive control 0/20; S703K repairs it.
   MKW parked 21:40Z (2 breaker re-plans). Cause: S687M m-fa87c1531fb8 worked on worktree-s661m (18 commits, chunks
   1-7 verified, interim checkpoint NOT_FINAL); lane/mkw got 3 autopilot bookkeeping commits -> diverged -> launch held.
   Owner "rec": merged lane/mkw into worktree-s661m (d51702e8; only .planning/STATE.md conflicted, lane side kept;
   backup ref refs/backup/b3dc-s661m-pre-merge), ruling 3a6686ce (continue S687M, chunk 8 of 8). 22:30Z tick: WAITING,
   autopilot brought the work home (product d138c4f9). Worker launch not yet seen at 22:37Z. Product still has an
   uncommitted 1-line .ctors addition in config/RMCP01/module/splits.txt (since 04:01Z, origin unknown; untouched).
   11-30 13:14Z: MKW still held 'behind_dirty' 15 h by that line (_tracked_dirty uses --untracked-files=no). Owner
   'go ahead': stashed under autopilot.lock (stash@{0} on lane/mkw, 1-line diff verified first). 13:24Z product
   fast-forwarded to 1d4b000f (S687M P3: 425/427 units adopted, H-A SUPPORTED); lane WAITING, launch next tick.
   MKWLIB re-parked 11-29 22:10Z: unpark resumed the OLD S629L mission m-adf2a8fafdde (authority 1.7M), which halted
   without a checkpoint -> INSTRUMENT_FAIL; research_spent unchanged, the +400M never reached a new gen. Needs a
   ruling (with --supersedes 97d127cf) to close S629L and arm a fresh generation: Owner question pending.
   KSR STOPPED 08:48Z by planner: lever q_fallback_cert has an empty cohort (all 45 S26C BINARY_EXACT ids certified).
   Overnight S734K-S740K: 6 AGREE, 1 INCONCLUSIVE. Next route is the Owner's (owner_queue.md line 1696).
   18:11Z: KSR STOPPED again 15:55Z (selector re-picked q_fallback_cert; 4 such stops since 11-22), research 309.5/312.5M;
   TOTAL_CAP had 7,645M of 7.7B booked. Owner '900M y descarta palanca, deberia ser autonomo' then '+900M', '+2B':
   18:13Z q_fallback_cert in KSR retired (backup state.json.bak-b3dc-ksr-retire-20261130T181348Z). DEPLOY 1 18:49Z
   (live md5 b016cdd7a116, backup ~/backups/lvret-cap-20261130T184919Z): retire_stopped_lever (a planner stop naming the
   handed lever retires it; ledger kind lever_retired) + TOTAL_CAP/UNLOCKED_CAP 9.7B (pin V-AP-BUDGET-OWNER-9700M), suite
   AUTOPILOT_GATE_PASS on the copy, new test 10/10 (red on base). KSR research_cap 1,212.5M, ruling 3e35ba99.
   18:54Z it retired ksr_type_width_narrow by itself but still STOPPED (one design round per plan). PATCH 2 (md5
   a78f69e2db97): LEVER_REDESIGN_MAX=4 design rounds while each stop retires a lever; test 13/13 (2 red on live).
   Suite AUTOPILOT_GATE_PASS (268/268 mutants). DEPLOYED 19:13Z (backup ~/backups/lvret2-20261130T191303Z), KSR
   STOPPED -> WAITING. 19:21Z it retired ksr_pairedsingle_handsource itself, round 2 planned, policy re-plan 1, 19:27Z
   armed S776K m-438848f0e121 (10M) on lever ksr_asmb_wholefn_pool921_wave (pool 921, floor 100). No Owner touch.
   20:34Z Owner '1. le doy 1.2B mas 2 si, a ese le doy 2.4B': MKW research_cap 262.5M -> 1,462.5M, FIFA 362.5M ->
   2,762.5M (backup state.json.bak-b3dc-mkwfifa-cap-20261130T203449Z, 2 ledger owner_rule rows), FIFA ruling f03e40bf
   (budget only). 20:35Z FIFA PARKED -> WAITING, re-judging checkpoint_s698f_pivot1. budget_admits at 20:34Z: total
   7,721.7M of 9.7B booked (~1,978M left for ALL lanes), today 681.5M of 1.2B: TOTAL_CAP binds before these lane caps.
   Owner 'subelo': TOTAL_CAP/UNLOCKED_CAP 9.7B -> 11.3B. Copy /tmp/cap3-b3dc (pin V-AP-BUDGET-OWNER-11300M): full suite
   AUTOPILOT_GATE_PASS, 268/268 mutants. DEPLOYED 20:54Z: live md5 40c27e4e28e0 (AST == tested copy; only the comment
   keeps the older cap history), backup ~/backups/cap113-20261130T205425Z, ledger owner_rule (lane ALL), status rc=0.
   20:54Z: total 7,745.0M of 11.3B booked (~3,555M left, shared by all lanes); today 706.8M of 1.2B.
   12-01 Owner directive (KSR-WSR) + 'y' to vault/plans/ascension-ksr-wsr-bridge-20261201.md: ledger arm_reserve KWB
   160M; rulings WSR 78aeeeba (skip KSR-certified, S828R last research gen until W1 gate), KSR 17ff5986 (skip
   ~/agora/kwb/wsr_matched_ids.json); Ralph mission m-99f85cdc1f31 (clone ~/missions/kwb, 160M, 12 cyc/24h) RUNNING
   09:18Z session 7daf6807; D1 sent: the 11-19 factory (~/agora/factory) already transferred ~8.6k, so P0 = why 8,244
   did not. NEXT: confirm WSR armed no new research gen after S828R; read KWB Phase 1 inventory; release unspent
   reservation at mission end (manual reserve_release row).
   12-01 ~10:00Z Owner 'go ahead' on bottlenecks (72h measure, scratchpad prod1.sh: 2,490M booked, 123 AGREE / 78
   INCONCLUSIVE / 23 DISAGREE of 197 verdicts). Done: TENNIS unblocked (stash@{0} in tennis-all-match = stale
   tools/s730t_readctx.py, blob == 1cb262b81; continuation ff'd 09:53Z); WIIPARTY PARKED -> WAITING with
   unfinished_streak 0 + ruling 86ce50cd (S723W HELD 24/24 SUPPORTED; do the Phase 4 wave of 1,312 rows). Found:
   ~/agora/factory (cron lane.py, 0 tokens) is LIVE for MKW/MKWLIB/WSR/WIIPARTY, but WSR's link is broken since
   11-26 (multiply-defined s398_* vs library: __signbitd/__fpclassifyf x93) -> factory + WSR carve blocked; sent to
   KWB as D2 (patch only). WIIPARTY factory GATE REFUSED since 11-29. Policy refusals: 20/27 are FIFA "new profile
   without S26C condition" wording (planner side; the policy guard stays). Behind_dirty: MKW splits.txt+configure.py
   dirty again at 09:51Z (auto774 line, writer not yet identified), MKWLIB census/targets, FIFATC f53/drafts.jsonl.
   Owner '1. y 2. rec' (13:59Z). MKWLIB: a ruling alone re-parks (continue_halted refuses while continued_from is set;
   halt_resumable needs pending_plan continue:<mid>). Under autopilot.lock: backup state.json.bak-b3dc-mkwlib-cont-
   20261130T135914Z, popped stale continued_from m-d00349834e03, set pending_plan continue:m-adf2a8fafdde, ledger
   owner_rule row; ruling e64e142b (695 chars, refines 97d127cf). 14:06Z S629L settled (5.02M, corrected 3.32M), product
   ff to a768a653 (dirty s625l/census.json kept, untouched), S750L armed m-f10723281e63 (8.5M). KSR: ruling c90d0a01
   (866 chars): route = S740K residual (3 NO_COMPILE ids, stderr, new spelling), never q_fallback_cert. Plan 1 refused
   (EVO still selects q_fallback_cert), plan 2 passed: S749K m-84a38cd2ac45 (6.2M) froze pre-registered variants V1-V3
   for the 3 ids through the unchanged S740K wave judge (87cbf3e28). KSR research left ~22M. MKW RUNNING S747M.
2. D3 NO_WORK deploy: the laptop run was abandoned (stalled, RAM). Gate moved to GEX44 copies in /tmp/nwgate-b3dc/d1/d2
   (base = live md5 555c6debc0e6, patched = cbff5cd4e64e): NO_WORK test 10/10 patched, red pole fails on base. Full
   test_autopilot.py: AUTOPILOT_GATE_PASS rc=0, 567/567 on both (identical). DEPLOYED 19:34Z via `dp4.sh`: live md5
   cbff5cd4e64e, backup ~/backups/nowork-20261129T193449Z, nowork test 10/10 in place, status rc=0, answers.jsonl untouched.
   Future re-rulings on a subject already ruled need `autopilot.py answer <LANE> --supersedes <id> ...`.
   Harness notes: the copy needs >=4 parent dirs and the `*prompt*.md` files beside it.
2b. MKWLIB parked since 04:26Z as INSTRUMENT_FAIL, but the cause is budget: research_spent 211.66M of research_cap 212.5M,
   so S629L armed with 1.7M and its mission hit the cost breaker (5.02M of 5.1M). An unpark ruling alone would re-arm on
   ~0.84M. Raising the cap is Owner economic authority (addendum forbids it here). Owner question pending.
3. R3 WSR (measured 19:35Z from /tmp/pa_now.json): the 20/47 repeats are whole-history; their top families
   (wsr_game_code_toolchain 6, wsr_ogws_donor_link 4) are already in WSR `retired`. Recent 20: repeats spread, max 2 per
   family; 1 CERT (Wilson 0.009-0.236), 55.8M not-science (3 instrument fails + 6 judge non-AGREE). Live intervention =
   Owner ruling c2bd410c (11-29, mid-size 256 B-4 KB functions), not yet judged. Disposition: no change now; if the next
   5 WSR gens after c2bd410c give 0 CERT and 0 MATCH, put parking WSR to the Owner. Research cap 1.0125B (f52eeb3b), spent 249M.
   R3 remainder: R4 metrics into `autopilot.py status`; R5 canary + UKDL + D7.

**Do not re-derive.** MKW per-gen classes are unreliable (3/10 vs lever_history). The 46/80 lane report and the 36.8% figure
are withdrawn. Daily ledger was at 99.6% at 16:28Z. Laptop free RAM was 1.1 GB / 32 GB at ~18:01 local (other sessions).

**2026-12-01 ~11:55Z (pane b3dccdb2).** Owner "y, y subele a todos +300M a todos los lanes":
- Every lane's research_cap +300M (state.json under the lock, backup state.json.bak-b3dc-all300-20261201T114430Z, 8 owner_rule
  ledger rows). New caps: FIFA 3,062.5M; FIFATC 512.5M; KSR 1,512.5M; MKW 1,762.5M; MKWLIB 912.5M; TENNIS 862.5M; WIIPARTY 612.5M;
  WSR 1,312.5M (WSR stays STOPPED under ruling 78aeeeba). TOTAL_CAP unchanged at 11.3B with 8,381.7M booked: about 2.9B of total
  headroom against about 7.8B of summed lane headroom, so TOTAL_CAP binds first.
- FIFA (m-9aa8e4a20e1a, ~5.5 h) and FIFATC (m-8cd949bf866d, ~11.5 h) were BLOCKED on host prompts that rm an untracked symlink
  inside their own worktree. Owner-approved rulings 8d6255d9 / 92265765 were delivered at 11:53Z; both missions are RUNNING, iteration 2.
**2026-12-01 ~13:30Z (pane b3dccdb2), all levers of BOTTLENECKS-20261201.md done.** Live autopilot md5 672717e930a3: TOTAL_CAP
16.3B (deployed 12:55Z, backup ~/backups/cap163-20261201T125515Z) and DAY_CAP 2.5B plus auto-ruling read-only filters (deployed
13:27Z, backup ~/backups/ap2-day25-filters-20261201T132714Z). Both passed AUTOPILOT_GATE_PASS with 268/268 mutants killed. At
13:27Z: 8,412.5M booked, 476.6M today; an ask of 1.5B is admitted. Disk: 43G -> 294G free (log
/home/kobii/scratch/cleanup-b3dc-20261201T125650Z.log). carve.py has an overlap guard (CARVE_GATE_PASS). 23 foreign processes
reniced. The MKW +9,346 are asm bridges (memory project_ascension_asm_bridges_inflate_match).

**2026-12-03 ~12:21Z WMOS live (pane 454a8d6d).** REGISTERED 12:09:48Z (lanes.json 9 lanes). Tick 12:10:30Z: S0O judged INCONCLUSIVE
(188,904 tok), lever designer -> wmos_d1_perreport_capture (PER_REPORT_CAPTURE, 1,618,231 tok), evo RESEARCH, S1042O armed 12:19:36Z
m-cfb13d556611 (9.3M), RUNNING 12:21:00Z (wmos 9192e9b, 5 phases; P5 = Owner boot run-card, a future human gate). G1 uptake: FIFA S1040F
(label BEHAVIOUR_EQUAL_TESTED, separate from matching), WSR S1041R (diffexec hypothesis frozen, controls, KWB gate 8ffa01da
PHASE4_MAY_SCALE). KSR S1039K still on 609f7294 (armed before G1 rulings, delivered 11:40Z) -> check its NEXT plan picks G1.
Ticks: 11:45->~12:09:47 (~25 min, WSR judge ~10 min); 12:10 tick carried judge+design+plan ~10 min serial: tick length = serial
in-tick LLM calls, not cron. FIFA canary: no log line yet. KWB D2 linkfix: still none (d2b1166a: 0/27 = D2 base break).
NEXT: KSR next plan under G1; FIFA canary; tick length once WMOS bootstrap costs are gone; D2 linkfix.
13:49Z: WMOS S1047O judge AGREE; S1049O COMPLETED H-TAP SUPPORTED (60 held-out, controls green), METHOD_PLATEAU -> Owner question
PRODUCT_SCOPE (tap-ring readout route). Owner 'y' -> ruling 4b0122b7 (offline design only, no boot until route + gate pass, read-only,
no certification claimed). KSR S1048K takes G1 only as P4 count (986f6a44); main work still WSR-sourced.
15:30Z G1 equiv-C measured: WSR S1041R executor SUPPORTED (32/40, faults 0.909) but funnel 61 -> 5 compiled -> 0 EQUAL (m2c
output does not compile); FIFA S1040F H-EQ refuted, 0 rows, mission BLOCKED ~55 min ('progress fingerprint moved').
~15:45Z Owner CORRECTION: freedom = LANGUAGE; C must be matching + modifiable; non-matching C is not a deliverable. Rulings
superseding the G1 set: KSR 4e90d855, FIFA 9b57ac80, FIFATC 4b28d48d, MKW 4348e3c9, MKWLIB 35304e46, TENNIS 6bb42a51,
WIIPARTY 7874793a, WSR 2dfcdd93. Autonomy m-55949ccc74a8 HALTED (24 h lifetime, phases 1-4 of 8 done, head 94526872): D8
recorded in autonomy/MISSION.md, not delivered. NEXT: Owner on re-arming autonomy (phases 5-8); FIFA BLOCKED; verify
next plans drop equiv-C tiers and start the language pilot.
~16:00Z Owner 'si': autonomy RE-ARMED as m-3f5bf8f0cb97 (clone ~/missions/ascension-autonomy @94526872, ralph, auto, 12 cyc/24 h,
budget 480M + 3x40M via mission_topup budget; gsd_mission authority refused for lack of --owner-turn but authority_tokens
already 480M). Armed --no-launch + hold, 8 directives (D0 re-arm note, D1-D4/D6/D7 copied verbatim, D8), hold released 16:00Z,
LAUNCHING 16:00:50Z. FIFA m-39f983f320cb unblocked by ruling 9b57ac80 (AP-9b57ac80), RUNNING. FIFATC m-30def1fb5c85 launch
held behind_dirty since ~15:36Z: 4 tracked dirty files in ~/missions/fifa11-tc (evidence/f53/drafts.jsonl, f79/pool_count_f79.json,
f79/pool_floor_f79.md, f84/mutant_rc.json; 111+/6-). Owner question: stash under autopilot.lock?
~17:16Z Owner 'y': stashed under autopilot.lock (dirty set re-checked equal first) as stash@{0} "fifatc-ff-454a-20261203T170603Z";
backup ~/backups/fifatc-ff-454a-20261203T170603Z (tracked.patch, files/, md5.txt, head.txt). Product fast-forwarded to 27e89138,
0 tracked dirty; m-30def1fb5c85 RUNNING epoch 3. Autonomy m-3f5bf8f0cb97 RUNNING, phase 5 (05-03 done, a962cf6c). FIFA S1063F
settled 17:16Z (8.99M spent). Open: lanes' next plans drop equiv-C + language pilot; KWB D2 linkfix; commit these notes.
**2026-12-03 ~19:30Z /ultra milestone A armed (pane 454a8d6d).** Owner approved the 65-section "Autonomous Computational
Discovery" directive via /ultra Q1-Q6.
- Plan: vault/programs/ascension/discovery/PLAN-milestone-A.md (sha256 ea2c2ddc..., includes 14 audit fixes), copied by scp to
  GEX44 ~/missions/inbox/.
- Autonomy m-3f5bf8f0cb97:
  - authority 480M -> 830M, topups 3 -> 5, ceiling 1,030M (mission_topup budget);
  - D9 directive recorded (no-wake);
  - Q6-D4SWAP decision woke it from BLOCKED (OWNER_BOUNDARY: swap of candidate autopilot 449b81d6) and made reversible D4
    swaps a standing no-Owner-go rule.
- BUG gsd_mission.deliver_decision (tools/gsd_mission.py:1871-1874) silently dropped D0-D8.
  - Cause: they were stored as "DECISION ..." directive strings, but rec["decisions"] was empty, and the rebuild only re-emits
    lines found in rec["decisions"].
  - Repaired by re-recording D0-D8 with `decide --no-wake` (decisions now Q6-D4SWAP, D0-D4, D6-D8).
  - The code bug is still open.
- Wall clock: no extension command exists. Budget halts renew automatically up to MAX_RENEWALS=3 and carry the directives,
  giving about 96 h.
- MKWLIB and TENNIS evidence stashed 19:18Z (SHA-256 backups ~/backups/*-evstash-454a-20261203T191849Z).
- Disk 32G free (99%).
- NEXT: observe the worker commit the plan file and Phases 9-13 into its ROADMAP (proves D9 was received).
