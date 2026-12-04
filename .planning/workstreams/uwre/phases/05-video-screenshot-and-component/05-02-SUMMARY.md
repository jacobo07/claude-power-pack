# 05-02 Summary: screenshot mode and single-component mode

Status: DONE-WITH-LIMITS (UWRE-10, UWRE-11). Gates: `tools/test_uwre_p5b.py` 18 (SS 9, CP 7, DOC 2). Evidence: section 05-02 of `EVIDENCE.md`.

## Built
- `modules/uwre/shots.py` and `tools/uwre_shots.py`: ingest of untrusted PNG/JPEG (magic bytes, size caps before decode), pixel segmentation into sections, shapes, text lines and image regions, a geometry-only site (U+2588 text runs, labelled neutral image boxes unless rights allow crops), scale detection with image-calco cross-check, per-width scoring against a measured blank page, and an anti-cheat validity check (`NOT_RECONSTRUCTION`).
- `modules/uwre/component.py` and `tools/uwre_component.py`: one DOM element of an acquired run to `fragment.html`, a fully scoped `component.css` and `component.json`, rendered and scored per width next to a blank component; live hover and focus when a URL is given.
- `skills/uwre/SKILL.md`, `commands/uwre.md`, `vault/liveness/reachability_registry.json` (both modules LIBRARY, as in 05-01), `vault/programs/uwre/done_status.json` (UWRE-10 and UWRE-11).

## Measured (truth run fx2, frozen judge functions, `shots-widths.json`, `component-footer.json`)
Screenshot mode, candidate vs blank page (pixel MAD / tolerance_share): 375 0.503 / 0.0612 vs 112.624 / 0.0102; 768 0.321 / 0.0816 vs 110.124 / 0.0102; 1280 0.176 / 0.0784 vs 114.844 / 0.0098; 1440 0.169 / 0.0784 vs 113.003 / 0.0098.
Component mode (footer), candidate vs blank component: 375 4.53 / 0.6667 vs 235.155 / 0.1111; 768 2.356 / 0.6667 vs 236.817 / 0.1111; 1280 1.785 / 0.6667 vs 237.319 / 0.1111; 1440 1.591 / 0.6667 vs 237.462 / 0.1111.
All beat the blank; none meets the frozen 0.98 box threshold. Wording stays "beats a blank baseline, below threshold".

## Deviations and limits
- `tolerance_share` is a new tag-free recall metric (judge.compare returns null when tags differ); it is built from `judge.flat` and `judge.within` and labelled as not tag-aligned.
- Owned screenshot candidates ship image crops, so pixel MAD is low for a reason other than reconstruction; the box share is the honest number.
- Text is never recovered (no OCR on this host). Withheld-for-rights text is 0 in the owned runs; the no-rights path is exercised by SS-08 (screenshots) and CP-05 (a copy of fx2 with allowed_use unknown).
- Component selectors are tag, `#id`, `tag#id` with `:nth(k)`; classes are not captured by acquire and are refused.
- The DPR-2 scale cross-check was "insufficient" (too few lengths), so scale 2.0 rests on the declared-width ratio. A harmonic tie in image-calco's length test is recorded `weak_uninformative`.
- Component box share 0.6667 (6 of 9): 3 subtree boxes miss by more than 2 px, cause not investigated.
- `python3 modules/liveness/reachability.py` exits 1 on pre-existing orphans (`uwre/acquire_dna`, `uwre/heal` among 67 offenders); `uwre/shots` and `uwre/component` are declared and do not appear.
- Fixture screenshots live outside git at `~/missions/uwre-data/shots/fx2/`; the gates recreate them from the fx2 evidence if missing.
