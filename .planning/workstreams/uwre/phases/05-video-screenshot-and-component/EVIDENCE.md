# Phase 5 evidence

Shared by plans 05-01 to 05-05. Each plan appends a section headed by its plan id; no plan rewrites another's section.

## 05-01 residual, pseudo-element repair, band judge

Instrument validity: A/A MAD between two fresh captures of the original is exactly 0.0 at 1280; the stored reference screenshot vs a fresh capture is 0.0 (instrument currency). Band-weighted mean equals `judge.pixel_mad` (delta below 0.001).

### Pre-repair baseline (pinned, `rebuilds/fx2-pre-p5`, manifest sha256 897e74f0...dcb8596, rebuild.py unrepaired at pin time)

Frozen judge pixel MAD per width: 375 0.009, 768 3.769, 1280 8.244, 1440 8.303 (boxes within tol 1.0 / 0.9903 / 0.7282 / 0.7282). Earlier recordings (Phase 4 EVIDENCE 8.2, Phase 3 8.29) are context only.

### Decomposition at 1280 (`residual-1280-before.json`, run on the pinned bytes)

- Total residual 8.244; motion on vs off (original vs itself) 6.752.
- 18 hot bands (C MAD >= 2.0): 18 STATIC, 0 MOTION, 0 MIXED. Bands 1900-2800 (the largest, MAD 3 to 56) have motion-state MAD 0.0. Motion-labelled bands carry 0.0 percent of the hot residual.
- Pinned scroll-driven gallery lead: UNSUPPORTED on the acquired page. The gallery belongs to villa.html, which was never acquired. The motion differences that do exist (rows 1000-1800, 2900-3100) are bands where the rebuild already equals the moving original (C MAD 0 to 1.3).
- H1 (pseudo-element declarations emitted from the 375 viewport only): CONFIRMED. 8 pseudo deltas, 100 percent px geometry (width 5, height 2, bottom 1), 100 percent equal to the 375 px captured value.
- H2 (image fit or transform state): FALSIFIED (3 images in hot bands, every rect within 2 px). H3 (entrance end state in rows 100-800): FALSIFIED (all 7 hot bands there are STATIC).

### Repair and after (`residual-1280-after.json`, rebuild `rebuilds/fx2-p5-after`)

Per-viewport pseudo overrides (12 override rules emitted). Frozen judge pixel MAD, pinned before vs after: 375 0.009 / 0.009, 768 3.769 / 0.005, 1280 8.244 / 1.248, 1440 8.303 / 1.351. All four widths are now under the frozen 4.0 threshold. Gates: Phase 3 21/21, Phase 4 12/12, judge.py unchanged.

Outcome for UWRE-12 baseline: DONE-WITH-LIMITS. Remaining after the repair:
- Hero rows 100-900 at 1280 and 1440, 8 STATIC bands, C MAD 3.1 to 6.6 (carried 1.25 of the page mean). Node rects match the original within 0.5 px, and computed opacity, background, filter, blend, transform, mask, box-shadow of the 24 hero nodes are equal, yet the rendered original is darker. Cause NOT determined; no hypothesis is claimed.
- boxes_within_tol is 0.7379 (limit 0.98) at 1280 and 1440, unchanged class from before (0.7282): 27 nodes of a paragraph subtree at rows 1062+ sit 146.7 px left of the original. Measured: the paragraph (max-width 920, auto side margins in a grid section) reads back margin-left 0px while its rect starts at x=180. This is the margin auto read-back defect class of the Phase 4 heal fixture; it is not repaired by this plan.

### Band judge (frozen in the fx2 run before scoring), thresholds read from judge-freeze.json

Pinned pre-repair: FAIL, 39 failures (bands 1280 14, 1440 14, 768 9; section main 1280 and 1440 boxes 0.663). After: FAIL, 12 failures (bands 1280 5, 1440 5; section main boxes 0.675). Worst band MAD per width after: 375 0.211, 768 0.103, 1280 6.559, 1440 7.471, while the page MAD passes at 1.25: the aggregate-hides-failure case on real data. Recorded, not required to pass.

