# Phase 6 evidence
- Command: `UWRE_RUNS=<tmp> python3 tools/uwre_pw_shim.py tools/test_uwre_p6.py` -> 24/24 PASS (2026-12-02), local http fixture served on a free port, owned and public_reference_study runs.
- Re-skin: structure sha256 of index.html, css/main.css, js/render.js identical before and after; rendered page shows new text and new colours, same element count.
- Second brand: composed after moving the run directories away; output holds no fixture sentinel string, carries a manifest with source run and licence per section.
- Honest limits: one fixture page, two components, exact-colour palette swap, token/text swap only (no layout change), geometry-only components need caller copy. The full done-gate was not rerun this epoch (it times out; probes run individually).
