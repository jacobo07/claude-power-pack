---
name: image-calco
description: Use when a UI must match a reference image "exactly" or "identical" — a mockup, screenshot or image-model render to rebuild as HTML/React/CSS — or when a rendered surface must be pixel-gated against a reference PNG.
---

# Image Calco

## Overview
The reference's pixels are the source of truth, but a reference is not a spec: it has an unknown
device-pixel ratio, an unknown font, and (if generated) content nobody has data for. Calco =
measure it, reproduce it as an HTML producer until a numeric gate passes, port to components, then
prove the real app under the reference's exact conditions.

## Procedure
1. **Register** the reference (path + sha256). Never edit it.
2. **Detect the scale before any CSS number.** A 1448 px image may be a 1158 CSS px layout at 1.25.
   `python scripts/detect_scale.py REF --rule x0,x1,yc --rule-lum L --lens <6+ img lengths> --cap <body cap px>`.
   Length priors tie on harmonics (1.25 vs 2.5); `--cap` breaks it. `--cap` is MEASURED: the ink
   height in image px of a capital in body text (measure_boxes.py `ink`), never a guessed font
   size — a guess makes the tie-break circular. `--rule-lum` is the luminance of the rule's
   design TOKEN (e.g. 39 for #272727), not read off the thin rule's blurred pixels. On a
   generated image the rule integral includes blur halo (upper bound). CSS = img px / scale.
3. **Measure** boxes with `scripts/measure_boxes.py` (named windows, `ink`/`shape`), rhythm with
   `scripts/measure_rows.py` on a text-free band. Measure an edge at the element's vertical
   middle — a scanline inside a rounded corner reads 2-4 px inset.
4. **Map to tokens: REQUIRED SUB-SKILL anydesign** (image source, emphasis reconstruction). It
   owns palette (`extract_colors.py`), typography, components, `design.md` + DTCG tokens and
   contrast. Tell it the detected scale; its px are image px until divided by it. Its layout
   geometry is vision-estimated: where it disagrees with steps 2-3, the measured boxes win. Add a
   delta column (reference value vs nearest project token) to its token table. Off-token colours
   and fitted per-text font sizes are *measurements*, not design: an image model's font is
   narrower than yours and inconsistent with itself.
5. **HTML producer first** (static page, real tokens, reference copy). Render at the detected
   scale, crop to the card, then gate:
   `python scripts/gate_boxes.py REF CAND BOXES.json --crop … --tol 2 --rules … --skip "name=reason"`
   and `--self-test` once (it must FAIL when shifted). Iterate until OFF=0.
6. **Port** class-level geometry to components. Do NOT port per-run fitted sizes. `<button>` does
   not inherit `font-family` — set it.
7. **Real-app capture under the reference's conditions**: theme, locale, forced scale
   (`--force-device-scale-factor=S` for Electron/Chromium; assert `devicePixelRatio`), animations
   settled (`document.getAnimations()` all finished), fonts ready. Element screenshot + every
   testid's box relative to the card. Real data differs, so compare **geometry**, not pixels.
8. **Report deltas and deviations**, never "identical": a table of measured vs reference, then each
   deviation with its reason.

## Content the image invents
A generated reference shows claims with no record behind them (a brand glyph, a time estimate,
"prepared" vs your real "running"). Do not reproduce them; list each as a declared deviation.

## Quick reference
| Trap | Guard |
|---|---|
| Scale assumed 1 | detect_scale.py, confirmed by the gate at that scale |
| Edges in rounded corners | measure at vertical middle |
| Gate that cannot fail | `--self-test` |
| Porting fitted type sizes | class-level sizes only |
| Done on a standalone render | real-app capture, same theme/locale/scale |
| Capture before paint | settle animations; poll pixels |

`examples/mission-brief/` holds a worked measurement set (coordinates are specific to that image).
