---
phase: 07-consumers-demand-integration
plan: 01
status: complete
requirements-completed: [USIE-12, USIE-13]
---

# Summary 07-01

`demand.py`, `cli export`, and `test_consumers.py` landed. `python3 -m pytest -q tests/usie`: 94 passed (includes UDIE-schema acceptance and rejection). UDIE's real `load_items` read a live USIE export (see 07-EVIDENCE.md). Limits: live UDIE tenant ingestion pending m-b79c66b094d4 (D5); humanistic-copy read pending its HC-13; only 2 real records are in the store, so the profile is a contract demonstration, not a market finding.
