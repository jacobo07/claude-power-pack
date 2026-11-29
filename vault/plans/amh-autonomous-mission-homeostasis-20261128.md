# Autonomous Mission Homeostasis (AMH) — plan, 2026-11-28

Status: PROPOSED, waiting for Owner approval. The same plan was presented inline in the session.
Mode: EXECUTION for R1 (it extends existing owners). No ULTRA-PLAN: R1 makes no foundational decision.

## R0 Reality scan (laptop only, measured 2026-11-28 21:00-21:40Z)

| Fact | Evidence (command) |
|---|---|
| 677 mission records: 468 HALTED, 160 COMPLETED, 19 RUNNING, 14 PREPARED, 8 ORPHANED, 6 BLOCKED, 2 LAUNCHING | `gsd_mission.py status` (took 90 s) |
| None of the 19 RUNNING has a live worker. Every one is DEAD, UNKNOWN or BLOCKED, and almost all carry an Owner hold or an authority/age boundary | same |
| The sweep's mission stage hits its 600 s limit 5-19 times a day, every day since 2026-11-21. The topup stage hits its 120 s limit just as often | `gsd-long-run-sweep.log`, 545 `SWEEP_STAGE_TIMEOUT` rows |
| Last pass: 21:06 to 21:25Z. All three stages were killed (mission 630 s, topup 160 s, v2 311 s). The 5-minute supervisor in fact runs about once every 20 min, and the pass is cut off before it finishes | `gsd-sweep-heartbeat.json` |
| ROOT CAUSE (measured): `gsd_long_run.ledger_events(mid)` re-reads and re-parses the whole 16.3 MB ledger on every call (1.51 s). `mission_autoresume.autoresume_pass` calls it once per HALTED mission, before its age filter: 335 x 1.51 s = 507 s per pass, from that loop alone. `_supervise_core` and its helpers make the same kind of call (`gsd_mission.py:2394,2895,3691,6038,6927`), as do `provider_breaker`, `mission_remedies`, `mission_supersede` and `continuation_transport` | python timing one-liner, 2026-11-28 |
| The code comment at `gsd_mission.py:9253` says "~1 MB on this host". The ledger has grown 16x since that comment was written | file size |
| `history_gaps` rebuilds `set(seen)` on every loop iteration and scans the full ledger once per mission: 62 of the 87 s `status` takes | cProfile of `status` |
| `_scan()` costs 12 s (677 records) and runs several times per pass (supervise, autoresume, packet states) | timing |
| Autoresume (the existing owner that renews technical-limit stops) has made only 5 decisions since 2026-11-12 | ledger grep |
| HALTED census: about 40 halts are `iterations N >= max N` and about 60 are `older than N h`. These technical/age caps are exactly the class autoresume is meant to judge | record census |
| No notification channel is configured on the laptop: the topup sweep logs `no channel configured` every pass | sweep log |
| m-ce2bacd4cbb0's topup refusal ("3 commits, 0 non-bookkeeping paths") is CORRECT: planning-only commits do not buy capital | sweep log |
| NOT yet verified: GEX44 code/config divergence, GEX44 mission plane, Telegram on GEX44 | not run |

## Diagnosis

The most expensive, reproducible, avoidable stall today does not belong to any one mission. It is the
supervisor itself. Every recovery path (relay, breaker recovery, autoresume, top-up, chain ticks) runs
inside a pass that is cut off 5-19 times a day and in practice runs about every 20 min. The cause is an
O(missions x ledger) read pattern that a 16x larger ledger turned from milliseconds into minutes. This
gates Workstreams A, B, C and H: no cause-specific recovery helps if the pass that would apply it never
gets to it.

## R1 First value: an O(new bytes) ledger read (EXECUTION mode)

Owner: `tools/gsd_long_run.py::ledger_events`. This adds no new subsystem and no new cache layer.

1. Keep an in-process, append-aware index in `ledger_events`, keyed by (path, file identity). When the
   file has only grown, parse only the appended complete lines. When it shrank or its identity changed,
   parse it all again. A partial last line is never consumed. Filtered calls are served from a per-id
   index, and callers get fresh list objects. Kill switch: `CPP_LEDGER_INDEX=off`.
2. `history_gaps`: build the set once, and index the events per mission in `status`.
3. `autoresume_pass`: read the ledger once per pass. This falls out of 1, so no code change is needed
   if 1 alone measures enough.
