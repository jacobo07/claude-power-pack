# Phase 3 evidence (2026-12-01)
Instrument: `python3 tools/uwre_pw_shim.py tools/test_uwre_p3.py` -> 21/21 PASS (sentinel strings prove the leak check can answer both ways; a 20 px shifted rebuild is the negative control for both the box and the pixel metric).
Known-truth fixture (gp1 "Inmobiliaria Lujo Template #1", served locally, allowed_use=owned), run fx2 -> `uwre_rebuild.py fx2 OUT --verify`:
| width | page height orig/rebuilt | boxes within 2 px | pixel MAD (control) |
|---|---|---|---|
| 375 | 4512/4512 | 1.000 | 0.009 (22.2) |
| 768 | 4657/4657 | 0.990 | 3.79 (21.8) |
| 1280 | 3410/3410 | 0.728 | 8.29 (22.9) |
| 1440 | 3479/3479 | 0.728 | 8.35 (22.5) |
Geometry-only mode on the same fixture (run fx2w, allowed_use=public_reference_study): 72 text runs and 5 images withheld, 0 original strings in the output, 0 assets and 0 fonts copied, DNA validates. Page height drifts +37 px at 375/768 because a block glyph is wider than the average letter; boxes within 2 px 0.17-0.45. That is expected for a geometry-only result and is reported, not hidden.
## Limits (why DONE-WITH-LIMITS)
- 1280/1440: 27% of boxes are off by more than 2 px and pixel MAD is 8, not ~0. Likely motion-state transforms captured at settle time; motion is Phase 5 and was not investigated further.
- Only one real fixture plus one synthetic page; no third-party URL was acquired (D6).
- Behaviour (hover, click) not rebuilt; motion not rebuilt; JS-driven content is captured as its settled DOM.
- Self-measurement only: the comparison here is a Phase 3 instrument, not the frozen Phase 4 judge.
- UWRE-22 stays PENDING (Phase 6 part: component provenance).
