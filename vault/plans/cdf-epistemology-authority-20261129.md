# CDF Economic Epistemology + Mission Capital Authority + NO_WORK + Replay Delivery + Observability (2026-11-29)

Owner prompt: `/cpp-gsd-long` "convert CDF T1/T2 failures into permanent institutional machinery" (pasted 2026-11-29
~14:10Z, laptop pane d7cd349e). Status: PLAN, awaiting the one Owner approval. Refinement pass: one, with
`iteracion-avanzada-universal.txt` (read the source -> classify CLASE -> minimum fix in the core -> empirical
done-gate -> UKDL seed -> cross-project check).

## Reality scan (measured 2026-11-29 14:03-14:25Z; command -> result)
| Fact | Source | State |
|---|---|---|
| T2 m-cca08f547c31 BLOCKED + Owner hold (laptop pane, 14:1xZ); worker gone; spend 71,345,922; authority 150,000,000 | mission record, `kill -0` | MEASURED |
| T2 work done: J0v1 + PLAN-INVALIDATION-T2B theorems, T2_CLOSEOUT (`f0cdd06c5`, `25f59fb7b`) | git log cdf/convergence | MEASURED |
| T2-B: 89 judge-only replans bound 8.0M (78/89 = 45.4M carry a ledger invalidator), REJECT | T2_CLOSEOUT addendum | MEASURED (worker) |
| T1 m-b1ccc9267009 COMPLETED, spend 31,169,475 (NOT ~101M: 101M was authority = 31M + the 70M T2 raise) | mission record cost_mark | MEASURED; corrects my earlier relay |
| x3 top-up: `mission_topup.adopt_defaults()` (`tools/mission_topup.py:300`) gives the default policy to ANY live mission at its authority trip with no policy file; it never reads the Owner receipt's terms. Receipt already has a `ceiling` field (`authority_receipt.py issue --ceiling`), unused for T2 | source read | MEASURED (root cause CAPITAL-AUTH-004) |
| Grants: 12:41:10Z policy default (ceiling 210M, step 40M, max 4); 12:41:20Z 70->110M; 12:50:12Z 110->150M; both receipts owner_turn None | gsd-autorun-ledger | MEASURED |
| Replay tooling: `pp-ascension-inheritance` (branch gsd/ascension-inheritance, local only) has `autopilot.py` UNCOMMITTED (replan-replay); j0-replay commits 40531ec66..46bd00074 are committed there but NOT in PP's autopilot owner (`vault/programs/ascension/autopilot/`) nor in the deployed `~/agora/ascension-autopilot` | git status/log | MEASURED |
| FIFA v5: ruling e804a88d (11-28) delivered 05:55Z/06:15Z; v5 BUILT 04:09Z, 35/35 certified, 0 disagree; my c4e993f0 (13:05Z) is a duplicate | autopilot.log, counters_fifa_lift_v5.json | MEASURED |
| Duplicate root cause: the pending decision was sourced from narrative (R6_CLOSEOUT 11-27 "Not acted on" + stale mission reason), not from `answers.jsonl` / lane `owner_rulings`; `autopilot.py answer` accepts any text without checking existing rulings | source + transcript | MEASURED (STATE-NOWORK-006) |
| Reservations: gens with arm_reserve and no reserve_release / generation_closed / generation_settled row: TERMINAL mission 39 gens 365,600,000 (1-363 h old); no mission id 2 gens 16,500,000; LIVE 8 gens 85,200,000 | ledger.jsonl 7,318 rows, my classifier | MEASURED_PARTIAL (my instrument; must be re-derived with `reservation_release()` semantics before any settle) |
| Lifetime: reserved 7,325,199,994, released 2,103,014,572 | `autopilot.reservation_overhead()` | MEASURED |
| Ledger total 6,909,277,176 / 7,700,000,000; today 988,848,152 / 1,000,000,000 | `autopilot.py status` 14:19Z | MEASURED |
| AMH timeouts: laptop `~/.claude/state/gsd-long-run-sweep.log` 577 rows, 0 in 102 passes 04:00-12:27Z (post-fix) | log scan | MEASURED (laptop); GEX44 UNKNOWN_SOURCE |
| FIOS usage-index lag | not inspected | UNMEASURED |

