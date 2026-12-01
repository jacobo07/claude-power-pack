# Phase 7 evidence

CONSUMER-INTEGRATION: PASS

- Consumer: UDIE (`~/missions/udie`, read-only; its repo was not modified). Interface used: `geo_seo_os.demand.signals.acquire.load_items(store_root, tenant)`, run with UDIE's own venv python.
- Command chain: `python3 -m modules.usie.cli export udie --tenant usie-smoke` -> `items.jsonl` in a SCRATCH store root -> UDIE `load_items` returned 2 items: `('usie-reddit','2026-12-01',b9bf1821)`, `('usie-x','2006-03-21',4b437b94)`. Both are real records retrieved live in Phase 5 (Arctic Shift, fxtwitter).
- Negative control: an item with an extra field is rejected by UDIE's `SignalItem` (extra=forbid) in `tests/usie/test_consumers.py::test_udie_schema_accepts_export`.
- PENDING (recorded, not claimed): writing into UDIE's real tenant store. m-b79c66b094d4 is still running (ESTIMATE_RATIO incident open at 12:28Z), and D5 forbids two writers. Run after it ends: export, then place `items.jsonl` under UDIE's store root for the chosen tenant.
- humanistic-copy: `export copy` emits author-free aggregate themes marked HYPOTHESIS_INPUT. That workstream is still before its HC-13 phase, so the live read is pending its own wiring.
- Demand dimensions stay distinct; only conversational, unmet, transactional (as purchase-related talk) and emerging can be OBSERVED from posts; search, geographic and latent are UNKNOWN with the reason. Votes are carried raw, never turned into market size. Platform bias, population, language and sampling limits are in every export.
