# Ascension addendum: autonomous capability inheritance (plan, 2026-11-27, pane 1dd4b8cf)

Plan-file backup of the inline plan. Source: Owner addendum pasted 2026-11-27 ("haz esto como addendum"), workstreams
A-L. Mode: EXECUTION per round (no ULTRA-PLAN: every round extends an existing owner); one round, R5, holds the
only possibly foundational boundary (capability inventory) and is resolved inside the existing `levers.json` /
`method_graph.json` owners unless R0 proves they cannot carry it.

## R0 reality scan (done this pane, evidence)
- Live autopilot `~/agora/ascension-autopilot` on GEX44: autopilot.py c2184f2f, evolve.py 451bbc30, test b36c3434 =
  the laptop mirror `vault/programs/ascension/autopilot/` byte for byte (sha256 prefix). Cron `*/5 ... autopilot.py tick`
  under flock `cron.lock` = the single writer of the shared ledger (double-spend between lanes is already prevented by
  one ledger + one locked tick; no new reservation authority is needed).
- Caps (autopilot.py:43-52): TOTAL/UNLOCKED 7.7B, DAY 1B, GEN_CAP 25M, RESEARCH_GEN_CAP 10M, TOPUP 6M x MAX_TOPUPS 2.
  Ledger 4,535,624,314 booked, 4,644 rows (12:1xZ).
- Lanes 12:1xZ: FIFA S458F RESEARCH 10.5M, FIFATC S475C REPAIR 10M, KSR S476K PARKED envelope 13M, MKW S455M 17.5M,
  MKWLIB S480L 17M, TENNIS S478T 7M, WIIPARTY S479W 10.7M, WSR S460R 15M (all RUNNING except KSR).
- Accounts (cswap log 11:41Z): 1 0%, 2 98%, 3 0%, 4 active 44%; governor `ALLOW+CSWAP`.
- Existing owners (reuse, do not rebuild): gsd_mission (records, authority, envelope, holds, binding), autopilot
  (judge/plan/arm, cost_topup + progressed_since, breaker_replan, continue_halted, held repair, auto_rule),
  evolve (levers, synth, research caps, plateau/pivot), levers.json + method_graph.json (strategy inventory + selection
  evidence), receipt_registry.json + certify.decide (the only certification authority), mission_topup.py (laptop sweep).
- Historical replay for Workstream A: 19 of 438 closed/settled generations spent >= 95% of their authority
  (TENNIS 4, MKW 2, KSR 3, FIFA 4, WSR 1, MKWLIB 5); 23 auto_topups, 43 halt_continue, 13 breaker_replan.
- Gate trap found: test_autopilot.py resolved AP_PP from HERE.parents[3], "/" in any GEX44 copy -> 10 silent FAILs.
  Fixed in the test (falls back to ~/.claude/skills/claude-power-pack when parents[3] has no account_governor.py).

## Rounds (each = spec -> code -> gate + mutants on GEX44 scratch -> staged deploy with .bak rollback -> live observation)
| R | Workstream | Extends owner | Production Reality gate | Ceiling |
|---|---|---|---|---|
| R1 | A adaptive capital | autopilot plan_and_arm (done: x2 growth, Owner "Yes, x2") + next: measured per-phase cost model from ledger `cost_mark`/spend rows replacing planner guesses; state taxonomy (ENVELOPE_LOCAL / OWNER_EXHAUSTED / PROVIDER_WAIT / ADMISSION_REFUSED / STAGNATION / INSTRUMENT_FAIL / NOT_ELIGIBLE) on every park row | a real lane arms a grown generation after a starved one and closes it without overspend | 12M |
| R2 | B parallel builds | WSR R2 workstream runner (its own build script), not a new scheduler | serial baseline vs N-worker on real CodeWarrior units, byte-identical outputs, kill-and-restart, measured speedup | 12M |
| R3 | C/D/F work units, proof reuse, linkage | receipt_registry + certify.decide (unchanged authority) + factory work-unit records | FIFA alias-lifter candidates routed to the existing profile's obligations, or the exact missing contract named; WIIPARTY local-symbol LINK_FAIL disposition | 16M |
| R4 | E/G compiler causality + applicability | method_graph.json + levers.json (applicability/counterexamples fields) | MKW tailcall-return residual: one discriminating compiler experiment (never the 97 exhausted forms); FIFA lifter applicability rule vs held-out | 18M |
| R5 | H/I/J/K portfolio, discovery, continuity, inheritance | evolve selection + planner_prompt inventory injection (levers marked PROMOTED are offered to every compatible lane's planner) | one promoted lever discovered and used by a fresh compatible generation without being named; one incompatible lever abstained | 18M |
| R6 | L + closeout | gate suites, UKDL, KV, CBR | cross-lane decision changed by shared evidence; meta-analysis with measured cost | 8M |
Total ceiling 90M processed (planning maxima; early stop when a round reaches its gate). Fresh tokens 0, paid API 0.
Lane generations keep spending inside the existing 7.7B / 1B / lane envelopes; this programme adds no lane authority.

## Owner-gated (not taken without a yes)
The 90M programme authority itself; any deploy beyond the approved R1 slice; KSR lane envelope (parked now);
any certification-profile change (a new profile for the FIFA lifter is the Owner's); weekly override renewal after
2026-11-28T08:50Z.

## Rollback
Every deploy: `*.bak-1dd4-<round>-<ts>` beside the live file; kill switches (`GROW_OFF`, `EVO_OFF`, existing env).

## Long-run
After approval: `gsd_mission.py arm` (Ralph v3) from the PP repo, packet = rounds R1-R6, terms "Ascension autonomous
capability inheritance; adaptive generation capital; parallel reconstruction fabric; compiler causal strategy
evolution; independent certification evidence; constitutive baseline ratchet"; then `mission_topup.py budget` with
the approved authority; verify `worker_acked` in the ledger.
