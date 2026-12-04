# 05-04 Summary: video mode (UWRE-09) - IMPLEMENTED, GATES 5/11 PASS, 6 HONEST FAILS

Status: the pipeline and all eleven gates exist and ran. 5 gates PASS, the rest FAIL on measurement; none was loosened. UWRE-09 is not claimed and done_status.json is untouched (05-05 does claims). Exact table and numbers: EVIDENCE.md section "05-04".

PASS: VID-01, VID-02, VID-04, VID-10, VID-11 (5). FAIL: VID-03, 05, 06, 07, 08, 09 (6). Gate exit code is 1; `python3 -I tools/uwre_video.py --check-exit 1` is consistent with video-gates.json.

## What exists
- `modules/uwre/video.py`: route reader (real 05-03 classifier, O4 -> MEASURE), probe with caps and truncation check, recorder with burnt-in rAF counter, quad finder (close + hull), plateaus, strip-voting scroll offsets, fixed bands, stitcher, `video_to_site` (stitched page -> `shots.build(source=...)` -> geometry-only site -> `shots.score`), `motion_boxes`/`recover_ui_rows`, `emit_ui_rows`/`replay_load` through the 05-03 emitter and sampler, `infer_mobile`.
- `modules/uwre/shots.py`: `source` parameter on ingest/build (default behaviour unchanged; p4 gate rerun exit 0, p5 18 PASS and p5b 18 PASS, exit 0).
- `tools/uwre_video.py` (record, probe, crop, run, score, --infer-mobile, --check-exit), `tools/test_uwre_p5d.py` (VID-01..11, `--only`, exit 0/3/1), `video-gates.json`.

## Findings that explain the failures
- Parallax and reveal animation make the pixel overlap of the first scroll step 492 against a true 600 (VID-05/06: height 3302 vs 3410).
- The video-derived site beats blank on pixel MAD (48.5 vs 114.8) but not on tolerance_share (0.0 vs 0.0098) (VID-07).
- Entrance rows recovered from ~18 distinct screencast frames miss the 66.7 ms bound (VID-09).
- Quad finder is still unstable on dark-hero frames (17.8 px corner error, 42 px sway y amplitude) (VID-03, VID-08).
- Deviation: viewport 1280x900, not 1280x720 (documented).

## Not done
- `video-1280.json` was not produced (CLI `run` not exercised end to end here); shifted-truth control for VID-09; a synthetic rigid-page control for VID-05; diagnosis of the quad instability.