4. Tests (new `tools/test_ledger_index.py`, V-LEDGER-*): equality with the full re-parse after appends,
   after a partial line, after truncation and rotation, after a concurrent writer and after a BOM; filtered
   and unfiltered parity; mutation drills (dropping the tail parse, consuming a partial line) must go red.
   Neighbouring gates: `test_gsd_mission.py`, `test_mission_autoresume.py`, `test_gsd_long_run.py`,
   `test_gsd_sweep_pass.py`, `test_mission_continuity.py`.
5. Replay: a fenced `_supervise_core` pass plus `autoresume_pass` against a COPY of the state dir, with
   `claude_exe` and `_spawn_detached` fenced off, measured before and after.
6. Live canary: the next real sweep passes. Gate: heartbeat stages are not `timed_out` and the mission
   stage is under 120 s for 6 consecutive passes. Pass interval measured before and after from the heartbeat.
7. Rollback: `CPP_LEDGER_INDEX=off` (env, read per call), or revert the single commit.

Expected effect, a PREDICTION to be measured: 507 s goes to under 5 s for autoresume, and the mission
stage drops from more than 600 s to under 60 s.

## R1 RESULT (Owner approved 2026-11-28: "R1 + R2-R6 ceiling")

| Measure | Before | After | Source |
|---|---|---|---|
| autoresume_pass, same 335 ledger calls, same decisions | 316.9 s | 22.5 s | fenced replay on a state copy, `CPP_LEDGER_INDEX` off/on |
| topup dry run, 40 policies | 92.3 s (114 git calls) | 2.7 s (git for 1) | cProfile; parity 40/40 identical verdicts |
| live sweep mission stage | 630 s killed (21:06Z pass) | 86.3 / 69.2 / 88.5 / 42.3 s | heartbeat, passes 03:31-03:46Z |
| live sweep topup stage | 160 s killed | 82.7 s, then 3.1 / 2.8 s after the topup fix | heartbeat |
| live sweep v2 stage | 311 s killed | 0.7-1.1 s | heartbeat |
| whole pass | 19 min, every stage killed | 46 s - 2 min 50 s | heartbeat |

Commits: cf4a7c1a8 (ledger index + V-LEDGER gate, 3/3 mutants), 6fd73893b (status/history_gaps),
5b34f32f7 (two gates stop reading the host RAM floor), 6bc99a792 (topup prejudge + V-TOPUP-PREJUDGE),
6b891214f (UKDL: four traps). Not pushed.

Found on the way: test_gsd_epoch / test_mission_recovery went red whenever host free RAM < 3000 MB (instrument
defect, fixed in 5b34f32f7). The PP checkout is the live install: edits ran in the sweep before their gates
(UKDL T-PP-CHECKOUT-IS-THE-LIVE-INSTALL-001). These fixes are laptop-only: GEX44 PP envs are divergent forks
(memory feedback_laptop_remedy_not_on_gex44) -> R6 must port and re-measure there.

Still open, sized for R4: record scan 12 s per call (677 records, several calls per pass); steward R3 glob
45 s per pass (`mission_steward._r3` -> `effective_workdir` -> `find_transcript`).

R1 LIVE CANARY: PASSED. 6 consecutive sweep passes 03:31-03:57Z, one every 5 min, zero timeouts; mission
42-88 s, topup 2.5-3.1 s, v2 < 1.2 s (heartbeat; monitor output kept in the session).

## R2 FINDINGS (2026-11-29)

- Laptop census since 2026-11-10 (autoresume shipped): 8 HALTED transitions, 5 `mission_halted`. 2 iteration-cap
  halts: 1 renewed automatically (restart after 422 s), 1 refused under the pre-11-13 rule (correct then). 3 wall
  halts: refused (Owner ceiling, correct). On the laptop the technical-limit class already recovers. The live
  mission plane is GEX44.
- GEX44 (read-only probe): sweep healthy (passes ~5 min apart, 0 stage timeouts, 25.8 MB ledger parses in 0.26 s).
  865 records: 473 COMPLETED, 370 HALTED, 18 RUNNING, 4 BLOCKED. Most live ones sit on real Owner boundaries.