## 05-02 screenshot mode and single-component mode

Truth run `fx2` (owned, 4 widths). The engine reads only `<width>.png` copied outside git from the run's own evidence; the truth DOM is read only by the scorer. Result files: `shots-1280.json`, `shots-widths.json`, `component-footer.json`.

### Screenshot mode (`modules/uwre/shots.py`, `tools/uwre_shots.py`)

Metric: `tolerance_share` = share of truth boxes that some candidate box matches within the frozen 2 px tolerance on x, y, w and h (not tag-aligned, built from `judge.flat` and `judge.within`; `judge.compare` returns null when tag sequences differ). Blank baselines are measured with the same functions: a white page at the truth height, and a background-matched page (recorded in the JSON). Frozen thresholds untouched (`git diff modules/uwre/judge.py` empty).

| width | candidate pixel MAD | candidate share | blank pixel MAD | blank share |
|---|---|---|---|---|
| 375 | 0.503 | 0.0612 (6/98) | 112.624 | 0.0102 (1/98) |
| 768 | 0.321 | 0.0816 (8/98) | 110.124 | 0.0102 (1/98) |
| 1280 | 0.176 | 0.0784 (8/102) | 114.844 | 0.0098 (1/102) |
| 1440 | 0.169 | 0.0784 (8/102) | 113.003 | 0.0098 (1/102) |

Every width beats the blank on both measures and is below the 0.98 box threshold: this is "beats a blank baseline, below threshold", not a rebuild. Candidate pixel MAD is low partly because owned image crops are shipped; that does not measure reconstruction. Text: 43 lines across widths, 863 filler characters, all `not_recovered` (no OCR on this host); text withheld for rights is 0 for this owned run (pixels give no text to withhold).

Anti-cheat: a page embedding the reference PNG scores pixel MAD 0.0 and is `NOT_RECONSTRUCTION` (gate SS-06); an asset is judged against its own width's page. Scale: image width over declared width, cross-checked with image-calco length scores; a tie between harmonics (image-calco's WEAK) is recorded `weak_uninformative` and neither confirms nor refutes. DPR-2 capture at declared 1280 gives scale 2.0 with cross-check "insufficient" (too few lengths), so the scale rests on the declared-width ratio; a declared 1000 on a 1280 px image is refused.

Band judge: bands failures remain on the screenshot candidate (see `band_judge` per width in `shots-widths.json`); recorded, not required to pass.

### Component mode (`modules/uwre/component.py`, `tools/uwre_component.py`)

Footer of fx2 (9 nodes), scoped to `.uwre-c-c98cdd77`, rendered standalone per width and compared with the run's own capture crop:

| width | candidate pixel MAD | candidate share | blank pixel MAD | blank share |
|---|---|---|---|---|
| 375 | 4.53 | 0.6667 (6/9) | 235.155 | 0.1111 (1/9) |
| 768 | 2.356 | 0.6667 (6/9) | 236.817 | 0.1111 (1/9) |
| 1280 | 1.785 | 0.6667 (6/9) | 237.319 | 0.1111 (1/9) |
| 1440 | 1.591 | 0.6667 (6/9) | 237.462 | 0.1111 (1/9) |

Below the 0.98 box threshold at every width; 3 of 9 subtree boxes do not match within 2 px, cause not investigated. Control: the same component with an empty stylesheet scores MAD 231.681 and matches 0 boxes (gate CP-04). Host page computed styles are unchanged by the component, and an unscoped rule does change them (CP-03). Live hover on `header nav a` shows no colour change on the fixture; focus adds an outline. Active, disabled, dark scheme and reduced motion are listed unknown.

### Limits
- Selectors are tag, `#id`, `tag#id` with `:nth(k)`: acquire does not capture classes.
- UWRE-10 and UWRE-11 are DONE-WITH-LIMITS, never VERIFIED; the thresholds that matter (0.98 boxes) are not met.
- Video mode, motion and other widths than 375/768/1280/1440 are out of this plan.

