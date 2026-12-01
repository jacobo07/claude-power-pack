---
phase: 06-query-intelligence-flywheel
plan: 01
status: complete
requirements-completed: [USIE-13]
---

# Summary 06-01

Query intelligence, yield ledger, held-out split and flywheel runner landed (d8544bd7); `python3 -m pytest -q tests/usie`: 86 passed.

Cycle 1 (1 req/s): invalid, 52/54 requests rate-limited. Cycle 2 (6 s interval, 54 requests, 0 EUR): 11 OK, 43 HTTP 422 "Timeout. Maybe slow down" (provider-side query timeout on full-text search). Under the pre-committed rule no strategy was promoted (alternatives, problems INCONCLUSIVE; frustrations KEEP_DEFAULT). No promotion is a valid outcome under RULE.json, which was not touched (sha256 be46c6b3...).

Defect fixed: the provider's 422 timeout was classified BLOCKED; it is now RATE_LIMITED (test added).
Independent check: blind subagent labelled all 33 returned snippets; agreement with the lexical judge 28/33 = 84.8 percent, disagreement 15.2 percent < 30 percent, cycle not UNTRUSTED. The lexical judge is stricter (4 relevant vs 9), so it under-counts yield; recorded in `vault/programs/usie/flywheel/cycle-2-independent-check.json`.
