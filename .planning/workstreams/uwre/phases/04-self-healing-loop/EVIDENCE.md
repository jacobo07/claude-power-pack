# Phase 4 evidence (2026-12-01)
Instrument: `python3 tools/uwre_pw_shim.py tools/test_uwre_p4.py` -> 12/12 PASS (V-UWRE-HEAL-01..12).
Code: `modules/uwre/judge.py` (frozen judge), `modules/uwre/heal.py` (loop), `tools/uwre_judge.py` (independent-process judge), `tools/uwre_heal.py`.
## Design
Compare -> diagnose (root-cause only: a node whose offset is not explained by its parent's) -> repair from a closed rule set (R-CENTER, R-SIZE, R-OFFSET labelled compensation) scoped to the captured width band -> re-verify in a separate process with a fresh browser -> regression check on (width, node) matches -> revert on loss (batch first, then one repair at a time, then ban). Cap 5 rounds, stop after 2 rounds with no gain.
Judge frozen: thresholds (boxes within 2 px >= 0.98, page height delta <= 4 px, pixel MAD <= 4.0 when content is shipped) and the sha256 of judge.py are written into the run before the first candidate; changing either is refused (HEAL-01/02). Thresholds were chosen with the Phase 3 baseline in view; that is disclosed, not hidden.
Negative control: copy passes, 20 px shifted copy fails (HEAL-03); an unrepaired rebuild is judged FAIL (HEAL-04).
## Benchmark on the known-truth fixture (gp1 template, served locally)
| run | before | after | stop |
|---|---|---|---|
| fx2 (owned, URL) | 57 unmatched boxes, FAIL | 0 unmatched boxes at 375/768/1280/1440, verdict still FAIL (pixel MAD 8.2 at 1280 and 1440 > 4.0) | no repair rule left |
| fx2w (geometry-only) | 285 unmatched, FAIL | 277 unmatched, FAIL | max rounds (5) |
Root cause found for the Phase 3 lead (27% of boxes off at 1280/1440): `margin-inline:auto` on a grid item reads back as `0px` from getComputedStyle, so acquisition could not see the centring; R-CENTER recovers it. A second cause: one div 3.6 px narrower (R-SIZE).
## Limits (why DONE-WITH-LIMITS)
- The fixture is NOT healed: after geometry reaches 100%, pixel MAD stays 8.2 at 1280/1440. Side-by-side of 1280 px rows 2450-2850 shows a pinned/scroll-driven gallery in a different state (different slide crop). That is motion/scroll state, Phase 5. The loop reports FAIL; it does not lower the bar.
- Geometry-only rebuilds cannot converge by geometry rules: full-block glyphs are wider than the original letters so text reflows (page +37 px at 375/768). The loop says so and stops at the cap.
- Re-verification is a separate process with its own browser and server, running the same frozen judge code; it is independent of the repair code, not of the measurement method. The cdio-reviewer agent was not used as a reviewer (no agent call from inside a tool).
- Only URL mode exists; screenshot and recording benchmark columns arrive with Phase 5.
- Diagnosis relies on tag-sequence equality; pages where it differs are reported not comparable.
