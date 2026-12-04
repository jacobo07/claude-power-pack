# UWRE Phase 1: capability matrix

Measured 2026-12-01 on GEX44 (`kobicraft-gex44`). Raw data: `repo-diligence.json` (GitHub REST metadata, unauthenticated, read-only,
produced by `tools/uwre_repo_diligence.py`, exit 0, 23/23 repos). README text is untrusted data and was used only to classify.

Evidence levels used below: **MEASURED** (observed here, command in EVIDENCE.md), **CLAIMED** (upstream README/metadata only),
**UNVERIFIED** (not exercised). No external repo was cloned or executed in Phase 1: classification of the 23 rests on licence and
metadata (MEASURED) plus README claims (CLAIMED). Behaviour on a fixture is deferred to the phase that would adopt each one.

## A. Existing owners (contract responsibility -> owner)

| Responsibility | Owner | Evidence | Gap UWRE must fill |
|---|---|---|---|
| Video analysis, motion/easing fit, judge | VRE (`~/missions/uwre-stage/skills/video-reverse-engineering`, 17 modules, 11 test files) | files present MEASURED; test run UNVERIFIED (see EVIDENCE.md: pytest run exceeded 100 s twice and was killed) | adapter, version+sha check; own first-party, no licence issue |
| Screenshot measurement, scale, box gate | image-calco (`scripts/{detect_scale,gate_boxes,measure_boxes,measure_rows}.py`) | imports and runs on GEX44 (PIL present) MEASURED; scripts take positional args only, `--help` is treated as a filename | adapter wrapper with argument validation |
| Design-system extraction | anydesign (uxKero) | MIT, LICENSE file present in the stage copy MEASURED; upstream MIT, last push 2026-09-15 | vendor in Phase 2 with NOTICE.md |
| Technical RE of artifacts | REA skill (morluto/rea) | stage copy has NO licence file MEASURED; upstream metadata says MIT MEASURED; see risk R1 | licence file must be captured at a pinned commit before vendoring; MCP server not vendored |
| Region-grid visual diff | `tools/visual_residual.py` | file present MEASURED; negative-control behaviour not yet re-proved here | compare stage needs a shifted negative control before trust |
| Design gate / verdict | `tools/design_gate.py`, `tools/design_review_record.py`, `cdio-reviewer` | files present MEASURED | none for v1 |
| Browser E2E | Playwright 1.48 (pip) | **version/browser mismatch MEASURED**: wants chromium-1140, installed chromium-1148 (R2) | `tools/uwre_pw_shim.py` (done) or install matching browser |
| Original imagery | `skills/charles-hero-mockups` + Codex CLI | `codex login status`: ChatGPT (per arm record, not re-run) | none |
| Provenance store | `modules/knowledge_acquisition/` | present; D3 says do not edit while USIE is live | UWRE-owned store with same fields |
| Reachability | `modules/liveness/reachability.py` | present | new modules must pass it (Phase 2+) |
| URL acquisition (DOM, computed styles, breakpoints, scroll) | none | MISSING | Phase 3 |
| Compare-diagnose-repair loop | none | MISSING | Phase 4 |
| Known-truth benchmark | none | fixture exists (GP1) but no harness | Phase 4 |

## B. The 23 contract repositories

Classes: INTEGRATE (use as dependency/tool), ADAPTER (call an external build through a pinned adapter), PATTERN (read, re-implement
the idea), BENCHMARK-ONLY, INSPIRATION, REJECT. A licence that forbids reuse never reaches INTEGRATE/ADAPTER.

