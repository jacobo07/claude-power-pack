---
phase: 05-router-and-contract
plan: 01
status: complete
requirements-completed: [USIE-05, USIE-06, USIE-07, USIE-08, USIE-11]
---

# Summary 05-01

Router, CLI commands, skill, selfcheck and three test files landed. `python3 -m pytest -q tests/usie`: 74 passed. Done-gate: 15 PASS, 10 UNKNOWN (phases 6-9), 0 FAIL. Live smoke against real providers: `retrieve x:post:20` (fxtwitter) and `retrieve reddit:post:1ya1a1g` (Arctic Shift) OK, 1 request each, 0 EUR, stored with provenance. One live `community` call got HTTP 422 from Arctic Shift and was reported UNAVAILABLE (a repeat of the identical request returned 200): the provider is intermittent, the router surfaced it rather than hiding it.

Limits recorded: `search` (global keyword) answers UNAVAILABLE because no certified free provider exists; wrappers and repo-only providers have no adapter and are never selected; no independent second provider exists for Reddit or X retrieval, so fallback is proven with a synthetic independent twin only.