## 05-03 motion (Tasks 1 to 3 complete, outcome O4 ENGINE_ASSET_BLOCKED)

Truth run `fx2`, load rows only. Sampler: rAF with style reads deferred to a MessageChannel task after the rAF batch, elements addressed by tree ordinal (not qi), 3 construction runs (median row) plus 5 holdout runs, 4 replay runs. Statistic: per row, the median RMSE of progress curves between independent samplings, aligned at progress 0.02, over the row duration; pairs with a frame gap above 60 ms at the alignment or covering under 90 percent of the window are unusable; a row needs 2 usable pairs.

- A/A (MO-01): max 0.01395, mean 0.01046 over 8 rows; bound 0.03; 0 recorded method changes.
- Replay (MO-03): max 0.02034, mean 0.01553, all 8 rows REPRODUCED (native Web Animations, fill backwards).
- Negative control (MO-04): linear easing gives 0.27123 on l16_opacity (linear deviation 0.284); 8 of 8 non-linear rows exceed 0.03.
- Settled state (MO-05): 1280 MAD with vs without motion 0.00000; the timing-reset rebuild is byte-identical to `fx2-p5-after` (14 files; rebuild-report.json compared without its out_dir field).
- Not measured (3 of 11 candidate rows): hero img scale (ordinal 12 at 49.7 ms delay) and row 15 opacity and transform. They are UNMEASURED with code SPARSE_SAMPLING: the host load average was 27 to 37 on 20 cores and frame gaps above 60 ms covered their window. Not resolved by widening any tolerance.
- Disclosed development history of the sampler before the gate (not hidden): A/A 0.054 with in-callback reads, 0.12 with one stalled run, 0.074 on row 15 with 2 usable pairs; each led to a recorded design change before MO-01 was run. A pointwise-masked variant gave 0.072 and was replaced by the pair-level rule above. These are method changes made during development, not counted in the gate's recorded `method_changes` (0).
- Deviation: precondition "hero load row in fx2 DNA" was false (acquisition wrote no load rows); load rows are discovered by sampling and written to the DNA by `uwre_motion.py measure` (11 candidate rows constructed, 8 resolved, with an `e_motion_samples` evidence row). A DNA provenance row with an empty `at` was repaired from the ledger (recorded under `dna_repairs` in motion-results.json).
- Deviation: fill is `backwards`, not `both` (with `both` the settled MAD was 0.01819 because a fitted end value such as 0.9494 persists).

Villa (`fx2v`): curl 200, acquired (4 widths, 24 assets, allowed_use owned), judge frozen, rebuilt to `rebuilds/fx2v`; 111 scroll rows, endpoints only. NOT DONE: scroll sampler, native scroll engine, gsap engine, MO-06..MO-10, classifier, UWRE-12 claim. No outcome class is claimed, and `done_status.json` is untouched.

### 05-03 Tasks 2 and 3 result (2026-12-02)
Gate file: `python3 tools/uwre_pw_shim.py tools/test_uwre_p5c.py` gives `10/11 passed, 1 blocked`, exit 3 (MO-08 BLOCKED GSAP_ASSET_MISSING, every other gate PASS). `python3 tools/uwre_motion.py --outcome UWRE-12 --expect-exit 3` prints `O4 EXPERIMENTAL`, class ENGINE_ASSET_BLOCKED, rows with code: m131_clippath, m132_clippath, m133_clippath, m72_transform, m79_transform. UWRE-12 is recorded EXPERIMENTAL in `vault/programs/uwre/done_status.json`; it is not claimed reproduced.

