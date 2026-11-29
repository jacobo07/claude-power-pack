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
