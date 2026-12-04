---
phase: 05-video-screenshot-and-component
plan: 01
status: complete-with-limits
requirements: [UWRE-12, UWRE-17, UWRE-40]
---

# 05-01 Summary: residual attribution, pseudo-element repair, band judge

## What was built
- `modules/uwre/residual.py`, `tools/uwre_residual.py`: `decompose` (A/A control, motion-off capture, row-band MAD classified MOTION/STATIC/MIXED, pseudo-element computed-style differential, H1/H2/H3 verdicts, INCONCLUSIVE exit 2 on non-zero A/A), `pin`, `verify_pin`, `compare_to_pin`.
- `modules/uwre/rebuild.py`: per-viewport pseudo-element override blocks (diff against the previous aligned width; three existence cases; one withheld entry per node and pseudo-element; masking unchanged).
- `modules/uwre/bandjudge.py`, `tools/uwre_bandjudge.py`: per-band and per-section judge, frozen before scoring, thresholds read from the truth run's judge-freeze.json, FAIL if any band or section fails.
- `tools/test_uwre_p5.py`: 18 gates (RES 6, RB 6, BAND 6), run whole: 18/18.
- Evidence: `prerepair-pin.json`, `residual-1280-before.json`, `residual-1280-after.json`, `EVIDENCE.md`.
- `vault/liveness/reachability_registry.json`: residual and bandjudge declared LIBRARY (invoked from tools/, which the scan does not cover).

## Verified root cause
H1, confirmed by per-node differential on the pinned bytes: pseudo-element rules carried the 375 px geometry (width, height, bottom) to every viewport. After the repair, bands 1900-2800 (MAD up to 56) disappear and page MAD falls at 768/1280/1440 as listed in EVIDENCE.md. The inherited pinned-gallery lead is unsupported (motion-state MAD 0.0 in all large bands; the gallery is on villa.html, never acquired).

## Deviations
1. RB-06 skips the pinned 375 value (0.009): its one-decimal rendering "0.0" collides with a legitimate literal in test_uwre_p4.py, and the repair does not move it. The scanned values are 768, 1280 and 1440 at 1, 2, 3 decimals.
2. Synthetic fixtures carry a small absolutely positioned text paragraph, because the DNA validator rejects an acquired page with no text. The BAND-05 section count is therefore 5 (four sections plus that paragraph).
3. RB-05 rebuilds from a copy of the truth run, because `rebuild()` rewrites the run DNA.
4. The residual after the repair is not fully explained (hero darkness, margin auto subtree); recorded as DONE-WITH-LIMITS, not argued with the 4.0 threshold, which is untouched.