- AVOIDABLE STALL 1 (fixed in code, laptop): m-abd9f675b982 (capy-rebuild) waited 100.6 h on `requires
  not_before "00:35"`, a bare clock time judged UNKNOWN on every pass, with 4/30 cycles and 107M authority left.
  Fix: a bare clock time resolves to set time + 24 h (the latest instant it can mean, never early; no anchor =
  UNKNOWN as before); `requires --not-before` refuses a non-instant at write; new rows carry `set_at`.
  Gates V-RES-BARE-CLOCK-* and V-RES-NOT-BEFORE-REFUSED-AT-WRITE (22/22; anchor-ignored mutant red).
  NOT deployed to GEX44: its gsd_mission.py is divergent AND has another writer's uncommitted edits;
  mission_resources.py is identical there. Deploy = Owner decision.
- AVOIDABLE STALL 2/3 (not yet diagnosed): m-2c1103c976ba (118 h) and m-78d180eaf975 (196 h) parked as
  "recovery owner boundary: same unit closed twice and GSD still lists it". A machinery inconsistency classified
  as an Owner boundary; `incident_notify_failed` on both, so nobody was told for 5-8 days (R5).

## R2 DEPLOY + LIVE RESULT (Owner approved "Deploy + let it resume", 2026-11-29)

- Laptop commit 139ee752e. GEX44 commit 79fd75220 (parent f93a1aa67, private index, CAS), plus the same hunks on
  the live working tree. The other writer's 782 uncommitted lines in GEX44 tools/gsd_mission.py are untouched;
  backup at gex44:/tmp/amh-r2-backup-f93a1aa67. Smoke A (HEAD + R2) and smoke B (live tree copy + R2): 22/22.
- PRODUCTION REALITY: m-abd9f675b982 (capy-rebuild), parked 100.6 h on the bare clock, recovered on the first
  sweep after deploy with no manual act. 12:39:44Z RESOURCE_AVAILABLE -> launched -> 12:39:45Z worker_acked
  (worker 85d5384d), progress fingerprint moved, 12:40Z commit 5cbbac2d "epoch-27 STATE: checkpoint, only Owner
  human checks pending". waited_s 400124 credited (the wall clock was not charged for the wait). The false clock
  had hidden for 100 h that the mission's real next step was an Owner check.
- host-interop m-2c1103c976ba: NOT resumed. Wall authority 9.61 h, age 128 h (a cost hold is not counted as
  waiting), so a release would halt it on the Owner's time ceiling. The Owner chose "extend 3 h, verify-only" in
  an AskUserQuestion answer, but verify_owner_turn (invariant I2) only accepts a TYPED Owner message, and the
  mission lives on GEX44, so the act needs a portable receipt (GEX44 tools/authority_receipt.py, mission-capital
  W4; not present in the laptop tree; estate key present on the laptop). Pending: an Owner-typed message.
- Pre-existing red gates found (not caused by AMH; red at 38df0653b): test_gsd_mission_sleep
  (V-SLEEP-WAKES-AND-CLEARS, auth_expired fixture), test_halt_continues (NoneType out_path).
  test_s6_blockers V-S6-DRILL-M-NONDETERMINISTIC: red once on the R2 working tree under heavy concurrent load,
  then 72/72 at clean HEAD (797 s) AND 72/72 on the committed R2 tree 139ee752e (825 s). Flake, not R2: the mutant
  stamps time.time_ns() and survives when two passes share a clock tick. Debt: the drill can say "caught" or
  "missed" depending on host speed (an instrument that can fail to say no).

## AMH-V1 host-interop resume (Owner "y" 2026-11-29T13:24Z, session c7d5b0fc)

- Receipt 0687a06b (+30 h) applied: max_hours 9.61 -> 39.61. NOT enough: budget_exhausted counts
  now - created_at - waited_s, and a COST hold is not a WAIT_HOLD_KIND, so 127.7 h of hold counted as run time
  (age 128.89 h, run ~1.2 h). Owner approved +125 h; receipt a167ace5 applied: max_hours 164.61 (~35 h real).
  Debt (R2 scope): cost-hold time charged as execution time.
