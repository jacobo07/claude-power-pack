---
phase: 05-video-screenshot-and-component
status: gaps_found
verified: 2026-12-02
---
# Phase 5 verification

Statuses (from done_status.json): UWRE-09 EXPERIMENTAL, UWRE-10 DONE-WITH-LIMITS, UWRE-11 DONE-WITH-LIMITS, UWRE-12 EXPERIMENTAL.

## Gaps
1. VID-03 quad corner error 17.82 px vs tol 2.0 (series median 3.2 px).
2. VID-05/06 first scroll step 492 vs 600 (hero parallax), stitched height 3302 vs 3410.
3. VID-07 tolerance_share 0.0000 vs blank 0.0098 (pixel MAD beats blank).
4. VID-08 camera y amplitude 42.0 vs 4.0 (quad unstable while page content changes).
5. VID-09 UI rows 0 of 3 within 66.7 ms of truth.
6. UWRE-12: gsap engine for 5 pinned rows blocked (GSAP_ASSET_MISSING), scroll replay 29 of 106 emitted rows reproduced.
7. UWRE-17: real filmed-screen sample UNVERIFIED; no OCR; one fixture.
Evidence: EVIDENCE.md sections 05-01..05-05 and the phase summary.
