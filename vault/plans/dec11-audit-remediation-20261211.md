# Dec-11 autopilot audit remediation: Wave 0 reality + plan (APPROVED 4B, mission m-37765b0c4621 RUNNING)

APPROVED: Owner 2026-12-11T14:24:50Z, verbatim "all rec, y apruebo el plan con 4B en GEX44".
Applied by pane 82e41375, all on GEX44:
- WSR is STOPPED (state.json backup, owner_rule ledger row).
- FIFA m-24ef06a36741 authority 5.5M -> 8.5M (Owner-turn receipt).
- STORAGE_ENFORCE_ON is set in both autopilot homes. It was gated by the new tests/test_storage_enforce.py
  (7 cases, 2 mutants red); before that, nothing tested the ENFORCE path.
- Mission repo ~/missions/ascension-runtime was created (baseline 2e0b0d8). The DEC11 mission m-37765b0c4621 was armed
  (12 cycles, 24 h, authority 4,000M). Stale record m-6c04410a4ebc is held: its launch was refused because its
  add-dirs are untrusted.
- Live finding sent as a directive: evolve.py imports MethodGraph from the mutable ~/missions/recon-general, which was
  re-cloned at 14:13Z; FIFA and TENNIS died 3x with ModuleNotFoundError between 13:32Z and 13:52Z.

Pane 82e41375 (laptop, PP repo, branch feature/knowledge-acquisition, HEAD 5ea0056d1). Probe 2026-12-11T14:10Z,
read-only, GEX44. Source directive: Owner paste of 2026-12-11 ("GSD X RECONSTRUCTION FACTORY ... Everything must compound").
Status: nothing on GEX44 was changed by this plan.

## Wave 0 reality (OBSERVED unless marked)

- Host: load 38-47, 71% nice CPU, md2 82% util; RAM 47G available; disk 213G free (88% used), inodes 31% used.
  Storage governor is SHADOW: ledger rows `storage_low WOULD_REFUSE` at 22.56G/1.3% (12-10 21:28Z) and 23.64G/1.36%
  (12-11 02:13Z) did not refuse anything. 278 open-deleted fds.
- Deployed identities (deploy dirs are NOT git repos; identity = md5 only):
  main autopilot.py 3ca7543e (mtime 12-11 06:20 local), evolve.py 3927e13c;
  REOS autopilot.py 325c1350 (12-11 12:07 local = merge), evolve.py 3927e13c (byte-identical to main).
  GEX44 PP tools HEAD 00c6e433d.
- Lanes (state.json vs mission record):
  - FIFA: lane PARKED/UNDETERMINED_PARK; S1664F m-24ef06a36741 HALTED CAPITAL_EXHAUSTED (905,742 of 5.5M left).
    Prior m-cf67d72edd11 (released today) COMPLETED: S1658F 8 certs, residue 1:0027A5C0 needs PRODUCT_SCOPE.
  - WSR: lane says RUNNING; mission m-cab95fe1076a holds `{worker_stopped_at 02:48Z, stop: pid gone}` = the
    `_stop_for_wait` race signature, 3rd instance (KSR, FIFA, WSR). 0 WSR processes. 3.1h watchdog_idle. RUNNING is false.
  - KSR: RUNNING, wait LIMITS_REOPEN_SCIENCE, 19 attempts, last_result RULING_NOT_DELIVERED.
  - TENNIS: lane WAITING/UNDETERMINED_PARK, mission RUNNING no hold.
  - REOS: lane PARKED/UNDETERMINED_PARK last_progress INSTRUMENT_FAIL, mission m-825f004742cb RUNNING no hold.
  - FIFATC/MKWLIB/WMOS WAITING (typed waits), MKW/WIIPARTY RUNNING.
- WSR authority contradiction (CONFIRMED mechanism, intent UNKNOWN):
  1. Ruling 47a5c47c (Owner 12-08, 'WSR no, pero TENNIS sí') says "WSR stays STOPPED" but is filed with lane=TENNIS,
     so it was never bound to WSR.
  2. 12-10 11:25Z: re-delivery of c2e0a130 (full text of the 12-03 G1 clarification, re-issued because the stored copy
     was cut at 1,000 chars) produced `owner_answer was=STOPPED` -> WSR resumed. A content clarification unstopped a lane.
  3. Since then WSR armed S1607R/S1609R/S1612R/S1639R/S1642R, ~32M ledger tokens, 0 certs; population under ruling
     78aeeeba is 11 fns vs floor 100 (exhausted); park_cause OWNER_EXHAUSTED.
  4. The 12-08 travel delegation ('todas las misiones y lanes trabajando') and today's '+900M a cada lane' may cover WSR:
     Owner decision.
- Ruling re-issue loop: answers.jsonl 193 rows, 102 distinct (lane, prefix). The travel delegation was re-issued 18x for
  KSR/MKWLIB/FIFATC, 15x MKW, 6x TENNIS (~every 3.25 h); a KSR auto-ruling 19x.
- REOS confidentiality red: `test_lt_confidentiality.py` hits are in UNTRACKED `.claude/worktrees/*` of
  ~/missions/reos-wx32 (30 worktrees s91r..s161r). Exposure UNKNOWN (paths only were read).
- Export: generations.csv FIFA 360 / MKW 123 vs analysis text 359 / 122. Cause INCONCLUSIVE (no duplicate gens;
  several rows lack armed_at).

## Plan (crosswalk to I/P/C ids; existing owners first)

W0 (EXECUTION, needs this approval): E1 WSR (Owner choice) · E2 storage governor SHADOW->ENFORCE with a
  protected-closure floor, after its test · E3 FIFA S1664F authority from the lane's +900M grant · E4 REOS
  confidentiality triage (classify the hits, no deletion, no export).
W1 I04/I03 effective authority: the lane binding of rulings (a ruling naming a lane in its text binds that lane);
  a clarification never flips STOPPED; re-issue dedup by full-content hash. I11 stop-race: replay the 3 records,
  fix in gsd_mission. I05-I08 exporter v2 inside the autopilot repo (not the laptop scratch script) with
  UNKNOWN-preserving joins.
W2 I10 singleflight for parks/rulings; I12 REOS launch-ack reconciliation.
W3-4 P01/P06 per-lever circuit breakers (six causes), work-class contracts, simple 40M baseline vs class-aware.
W5 P10-P12 REOS instrument (vm dialog), post-merge conformance, drift check main<->REOS by md5 manifest.
W6-7 population/propagation, UKDL, baseline ratchet: proposed only after W1-W4 gates pass.

Budget: 40M from existing authority, split as in the directive (4/8/6/6/6/5/3/2). Not additional to D36 envelopes.
Execution: one Ralph mission on GEX44 (cwd = autopilot source repo, to confirm), --max-cycles 12 --max-hours 24.