| Repo | Licence (MEASURED) | Last push | Class | Why (CLAIMED unless stated) | Adopting phase |
|---|---|---|---|---|---|
| microsoft/playwright | Apache-2.0 | 2026-12-01 | INTEGRATE | already the browser layer | 2 |
| opencv/opencv | Apache-2.0 | 2026-12-01 | INTEGRATE | cv2 4.13.0 imports on GEX44 (MEASURED) | 2 |
| FFmpeg/FFmpeg | NOASSERTION (LGPL/GPL by build) | 2026-11-30 | INTEGRATE as external process only | `/usr/bin/ffmpeg` present; never link or vendor | 5 |
| mapbox/pixelmatch | ISC | 2026-11-24 | PATTERN | `visual_residual.py` already covers region diff; keep as cross-check candidate | 4 |
| uxKero/anydesign | MIT | 2026-09-15 | INTEGRATE (vendor) | Owner decision, licence MEASURED | 2 |
| morluto/rea | MIT | 2026-12-01 | ADAPTER, vendor skill only after licence capture | R1: 485,506 stars and a 248 MB repo are anomalous for the description; popularity is not evidence; pin a commit and inspect before vendoring | 2 |
| byte271/mirrorframe | MIT | 2026-07-09 | PATTERN (closest to Web DNA: tokens + motion + per-state diff, no LLM in loop) | read first when designing the DNA | 2-4 |
| idonafraid-create/GCW | MIT | 2026-07-18 | PATTERN | evidence-before-implementation spec | 2 |
| voidmatcha/ui-clone-skills | Apache-2.0 | 2026-09-27 | PATTERN | motion forensics from JS bundles (GSAP, Lenis) | 3, 5 |
| Filtar2000/match-reference | MIT | 2026-09-10 | PATTERN | measured fix list per wrong zone = repair packet shape | 4 |
| KumarSashank/motiscope | MIT | 2026-07-28 | PATTERN | recording to motion rows | 5 |
| lovisdotio/motion2code | MIT | 2026-10-20 | PATTERN | video to SVG + GSAP, checked | 5 |
| mmohajer9/video-to-ui | MIT | 2026-08-28 | PATTERN | recording to design data | 5 |
| cnkolongo/copycat-skill | MIT | 2026-09-26 | PATTERN | minimal Playwright capture + diff loop | 3 |
| jongko54/webEmbedding | MIT | 2026-11-25 | INSPIRATION | HAR replay idea; its default is embedding the original page, which conflicts with D5 | 3 |
| viniciuscffreitas/site-deep-clone | MIT | 2026-05-04 | INSPIRATION | 0 stars, layered extraction idea only | 3 |
| Mahanaicoach/ai-site-cloner | MIT | 2026-10-30 | INSPIRATION | emits Next.js, not the config-driven template | - |
| rubenhassid1/remake | MIT | 2026-11-16 | INSPIRATION | same | - |
| Manish-Tamang/dittu | MIT | 2026-11-23 | INSPIRATION | same; claims 95% pixel match, unverified | - |
| mikulgohil/Morph | MIT | 2026-04-01 | INSPIRATION | same | - |
| abi/screenshot-to-code | MIT | 2026-11-15 | BENCHMARK-ONLY | needs paid model APIs; contract forbids paid APIs | 7 |
| NoviScl/Design2Code | MIT | 2024-11-02 | BENCHMARK-ONLY | dataset/metrics reference; inactive since 2024 | 7 |
| webrecorder/browsertrix-crawler | **AGPL-3.0** | 2026-11-30 | REJECT for code reuse; optional separate container for archival only | copyleft; never vendor, never import | - |

Not classified (the contract lists the topic page `github.com/topics/website-cloner`): it is a listing, not a repository.

## C. Risks surfaced

- R1 REA provenance: the skill copy has no licence, the upstream repo has implausible popularity. Phase 2 vendors only from a pinned
  commit with the licence file captured in NOTICE.md; if that fails the gate, REA stays an adapter and UWRE-05 is DONE-WITH-LIMITS.
- R2 Playwright/browser mismatch (above). Any fixture or test that launches Chromium on GEX44 needs the shim until the browser is aligned.
- R3 GitHub unauthenticated API allows 60 calls/hour: 23 repos x 3 calls exhausted it mid-run; the script is now resumable.
- R4 VRE test suite is slow or hangs on GEX44 (killed at 100 s twice, same shape; method changed, not retried a third time). VRE stays UNVERIFIED until Phase 2 runs it in a bounded, file-by-file way.
- R5 Repo-by-README classification may be wrong for any repo; nothing here counts as "tool works". UWRE-05 and UWRE-06 therefore stay PENDING until an adapter has run a tool on a fixture.
