# Ascension addendum: causal productivity recovery (2026-11-29, laptop pane b3dccdb2)

Parent: the Ascension programme run by `~/agora/ascension-autopilot` on GEX44 (cron */5), plus the open plan
`vault/plans/cdf-epistemology-authority-20261129.md`, whose D3/D5/D6/D7 are folded in below and not duplicated. Status:
APPROVED (Owner "Si, adelante", AskUserQuestion in pane b3dccdb2, 2026-11-29 ~16:35Z); executing R1. This is an addendum: no new mission, no new authority, no restart, and
certifiers untouched.

## R0 reality scan (measured 16:28Z; command -> result)
| Fact | Source | State |
|---|---|---|
| Programme authority: TOTAL_CAP 7.7B (Owner 11-27 'y'), GEN_CAP 25M, WALL 2026-12-15 (Owner 11-28) | deployed autopilot.py:55,57,73 | MEASURED |
| Ledger 6,915,935,436 / 7.7B; today 995,506,412 / 1,000,000,000 (99.6%) | `autopilot.py status` | MEASURED |
| Standing Owner turns: "Apruebo autopilot: 400M total, 80M/dia..." (241c892d, 668 missions) + 2 lane envelopes; now declared in standing-delegations.json | CAPITAL-AUTH-004 option A, commit 4106448b9, deployed | MEASURED |
| Autopilot copies: deployed GEX44 md5 555c6debc0e6 (4221 lines, no git, 40+ .bak files); PP owner `vault/programs/ascension/autopilot/autopilot.py` 028562158bfd (4081 lines); `pp-ascension-inheritance` 10ad05a06 | md5/wc | MEASURED: diverged; the deployed copy is the writer of record |
| Ledger 7,344 rows: plan 1,046 / generation_armed 668 / judge 676 / evo_decision 579 / generation_closed 494 / settled 166 | ledger.jsonl | MEASURED |
| Plans per closed gen: TENNIS 230/130, KSR 200/126, FIFA 177/79 (2.2), WSR 105/69; 241 plan rows are replans | ledger | MEASURED |
| Judge last 40 per lane: INCONCLUSIVE 10-17 of 40 in every lane | ledger | MEASURED |
| My 46/80 -> 47/80 report used only `lever_history` (last 20 gens, my own CERT+MATCH+CAPABILITY lump) | my lanecmp.py | MEASURED; weak instrument, superseded by R1 |
| Function size / difficulty per generation | not located yet | UNMEASURED |

## Rounds (each buys a decision; stop rules inside)
R1 Causal autopsy (deterministic; P50 1.5M pane tokens; 0 GEX44 ledger). `productivity_autopsy.py` in the PP autopilot
   owner, which joins every generation: arm_reserve, plan(s) + replans, judge tokens + verdict, closed/settled spend,
   evo_decision cls/mode/lever/instruments. Per lane, for the full history and a recent window: cost per CERT and per
   MATCH kept separate, Wilson intervals, plans/gen, judge INCONCLUSIVE rate, instrument-fail cost, and runs of the same
   lever with no new class. WSR/TENNIS/MKW against the FIFATC/WIIPARTY/KSR controls. Difficulty control from objdiff
   reports where they exist; otherwise UNMEASURED, stated. Tests drive both poles (a renamed repeated lever is still
   a repeat; INSTRUMENT_FAIL is never counted as a refutation). Done = gate A: classified causes (confirmed / plausible
   / unknown) and at least one operational decision changed.
R2 Instrument immunity + pending reliability (P50 2M). Reproduce the TENNIS/WSR INSTRUMENT_FAIL instruments named in
   evo_decision, fix them in their owner, add a regression and a negative control, and re-run only the affected
   obligations. Fold-ins: D3 NO_WORK deploy (laptop test_autopilot.py first; nw_patch.py is anchored on the deployed
   copy) and D6 SWEEP_STAGE_TIMEOUT typing. Before any autopilot deploy: diff deployed vs PP owner and classify each
   hunk (live-only / owner-only / both); never overwrite the live copy to match the other.
R3 Stagnation disposition (P50 2.5M). From R1: each lever continues, is modified, suspended or retired, with a
   reactivation condition. Fold-in: D5 research gate (the Scientific Experiment Contract = D5 contract fields + cheap
   bound + NO_RESEARCH on an unchanged invalidator), consumed by the autopilot's lever selection. A repeated lever
   with no invalidator is refused.
R4 Measurement consumer (P50 2M). Cost-per-outcome dimensions (not one score) in `autopilot.py status`, plus the
   replan/judge overhead the R1 data supports reducing (J0 where an equivalent deterministic proof exists). Planner
   reuse only on measured invalidators.
R5 Canary + closeout (P50 1M). One lane canary through a real generation, before/after cost on comparable work, UKDL
   (3 levels, evidence-scoped), D7 corrections, handoff.
Deferred, with an explicit experiment contract after R1: workstreams D (medium-function compiler science) and E
(operators). Both need frontier research tokens, and R1 decides whether they are the top-ROI bottleneck.

## Budget
Pane tokens P50 9M / P80 12M (the addendum's cap), 2M of it protected for verification and closeout. GEX44 ledger
spend: 0. Today's ledger is at 99.6%, so nothing here arms a generation; the canary in R5 waits for the window and the
existing authority. Fresh-model and API spend: 0. Subagents: at most 2, read-only. A round over 1.5x its P50 stops and
re-plans.

## Rollback
GEX44 edits keep `~/backups/<tag>`; laptop work is micro-commits (revert by hash). Rounds R1-R4 are read-only on lanes
until a fix has passed its gates.
