# CDIO proposals: D48-A1 and D48-A5 as static checks (2026-12-12)

**Status: APPROVED by the Owner on 2026-12-12 ("add them all") and promoted.** A1 is in CDIO-07 §13 and A5 is in
CDIO-05 §13. The code is `modules/cdio/code_checks.py`, folded by `tools/design_review_record.py`, with tests in
`tools/test_cdio_code_checks.py`.

Librarian-format proposals (`~/.claude/agents/cdio-standards-librarian.md`, "Your output"). Nothing here edits a
sealed dataset. Promotion is the Owner's call (inventory question 11). Detectors were measured on the real
Fermento tree (`Regina Margherita/fermento-site/src`, 26 files) at four revisions. The prototype is not shipped:
`d48_static_probe.py` and `d48_a5_mix.py` were scratch files, and their regexes are copied below.

## A1: per-frame smoothing with no time basis

1. **What.** CDIO-07 declares `motion_budget` levels but has no time-basis rule. No dataset criterion covers an
   easing step applied once per frame.
2. **Why.** The Fermento loader ran `shown.p += (Math.min(real, cap) - shown.p) * 0.12` inside a
   `requestAnimationFrame` loop. That runs twice as fast at 120 Hz as at 60 Hz: the counter reached 48 in 0.79 s
   at 117 fps headless and in 1.18 s once calibrated to 60 Hz (deferred-backlog D48 A1). Fixed in 4c4de6f.
3. **Proposed criterion.** `MOTION-FRAME-RATE-INDEPENDENT` (CDIO-07, major):
   - **Fails when** a file that schedules a frame loop (`requestAnimationFrame`, `gsap.ticker.add`, `on('tick')`)
     updates a value as `x += (target - x) * k` with `k` a literal.
   - **Passes when** `k` is derived from elapsed time, for example `k = 1 - Math.exp(-rate * dt)`.
   - Detector: `([A-Za-z_$][\w$.]*)\s*\+=\s*\((?:[^;]*?)-\s*\1\s*\)\s*\*\s*(\d*\.\d+)\s*;`, gated on the
     frame-loop regex.
4. **Measured on real code.**

   | Revision | Hits | What they are |
   |---|---|---|
   | 7ab4e29~1 and 4c4de6f~1 | 2 | `loader.js:29`, the defect (true positive). `film.js:176`, see below |
   | 4c4de6f and HEAD | 1 | `film.js:176` only. The loader hit is gone, as the fix intended |

   `film.js:176` (`speed += (… / (dt/1000) - speed) * 0.25`) uses `dt` in the measured quantity, but its 0.25
   smoothing step is still applied once per tick. It is the same frame-rate dependence in a milder form, so it
   counts as a true positive at a lower stake. A `dt` token on the same line does not excuse a literal `k`.
5. **Severity.** Coverage gap (a real review needed it, and no dataset defines it).
6. **Decision needed.** Should `MOTION-FRAME-RATE-INDEPENDENT` be added to CDIO-07 as a major, with the detector
   above as its static check?

## A5: `.src` read where `<picture>`/`srcset` can swap the resource

1. **What.** No CDIO criterion covers script that reads an image's `src` when the markup lets the browser choose
   another resource.
2. **Why.** The Fermento cut slices read `whole.getAttribute('src')`. Moving the hero into `<picture>` (AVIF with
   a WebP fallback) would have downloaded the 497 KB WebP again on top of the AVIF the browser chose. Fixed in the
   same commit (4c4de6f) with `whole.currentSrc || whole.getAttribute('src')`. After the fix, a full scroll
   requests only the AVIF (D48 A5).
3. **Proposed criterion.** `ASSET-CURRENTSRC` (CDIO-05 performance lens, minor):
   - **Fails when** the page markup contains `<picture` or `srcset=` and a script reads `getAttribute('src')` or
     `.src` on an image without `currentSrc`.
   - **Excluded:** assignments (`img.src = …`) and `dataset.src`.
   - Detector: `getAttribute\(\s*['"]src['"]\s*\)|(?<!dataset)\.src\b(?!\s*=[^=])`, gated on
     `<picture\b|\bsrcset\s*=`.
4. **Measured on real code.**

   | Case | Hits |
   |---|---|
   | Pre-fix `pizza.js` with the 4c4de6f `<picture>` markup | 1: `pizza.js:23 const src = whole.getAttribute('src');` |
   | Fixed `pizza.js` | 0 |
   | Full tree at HEAD | 0 |
   | Older revisions (no `<picture>` yet) | 0. The read was harmless then, and the gate on the markup is why |

   The first prototype flagged `main.js:54` (`img.dataset.src`). That false positive is why `dataset.src` is
   excluded.
5. **Severity.** Coverage gap. It is a performance defect, not a visual one.
6. **Decision needed.** Should `ASSET-CURRENTSRC` be added to CDIO-05 as a minor, with the detector above?

## Limits

- Only one repo was measured, so the false-positive rate on other codebases is unknown.
- A regex cannot follow a value through variables, for example `const s = el.src` in one function and the `<picture>`
  built in another.
- Both detectors are line-based, so an update split across lines is missed.