- Decision AMH-V1 recorded (verify phase 02 only; commit `verify(phase-02):` or VERIFICATION.md; no phase 03).
- First release (13:26Z) re-parked in 2 min: relay -> amr_advance -> "same unit closed twice" boundary, which never
  read decisions; retarget refuses packet missions. No supported command could launch. FIXED: laptop a20e604c6,
  GEX44 d5e1d26a5 (private index + CAS on 79fd75220; live tree patched; the other writer's 1152 diff lines
  byte-identical; backup gex44:/tmp/amh-v1-backup-79fd75220). An Owner decision newer than the unit's last compile
  crosses the boundary once; the next close parks again (= the re-hold). Gates V-AMR-OWNER-DECISION-CROSSES-
  BOUNDARY-ONCE / OLD-DECISION-DOES-NOT-CROSS / USED-DECISION-PARKS-NEXT-CLOSE; laptop 72/72 + 248/248, smoke on
  GEX44 live tree + patch 72/72.
- Second release 14:32Z: 14:34:17Z recovery_unit_leased "(Owner decision AMH-V1 crosses the closed-twice boundary
  once)", 14:34:20Z worker_acked epoch 4 worker 3652f9a6, envelope 1.54M/2M. Decision present in the card
  directives AND the note. Debt: launch_worker renders pending_decision under "Predecessor's note (a claim to
  verify, not a fact)" -- wrong framing for a binding Owner decision.
- RESULT: host-interop d95fa553 `verify(phase-02): gaps_found` (02-VERIFICATION-AMH-V1.md; test_host_installer
  817 PASS / 5 FAIL on GEX44). SC1 holds. SC2 red: ccr-page rejected on node 18.19.1 < 22.6 (V-HI-SKILLS-VALID,
  V-HI-PS1:check-clean). SC3 red: 3 known Windows-plane gates (V-HI-ATOMIC:restored, V-HI-PS1-PASSTHROUGH no
  powershell, V-HI-LIVE-RUNS mutant). SC4 partial (D2 run A: listed OBSERVED, use UNVERIFIED). Packet SCs == ROADMAP
  SCs; the real mismatch is GSD verification `stale` (files changed by phases 3-4).
- Re-hold: the closed-twice re-park did NOT fire (gaps_found closes no receipt). The epoch-4 worker ended on a
  question; decision recovery answered it RESOLVE_BY_DEFAULT and launched epoch 5 (4d88059a) at 15:00:18Z. Hand hold
  `--stop` at 15:00:35Z stopped it (pid gone, no commit). Debt: an Owner "stop after X" decision is overridden by
  RESOLVE_BY_DEFAULT; the verify-only scope survived only because the hold landed 17 s later.
- Owner chose (b) over (a) record-complete-with-partial. Laptop re-run at d95fa5537 (fetched to pp-host-interop
  refs/remotes/gex44-hi/head, detached worktree in the session scratchpad; laptop checkout untouched). The full
  suite takes hours on the laptop (42 PASS in 10 min), so `--only` the 5 GEX44 reds. SC3 GREEN on the laptop:
  V-HI-ATOMIC 3/3, V-HI-PS1-PASSTHROUGH 8/8, V-HI-LIVE-RUNS incl. mutant-claude-on-path all PASS; V-HI-PS1
  check-clean PASS. => the SC3 reds + PS1 are GEX44-plane (no powershell), not defects.