Measured on villa run fx2v (owned): 111 scroll rows (63 opacity, 45 transform, 3 clip-path), 48-step grid, 3 holdout sweeps at half-step offsets, 3 step-response repeats.
- Scroll sampler A/A max 0.00000 and repeat noise 0.00000 (settled values are deterministic on this page, so a zero is a measurement, not an absent figure; the discrimination evidence is the controls below). 61 rows carry a scrub lag; 5 rows are pinned (3 clip-path, 2 transform).
- MO-06 scrub control: the fixture script with authored smoothing replaced by scrub:true (2 substitutions) measured a lower step-response lag on 17 of 17 smoothed rows (e.g. m69_opacity 466 ms authored vs 47 ms none, spreads about 20 ms). Authored and control are measured back to back in the gate. An earlier version compared against the stored authored lag and failed 14 of 17 under host load average above 80; the paired design replaced it. A median-versus-spread requirement I had added was dropped as stricter than the plan; both numbers are still recorded. The gate needs at least 80 percent of smoothed rows lower.
- MO-07 native replay (CSS animation-timeline scroll(root), no JavaScript): 106 rows emitted, 5 listed UNSUPPORTED_NATIVE (pinned), 106 + 5 = 111. After the first method 9 of 106 were within 0.03; after one recorded second method (step keyframe at the active-range midpoint for the 97 failing rows) 29 are REPRODUCED and 77 are OBSERVED_NOT_REPRODUCED, max error 2.03822. Wrong-curve control (straight lines) exceeds 0.03 on 29 of 29 non-linear rows. Scrub lag is not reproduced (59 rows listed).
- Unexplained: 62 of the failing rows are two-sample once-triggered rows; many share an identical error 0.5764 under both methods, and a few exceed 1.0, which a bounded progress error should not. Cause not isolated (candidates: base transform of the rebuilt element versus the original, once-trigger timing); labelled honestly, thresholds untouched.
- MO-08: gsap and ScrollTrigger are not in the evidence store (`library_assets`), so the gsap engine was never run on the villa and the pinned rows carry GSAP_ASSET_MISSING. Its generated output was checked only with `node --check` and the scroll-listener scan on a synthetic row (MO-09); it has never been replayed.
- MO-09: generated css/js carry no scroll-event subscription and no filler tokens; the scan has both poles. Native scroll rows emit zero JavaScript. MO-10: 15 crafted cases reach O1..O5 and reject every undefined path.
- Runner fix: the gate runner previously saved a stale copy of the results file at the end and wiped evidence the gates wrote; it now merges per gate.
- Reachability: `uwre/motion` declared LIBRARY (same convention as the other Phase 5 modules). `uwre/acquire_dna` and `uwre/heal` remain orphans from before this plan.

## 05-04 video mode (UWRE-09) - measured, 5 of 11 gates PASS, 6 FAIL, UWRE-09 not claimed

