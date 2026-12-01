# Phase 8 evidence (2026-12-01)

PRODUCTION-REALITY: PASS
- `python3 -m modules.usie.cli gate production-reality`: 15/15 steps, fresh processes, REAL Reddit (Arctic Shift) and X (FxTwitter, HN discovery); positive controls (reddit post 1ya1a1g, tweet 20), negative control (unknown id = valid empty), cache repeat with 0 requests, author-handle leak control, same raw hash on forced re-acquisition. Result: vault/programs/usie/benchmarks/production_reality_last.json.
- Scope declared: Reddit community/historical/retrieve/thread; X retrieve by id and HN-linked discovery. Global keyword search is UNAVAILABLE and not claimed. 4 of 6 requests per run are the only network use.
- Baseline: vault/programs/usie/benchmarks/baseline.json (targets derived from it). Caveat recorded there: the clean run is small (6 requests); the all-time ledger success rate is far lower (rate limiting and probes) and is the pessimistic figure.

ADVERSARIAL: PASS
- `gate adversarial`: 24 contract s20 classes mapped to 30 existing tests, all pass. `gate mutation`: control passes, 8/8 mutants killed. Defects found and fixed in the product: items without usable identity broke a whole answer; off-target answers were stored; a bare id guessed its platform; corrupt cache entry/row crashed reads; concurrent writers hit UNIQUE and "database is locked" (now BEGIN IMMEDIATE + WAL + busy timeout, 12 of 12 repeat runs green); a killed flywheel cycle lost all trials (now checkpointed and resumable).

FRESH-AGENT: PASS
- A subagent with no history, told only a user scenario, found modules/usie, SKILL.md and the knowledge index, used the engine for real (4 requests, 0 EUR), and answered all 14 s24 questions from the product with honest limits (X: no claim). Report: vault/programs/usie/benchmarks/fresh-agent-report.md. It did not read CONTRACT-VERBATIM or MISSION in full and ran 14 tool calls.
- Gaps it exposed, fixed after: no CLI to print stored text (added `show`), SKILL.md pointed at a HANDOFF.md that does not exist yet (reference removed; HANDOFF is Phase 9). Not re-run with a second fresh agent after these two small fixes (UNVERIFIED for the fixes only). It also tested institutional mechanisms only up to the knowledge index; UKDL/ratchet discovery is Phase 9.
