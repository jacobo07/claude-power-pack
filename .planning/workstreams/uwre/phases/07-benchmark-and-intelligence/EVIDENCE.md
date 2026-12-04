# Phase 7 evidence (2026-12-02)
Pre-registered in commit 207b6af7 (holdouts.json, learning_rule.json sha256 48009dd6..., fixtures) before any measurement.
Raw results: `bench/train_a.json`, `train_b.json`, `train_c.json`, `cycle.json`. Runner: `tools/uwre_pw_shim.py tools/uwre_bench.py`, cycle: `tools/uwre_learn.py`.

| case (geometry-only) | heal arm | skip arm |
|---|---|---|
| train_a | 4 rounds, 16 -> 4 unmatched, FAIL, 134.7 s | 16 unmatched, FAIL, 14.6 s |
| train_b | 1 round, 27 -> 0, PASS, 45.7 s | 27, FAIL, 15.2 s |
| train_c | 1 round, 14 -> 0, PASS, 45.1 s | 14, FAIL, 15.2 s |
Owner interventions in every run: 0 (ledger). acquire ~7.8 s, rebuild ~0.01 s.

**Learning cycle (one, as allowed): L1 REJECTED.** Training conditions need every case to end FAIL with gain <= 10% and >= 2 rounds; gains were 75%, 100%, 100%. Holdouts H1-H3 were not run because the rule makes training failure sufficient; they remain unspent for a future lesson.
**Pool (UWRE-31):** second acquisition of the same fixture with `UWRE_POOL`: 12 hits / 2 misses vs 14 misses on the first run; without a pool 0 events; linked bytes keep their sha256.
Gate: `python3 tools/uwre_pw_shim.py tools/test_uwre_p7.py <cycle dir>` 11/11.
Limits: 3 training pages, same author as the fixtures (tuned-on, disclosed in holdouts.json); wall times were taken under load; screenshot and video holdouts NOT_REGISTERED (gap, not pass); `learn.advise` is not wired into the heal entry point because the only lesson was rejected.