- SC2 still RED on the laptop, other cause: `REJECTED hooks: node is not resolvable on PATH`. The gate runs the CLI
  under kit.sanitized_path(); modules/host_interop/hooks.py:100 resolves node with shutil.which only, while
  ccr_codex.py honours HI_NODE_BIN (the kit sets it to the runner's node >= 22.6). GEX44 keeps /usr/bin/node 18 on
  the sanitised PATH -> ccr-page rejected; the laptop has no node there -> hooks rejected. Same gate, red on both
  planes, from a gate/projector inconsistency, not an install defect. Candidate fix (host-interop repo, Owner's
  call): hooks.py honours HI_NODE_BIN like ccr_codex. SC4 unchanged (partial, D2).
- Owner chose (1) fix + recheck. host-interop eab495cfc (laptop scratch worktree, detached on d95fa5537):
  hooks._node_bin() = HI_NODE_BIN first (a set pin that is not a file -> None), else PATH; used by _plan_hooks and
  host_facts.node_ok. Gate change: V-HI-HK-SAFETY arm (c) clears the pin (it went red on the fix: the kit pins
  node, so "no node" was no longer no node); new arm c-pinned + mutant ignores-pinned-node. Laptop: HK-SAFETY 17/17,
  SKILLS-VALID 10/10. Other non-live HK gates are red on the laptop (OSError symlink privilege / not a Win32 app /
  NODUP byte identity); control run on the unpatched tree pending, plus the same set on GEX44 with the patch.
- Closed. Laptop control: the same 17 HK fail names on the unpatched and patched trees (Windows plane, not the fix).
  GEX44 with the patch: SKILLS-VALID + 13 non-live HK gates 272 PASS / 1 FAIL (ccr-page node 18, GEX44 plane).
  host-interop commits on GEX44 feature/host-interop: 2ac5d126 (fix, port of eab495cfc), 48c03050 (digest refresh),
  1a1fb674 (phase 2 passed). GSD counts a phase complete ONLY at `status: passed` (isPhaseComplete); `partial` is
  not a verifier status, and #4155 also requires every phase PLAN/SUMMARY in covered_files. So "complete with SC4
  partial" is recorded the GSD way: passed + overrides_applied 1 (SC4, Owner D2-EXEC). Measured after:
  isPhaseComplete complete=true; the sweep's _supervise_gsd_status "2/7 phases complete", phase 02 no longer next.
  Mission m-2c1103c976ba stays HELD (verify-only scope done); phases 3-7 need an Owner release.

## AMH O3 experiment-admission m-78d180eaf975 (2026-11-29, session 248f416f)

- The "wrong tree" diagnosis (f81897b8) was FALSE. Clone root and worktree are both at 90ab827f, and GSD answers
  1/11 on both (read-only `lr.gsd_status` on each, GEX44).
- Real cause: `mission_recovery.gsd_unit` reads STATE.md `current_phase: 7` (frontmatter written 2026-10-17)
  before GSD. The epoch-4 worker checked Phase 7 in ROADMAP (90ab827f) and closed its receipt. The next compile
  handed Phase 7 back, and the closed-twice guard parked it with the false text "GSD still lists it" (GSD's next
  is Phase 1, discuss). Underneath that, STATE records 9/11 sealed with hashes (P1 7e078b18, P2 2456d47e,
  P3 9ba25b57, P4 bfc39d02, ...), while ROADMAP checks only Phase 7 and no phase dir but 07 has ever existed in
  any ref.
- Fix: laptop 8024f2c07. When current_phase is checked and STATE/ROADMAP agree, GSD's next open phase answers.
  When they disagree, the unit carries `stale_state` and amr_compile refuses with that cause.
  test_recovery_stale_state 9/9 (2 drills caught); recovery 72/72, autoresolve 10/10, continuity 38/38. On the real
  GEX44 tree, the patched module from /tmp gives stale_state {7, roadmap 1, state 9, total 11}, and the live one
  gives phase-07. NOT deployed: GEX44 mission_recovery.py is byte-identical to the pre-fix laptop one (b60c813c)
  and clean, while gsd_mission.py there carries another writer's edits.
- Mission stays parked (Owner, f81897b8: diagnose-only). What unblocks it is a project act, not machinery:
  reconcile ROADMAP/STATE (check P1-6, 8-10 against their seal commits) or close the mission. Owner decision.
- Owner chose "Deploy + reconcile roadmap". GEX44 PP fdf0b7e15: private index + CAS on d5e1d26a5, live tree patched
  (+5/-0 lines in gsd_mission.py, the other writer's +713/-69 unchanged), backup /tmp/amh-o3-backup-d5e1d26a5.
  Smoke A (HEAD+patch) and B (live+patch) both pass: stale 9/9, recovery 72/72, continuity 38/38, autoresolve 11/11.
  Reconcile fdf8dc35 (experiment-admission worktree): checked P1-4, P6, P8-10 (each seal is an ancestor of
  90ab827f). P5 stays OPEN: TB seal 9a79077 is in neither the laptop TB repo, any GEX44 repo nor the tb-m2-stage
  bundles; ~/missions/tb-m2 is gone. STATE current_phase 5, completed 9 = ROADMAP 9/11. Live selector: phase-05,
  no stale flag.
- STILL INCONSISTENT: GSD's own count stays 1/11 (next Phase 1, discuss). GSD counts a phase complete from its
  phase dir (PLAN/SUMMARY/VERIFICATION), not from ROADMAP checkboxes, and the 8 sealed phases never had one. Once
  released, the AMR packet would say Phase 5 and the GSD relay check Phase 1. The mission stays held (cost hold).
  Making GSD agree would mean writing phase artifacts after the fact, or closing the mission: an Owner decision.
- Debts closed on the laptop, 6d99bd770 (Owner approved all three). (1) An Owner decision renders under its own
  binding heading, not "Predecessor's note". (2) An Owner override buys ONE worker (override_epoch). After it, the
  relay, replace and decision-recovery paths all park at the boundary. (3) Cost-hold time is credited to waited_s
  when the hold ends and counts as waiting while it stands; kill switch CPP_COST_HOLD_WAITS=off.
  test_amh_debts 13/13; test_gsd_mission 248/248; recovery 72/72 (the F4 fixture moved its run time before the
  hold). NOT on GEX44: it needs a port like fdf0b7e15 (Owner decision).
- Obligation 2 closed (723008669). Both pre-existing reds were host readings, not defects.
  test_halt_continues: REFUSE_LOW_MEMORY at 1337.8 MB free (floor 1500) left owner=None; 27/0 with
  CPP_RESOURCE_ADMISSION=off. test_gsd_mission_sleep: BAMR account admission refused the READY pass; 6/6 with
  CPP_MISSION_ACCOUNT_ADMISSION=off (isolated by toggling each admission alone).

## R5 finding (2026-11-29)

- No notification channel is operational on either host. notify() (tools/mission_topup.py:212) needs
  TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID, else a Windows toast. GEX44: no TELEGRAM_* in ~/.bashrc, ~/.profile,
  environment.d, settings.json, /etc/environment, the systemd user env, any *.env under ~, or the running sweep's
  /proc environ; no toast on Linux -> every incident is `incident_notify_failed: no channel configured`. Laptop:
  TELEGRAM_* unset in the process env. Making one operational is an Owner act (a bot token and chat id are
  credentials and a channel to a person: human-facing-external-effects).
- OWNER RULING 2026-11-29 ("no channel"): R5 closes as DECLARED-NONE. No channel is operational on either host
  and none is to be configured. Consequence, stated so nobody reads silence as health: an incident, Owner
  boundary or economic hold surfaces ONLY in `gsd_mission.py status` / OWNER_QUEUE.pending.json, and is seen
  when someone looks. `incident_notify_failed: no channel configured` is the expected row, not a fault to fix.

## R2+ (each gated on R1's measured value; no autonomous spend past R1 without verified value)

- R2 Technical limits vs Owner authority: replay the ~100 iteration and age halts through autoresume's
  `decide`, now that it runs. Classify each (technical renewable / Owner cap / no work). Fix
  misclassifications in autoresume, not in a new owner. Gates 2-4.
- R3 Event path: material events (authority_set, topup grant, provider_cleared) trigger one targeted
  supervise of that mission. The sweep stays as the fallback. Gates 5-6.
- R4 Sweep cardinality: terminal records leave the hot set (R1 rows for 16 HALTED missions repeat on
  every pass). This needs the archive/index rule, not deletion. Gate 8.
- R5 Notifications: verify a channel end to end, or declare that none is operational (the laptop has
  none today). Gate 15.
- R6 GEX44 reality scan plus divergence, scorecard (productive availability from heartbeat and ledger),
  UKDL/baseline promotion, fresh-agent test. Gates 0, 16, 21-25.

## Budget (proposal; this prompt grants nothing)

| Phase | Ceiling (processed) |
|---|---|
| R0 scan | spent in this session (interactive) |
| R1 ledger index + replay + canary | 4M |
| R2 technical-limit replay/fixes | 8M |
| R3 event path | 8M |
| R4 cardinality | 6M |
| R5 notifications | 3M |
| R6 GEX44 + scorecard + promotion + closeout reserve | 8M |
| Total | 37M (below the 50M proposed in the prompt; R0 already done, R1 smaller than proposed) |

Zero paid API. Zero fresh-model reconstruction. The /cpp-gsd-long mission is armed for R2-R6, with 12
cycles / 24 h and authority from `mission_topup.py suggest`, only after R1 shows its measured value.
R1 runs inline in this session: it is a bounded, single-owner fix, and it must land before a long-run
mission is armed, because a long-run mission depends on the very supervisor R1 repairs.

## Rollback / commits

One micro-commit per step (index, tests, history_gaps). Pathspec commits of owned paths only. The
working tree has about 60 unrelated dirty paths from other writers: never stage them. No push without
Owner authorization.
