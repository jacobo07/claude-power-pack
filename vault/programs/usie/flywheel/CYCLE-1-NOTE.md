# Flywheel cycle 1 (INVALID as a learning result)

Live run 2026-12-01: 52 of 54 queries ended UNAVAILABLE (Arctic Shift HTTP 422/other, see requests.jsonl in USIE_DATA), only 2 OK. No intent reached 5 relevant items so every strategy is INCONCLUSIVE and nothing was promoted, per RULE.json. This says nothing about the strategies. Cause not yet diagnosed: check what Arctic returns for `query=` with `limit=25` (the OK probes used no query param) before rerunning as cycle 2. Do not change RULE.json; if it must change, commit the change before the next cycle and say so.