## Defects (CLASE per the iteration protocol)
- CAPITAL-AUTH-004 (CLASE 2): broad default top-up outranks a mission-specific Owner grant. Fix in the core: precedence in `mission_topup` (adopt_defaults + grant path) read from canonical receipts.
- STATE-NOWORK-006 (CLASE 2): ruling re-delivered; no NO_WORK check at `autopilot.py answer`.
- CDF-DELIVERY-005 (CLASE 5): reusable replay tooling only on a local branch / uncommitted.
- CAPITAL-STRANDED-007 (CLASE 4): reservations of terminal missions never settled (if confirmed).
- CDF-ECONOMIC-001 / RESEARCH-002 / BUDGET-003 (CLASE 5): gross spend taken as reducible rent; no cheap bound first; P50 miss did not invalidate the plan.
- OBSERVABILITY-008 / ACCOUNTING-009 (CLASE 4): absence from an unproven source; usage lag.

## Tranches (each buys a decision or a capability; stop rules inside)
D0 Early value (P50 2M): close T2 canonically by signed receipt (COMPLETED, releases 78.65M authority); record T1 31.2M.
D1 P0 authority precedence (P50 7M): receipt terms `ceiling` + `topup: deny|allow` are canonical; `adopt_defaults` and
   every grant clamp to the most specific current Owner restriction (mission receipt > mission policy file > class >
   default); `mission_topup.py explain --mission` prints every grant/restriction with source, scope, epoch and why a
   top-up is legal. Mutation tests: x3+hard, x3+soft, later raise, later lower, class exception, Owner deny, explicit
   top-up, expired, duplicate receipt, conflicting timestamps, unknown source. Replay against T2's real ledger: the
   12:41Z grant must be refused. Deploy GEX44 (backup, suites, baseline-aware gate).
D2 Stranded capital (P50 4M): re-derive the 39+2 with `reservation_release()` semantics (booked - measured spend);
   settle those whose mission is terminal through the existing release path, back-dated per Owner Q1; prove with
   `status` before/after; find why the close path skipped them; regression. Stop if semantics disagree: report, no settle.
D3 NO_WORK (P50 3M): `autopilot.py answer` refuses (exit, names the id) when the lane already holds a delivered ruling
   with the same subject key, unless `--supersedes <id>`; regression = the e804a88d / c4e993f0 pair. Narrative-sourced
   pending decisions: Owner-decision relay reads answers.jsonl + lane owner_rulings first (process rule + UKDL trap).
D4 Replay delivery (P50 5M): bring j0-replay (committed on gsd/ascension-inheritance) + replan-replay (patch) into
   PP's autopilot owner with their V-AP gates; deploy to ~/agora; prove a fresh `autopilot.py replan-replay` run on the
   live ledger reproduces T2's 8.0M bound. If drift makes the merge unsafe: retire with a pointer, stated.
D5 Economic research gate (P50 4M): extend the existing CDF owner (theorems/ + obligations.json), no new optimizer:
   research-contract file schema + `cdf_research_gate` check (contract fields, theorem lookup -> NO_RESEARCH on an
   unchanged-invalidator match, cheap upper bound required, forecast-miss = re-plan); consumer = the CDF packet arm
   preflight. Exercised on the open "judge working-set reduction" candidate (bound only, no replay).
D6 Observability (P50 2M): AMH timeouts typed (laptop MEASURED, GEX44 source found or UNKNOWN_SOURCE kept); FIOS
   freshness state surfaced (FINAL / LAGGING / UNMEASURED) on the one decision metric that reads it.
D7 Closeout (P50 2M): UKDL entries (evidence-scoped), meta-analysis, handoff.

## Budget (tokens, this pane + any subagent; no GEX44 mission)
P50 29M / P80 42M / P95 60M. Hard authority asked: 40M, NO top-up (dogfoods D1). Proof reserve 3M, closeout 2M.
Reforecast at each tranche boundary; a tranche >1.5x its P50 stops and re-plans. Max 2 subagents, read-only.
Rollback: every GEX44 deploy keeps `~/backups/<tag>`; laptop changes are micro-commits (revert by hash).