Command: `UWRE_RUNS=$HOME/missions/uwre-data/runs python3 tools/uwre_pw_shim.py tools/test_uwre_p5d.py` (gates ran in groups under host load 45-65; results merged in `video-gates.json`). Fixture: owned Inmobiliaria template, class O4, route MEASURE, recorded at 1280x900 into `uwre-data/video/t2` (outside git; sha256 in truth.json). The screenshot-mode truth run is fx2; the pipeline never reads it.
Deviation from the plan text: viewport 1280x900 instead of 1280x720 (the 720 recording gave page height 2913 against fx2's 3410; the motion sampler and fx2 are 900 high). Recorded in a comment in `video.py`.

| Gate | Result | Measured |
|---|---|---|
| VID-01 record/probe/route | PASS | class O4, route MEASURE, 4 videos 30 fps, decoded == packets, media untracked |
| VID-02 hostile input | PASS | truncated, text and empty files rejected; valid control accepted. The first run FAILED: a half file with an intact index was accepted; fixed by comparing the declared frame count with the decoded count |
| VID-03 perspective quad | FAIL | quad found, rectified-vs-plain MAD 3.95, wrong-quad control 14.21, but max corner error vs the recorded quad 17.82 px (tol 2.0) |
| VID-04 plateaus | PASS | 5 plateaus, 5 stops in the truth schedule |
| VID-05 scroll offsets | FAIL | offsets 492, 600, 600, 710 vs truth 600, 600, 600, 710: first step off by 108 px (tol 2.0); the other three exact |
| VID-06 height and fixed overlay | FAIL | stitched height 3302 vs 3410 (delta 108, frozen tol 4.0); synthetic header detected (top 64), no-fixed control 0/0, so both controls fired; the failure is the same 108 px |
| VID-07 beats blank | FAIL | pixel MAD 48.5 vs blank 114.8 (beats); tolerance_share 0.0000 vs blank 0.0098 (does NOT beat); site text only U+2588 |
| VID-08 sway | FAIL | camera amplitude [7.56, 42.0] vs known [6.0, 4.0]; no-sway control reads [0, 0]; offsets differ from the no-sway recording by up to 111 px |
| VID-09 UI rows | FAIL | 3 rows recovered, 0 within 66.7 ms of truth; emitted True (listed unemitted 2) |
| VID-10 routing | PASS | O1..O4 MEASURE, O5 BLOCKED_NOISY, UNCLASSIFIED stops, through the real 05-03 classifier |
| VID-11 mobile | PASS | widths 375, 768 only behind `--infer-mobile`, all facts inferred, separate score_inferred field, text only U+2588 |

Findings:
- Frame-recovered scroll offset for step 0 -> 1 is 492 against a true 600: the hero parallax and reveal animations move content during the overlap, so pixel overlap measures less than the scroll. This is not fixable from pixels with the current estimator and it is why VID-05/06 fail; no tolerance was widened.
- The page entrance has about 18 distinct screencast frames in 3.5 s, so entrance rows (VID-09) recovered from frames are coarse; the hero title is inside an image block of the geometry stage and had to be found from the entrance frames (`motion_boxes`). The burnt-in rAF counter removes the clock jitter (screencast latency -56..+593 ms), but the timing bound of two frame periods is not met.
- Quad finding on dark-hero frames needed a morphological close and convex hull; 7 of 331 frames of the perspective variant stay unresolved and take the previous quad. The 17.8 px corner error and the 42 px sway y amplitude suggest the quad boundary is still unstable on dark frames; not diagnosed further.
- Not done: the shifted-truth negative control of VID-09, a synthetic rigid-page control for VID-05, `video-1280.json` may be missing (see summary), regression re-run results below.
- Regression after the shots.py source parameter: tools/test_uwre_p4.py exit 0, test_uwre_p5.py 18 PASS exit 0, test_uwre_p5b.py 18 PASS exit 0 (run through the pw shim).

## 05-05 claims, variants, phase close (UWRE-09 EXPERIMENTAL)

Commands (all with `UWRE_RUNS=$HOME/missions/uwre-data/runs`, through `tools/uwre_pw_shim.py`):
- `tools/uwre_video.py run t2/plain.mp4 --truth t2/truth.json --infer-mobile` exit 0 (the first attempt crashed: run id was deterministic and collided with the 05-04 run; fixed by a time suffix). It wrote `video-1280.json`: 1280 candidate pixel MAD 48.481, tolerance_share 0.0000; blank page measured tolerance_share 0.0098 and pixel MAD 114.844. Tool sentence: "does not beat a blank baseline on every measure"; `beats_blank` false, so the phrase "beats a blank baseline, below threshold" is NOT used.
- `tools/test_uwre_p5d.py --only V-UWRE-P5D-VID` exit 1, 8/14: PASS 01, 02, 04, 10, 11, 12, 13, 14; FAIL 03, 05, 06, 07, 08, 09 (same six as 05-04, nothing loosened).
- 05-03 class O4, route MEASURE (stored results, real classifier). UWRE-12 status EXPERIMENTAL.

Variants (`video-variants.json`, each beside its own blank baseline pixel MAD 114.844, tolerance_share 0.0098): plain-perspective candidate pixel MAD 47.077, tolerance_share 0.0, beats_blank false, UI motion MEASURED with 0 rows recovered; plain-crf30 pixel MAD 48.801, tolerance_share 0.0, beats_blank false, UI rows recovered (start 177/310/310 ms, duration 3533/2717/1783 ms) against truth rows starting 344..1110 ms with durations 950..1250 ms. Match level null for both. Neither variant is hidden or penalised.

Real sample: UNVERIFIED, reason `no filmed-screen sample supplied through UWRE_REAL_VIDEO`. Phone recording in the fixture reference folder, information only: sha256 79dff8eeb253b31838d83fee306d4c4c575781f62df11c27cee6b12a25d8fa0c (path only in the gate detail). No media in git.

One change of method and rerun per failing gate (experiment scripts, not kept as pipeline code; measured on the plain/perspective/sway recordings in `uwre-data/video/t2`):
METHOD-CHANGE V-UWRE-P5D-VID-03: score the per-series median quad instead of a single frame: corner error 3.2 px (single frame 17.8; tol 2.0 unchanged); per-frame error percentiles 5/50/95/100 = 3.0/17.8/166.7/166.7 px. Still above tolerance, gate not changed.
METHOD-CHANGE V-UWRE-P5D-VID-05: offsets from settled stills (last frame of each plateau pair) instead of the first frame after the jump: step 0 stays 491.99 (same for the first post-jump frame). A direct overlap check at 492 vs 600 gives mean abs diff about 10-13 vs 16-35 on the first 300 rows, i.e. the hero content really moved about 492 px on screen (parallax factor about 0.18); pixels alone cannot recover the rigid 600 px for this step. Unchanged FAIL.
METHOD-CHANGE V-UWRE-P5D-VID-06: same cause as VID-05 (108 px lost in step 0 gives 3302 vs 3410); the stitching method change is the VID-05 one. Unchanged FAIL.
METHOD-CHANGE V-UWRE-P5D-VID-07: tolerance_share depends on the stitched geometry (108 px shift moves every box below the hero); no independent method exists without the VID-05 offset, so the gate was rerun in the same run and gives 0.0000 vs 0.0098. Unchanged FAIL.
METHOD-CHANGE V-UWRE-P5D-VID-08: median filter (kernel 5, 9, 15) on the camera channel: y amplitude 41.88, 41.88, 41.88 vs known 4.0 (unfiltered 42.0). The quad finder is unstable on frames where page content changes (corner deviation 50/90/100 percentile 10/159/168 px), a bias not a noise problem. Unchanged FAIL.
METHOD-CHANGE V-UWRE-P5D-VID-09: progress-mask threshold 25 -> 12: 2 rows recovered (start 177 and 77 ms, duration 3533 and 2950 ms) vs truth durations 950..1250 ms; about 18 distinct frames in the entrance cannot resolve the 66.7 ms bound. Unchanged FAIL.

UWRE-09 claim: derived by `tools/uwre_video.py --claim UWRE-09 --expect-exit 1 --write` from hash-current VID entries (see gate CLM-01); status EXPERIMENTAL, UI motion NOT CLAIMED, VERIFIED unavailable.

## Phase 5 summary
Statuses (equal to done_status.json): UWRE-09: EXPERIMENTAL (route MEASURE, class O4, UI motion not claimed); UWRE-10: DONE-WITH-LIMITS (05-02); UWRE-11: DONE-WITH-LIMITS (05-02); UWRE-12: EXPERIMENTAL (class O4 ENGINE_ASSET_BLOCKED, 05-03). Phase VERIFICATION: gaps_found.
Residual before and after (05-01): fx2 pixel MAD at 1280 8.244 to 1.248; the pinned-gallery lead was falsified in 05-01 and its measured cause is recorded there.
Per-mode numbers beside their blank baselines: video 1280 pixel MAD 48.481 vs blank 114.844, tolerance_share 0.0000 vs 0.0098 (does not beat); perspective 47.077 and crf30 48.801 likewise; screenshot and component numbers are in 05-02.
Real filmed-screen sample: UNVERIFIED (no filmed-screen sample supplied through UWRE_REAL_VIDEO).
Open limits: no OCR, geometry-only output, mobile inferred, one fixture, six video gates failing.
