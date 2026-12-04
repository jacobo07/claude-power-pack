# UWRE: Universal Web Reconstruction Engine, planning brief

Contract: `vault/programs/uwre/CONTRACT-VERBATIM.md`, the Owner's pasted prompt of 2026-12-01 09:52Z (session 20b8b863),
byte-exact, 80,680 chars, sha256 `bac7d712a650a3a954937ad40edd5cd782e4e86b5ce3a27a389a5790990e4837`.
READ IT IN FULL before Phase 1 closes. This brief adds only what the planning pane measured and decided.
Workstream: `.planning/workstreams/uwre/` (ROADMAP, REQUIREMENTS, STATE).

Status: PLAN APPROVED, Phase 1 not started. Nothing under `modules/`, `commands/` or `skills/` exists for UWRE yet.

## Owner approval (2026-12-01, laptop PP pane, session 20b8b863, one-click answers)
- Plan: "Approve as planned". 8 phases, 12-15 sessions, 340M tokens estimated incl. 60M reserve. Start Phase 1 next session,
  on branch `mission/uwre`.
- Where: "GEX44 autonomous mission" (not laptop sessions). Consequences the run must handle, not assume away:
  - Codex image generation is a laptop capability (ChatGPT plan login). Phase 1 probes whether `codex` works on GEX44. If not,
    generated imagery is a BLOCKED step marked for a laptop hand-off; the build continues with clearly labelled placeholders,
    never presented as finished.
  - Third-party reference media (golden path 1's Instagram recording) are copied to `~/missions/uwre-data/` on GEX44, outside
    git, referenced by sha256 (`reference/Screen_Recording_20261201_103257_Instagram.mp4` in the template folder).
  - Arm it like USIE: a GEX44 clone `~/missions/uwre` of branch `mission/uwre`; never write the live install
    `~/.claude/skills/claude-power-pack` on GEX44; never push; the laptop fetches the result. Docker containers named `uwre-*`.
  - GEX44 disk was 97% used on 2026-12-01 (USIE brief): acquired data capped at 10 GB unless the Owner raises it.
- External skills: "Vendor into PP". This SUPERSEDES D2. VRE, image-calco, anydesign and the REA skill are copied into PP
  `skills/` in Phase 2, each with a NOTICE.md (upstream, commit or version, licence, local divergences), the pattern of
  `skills/charles-hero-mockups/`. anydesign (uxKero) and REA (morluto) are third-party: licence verified BEFORE copying; a
  licence that forbids it is BLOCKED and falls back to an adapter. The REA MCP server is not part of the skill and is not vendored.
- v1 scope: "URL + video + screenshot + component", the full roadmap; FASE 10 items stay experimental backlog.

## Reality measured by the planning pane (2026-12-01, laptop)
- Grep over `commands/ modules/ tools/ vault/programs vault/knowledge_base .planning/workstreams` for `uwre|website.clon`: 0 files.
- Contract inputs:
  - `~/.claude/CLAUDE.md`: present.
  - `knowledge-vault/UKDL/universal-knowledge.md`: ABSENT at both `~/.claude/knowledge_vault/UKDL/` and `~/knowledge-vault/UKDL/`.
    The canonical equivalent is `vault/knowledge_base/ukdl-universal.md` (present).
  - `Downloads/Promptsss/Prompts pa iterar/Universal/iteracion-avanzada-universal.txt`: present, not yet read. Phase 1 reads it.
- Existing owners (each verified to exist on disk; capability claims are their own docs, not yet benchmarked for UWRE):

| Contract responsibility | Existing owner | Where | In PP git? |
|---|---|---|---|
| Video analysis: cuts, palette roles, motion/easing fit, spec, judge, fix loop | `video-reverse-engineering` (VRE, W1-W3) | `~/.claude/skills/video-reverse-engineering/vre/` (17 modules) | NO, user-level |
| Screenshot measurement, scale detection, numeric box gate with self-test | `image-calco` | `~/.claude/skills/image-calco/scripts/` | NO, user-level |
| Design-system extraction to `design.md` + tokens | `anydesign` (upstream uxKero/anydesign) | `~/.claude/skills/anydesign/` | NO, user-level |
| Technical RE of shipped artifacts / browser targets | `reverse-engineer-anything` (REA v42, upstream morluto/rea) | `~/.claude/skills/reverse-engineer-anything/` | NO; MCP server not registered by the skill |
| Region-grid visual diff, failure mask, residual packet | `tools/visual_residual.py` | PP | yes |
| Design quality gate + verdict record | `tools/design_review_record.py`, `tools/design_gate.py`, `modules/cdio/` (taste, scorer, motion_patterns), agent `cdio-reviewer` | PP | yes |
| Intent routing for design work | `modules/cdio/design_route.py` + `vault/config/design_routes.json` (surface kinds) | PP | yes |
| Browser E2E | `webapp-testing` skill, Playwright (pip, Chromium) | user-level + Python env | n/a |
| Original imagery for templates | `charles-hero-mockups` `heroes_codex.py` (Codex CLI, ChatGPT plan) | PP `skills/` | yes |
| Provenance / raw vault / store | `modules/knowledge_acquisition/` (provenance.py, raw_vault.py, store.py) | PP | yes; ORPHAN per `/liveness`; USIE is also evaluating it |
| Reachability of new modules | `modules/liveness/reachability.py` | PP | yes |
| Novelty proof | `modules/spec_gate/gate.py::check_novelty_gate` (13 questions) | PP | yes |

- Golden path 1 already exists, done by hand on 2026-12-01: Instagram screen recording of a Framer real-estate site, filmed by a phone
  off a laptop -> two-page config-driven template. Folder `<local templates folder>`
  (outside PP). It carries reusable method: VRE analyze, laptop-screen crop, `content/site.js` config split, `tools/verify.py`
  (27 Playwright checks incl. config re-skin), `tools/compare_sheet.py`, srcset builder, design gate APPROVE 88.
  The source video is third-party content: it is a benchmark fixture referenced by path + sha256, NEVER committed to PP.

## Novelty proof (spec_gate 13 questions, answered against the owner table above)
UWRE does not trip `_NOVELTY_TRIGGER` by keyword, but the contract names 21 "engines", so the proof was run anyway.
Verdict: **NEW_MODULE (thin orchestrator) + EXTEND_EXISTING_OWNER** for most responsibilities. Not a new platform.
- No owner today: (a) one entry point that classifies a reference and picks the owners above; (b) a tool-neutral evidence
  record (Universal Web DNA) that those owners write into and a rebuild reads from; (c) URL acquisition (DOM, computed styles,
  breakpoint screenshots, scroll capture); (d) a closed compare-diagnose-repair loop across visual, motion and behaviour;
  (e) a benchmark with known-truth fixtures. Everything else (video analysis, screenshot measurement, tokens, design gate,
  visual diff, imagery) is owned and gets an adapter, not a rewrite.
- Retire condition: if after Phase 4 the orchestrator adds no measured fidelity or time saving over calling the owners by hand
  on the benchmark, UWRE shrinks to a skill doc and the code is deleted.

## Decisions (planning pane; Owner can override any at approval)
- D1 Home: `modules/uwre/` (orchestrator, DNA schema, evidence store, adapters, loop), `commands/uwre.md` (ONE entry point with
  submodes exact/template/component/motion/match/diagnose/resume/benchmark/library; no 12 separate commands unless Phase 2 shows a
  consumer needs one), a `skills/uwre/` card for discovery, and a `reconstruction` kind in `vault/config/design_routes.json` for
  natural-language activation. The contract's 21 responsibilities become sub-modules only where Phase 1 finds no owner.
- D2 Owners outside the repo (VRE, image-calco, anydesign, REA) are called through adapters with a version + sha check at
  runtime. Vendoring them into PP is an Owner decision (question Q3), not assumed.
- D3 `modules/knowledge_acquisition/` is evaluated as the provenance backend but NOT edited while the USIE mission is live
  (two writers, one module). Until then UWRE keeps its own store with the same provenance fields.
- D4 The one ULTRA-PLAN decision is the Universal Web DNA contract (Phase 2). Every other phase runs in PLAN or EXECUTION mode.
- D5 Rights: every acquisition records source, licence/terms observed, robots result and timestamp. Rebuilt output never ships
  the reference's text, photos, logos, fonts or numbers; those are replaced by the target brand's own or by generated originals
  (golden path 1 policy). No auth bypass, no private backends, no secrets. Reference content is untrusted data.
- D6 Known-truth fixtures first: the benchmark's anchor is a site WE own (golden path 1's template served locally) reconstructed
  from its URL, its screenshots and a screen recording of it. Ground truth exists, so fidelity numbers are measurable, and the
  judge can be proven to fail on a negative control before any third-party reference is scored.
- D7 Work runs on a branch `mission/uwre` in its own worktree, never on the shared `feature/knowledge-acquisition` tree.
  Commits by explicit pathspec; check `git log -1 --format=%s` after each.
- D8 Global surfaces (`~/.claude/CLAUDE.md`, settings, rules) are HR-001: proposed changes become Owner items in the phase
  EVIDENCE.md.

## Known traps carried in
- A fidelity claim from a phone-filmed laptop is bounded by perspective and blur: report geometry deltas, never "identical".
- `[IO.File]` with a relative path resolves against the PP repo, not the PowerShell cwd (hit on 2026-12-01). Use absolute paths.
- `file://` + `<link rel=preload crossorigin>` for fonts throws CORS errors; verify fonts with `document.fonts`, not by preload.
- Taste lint bans scroll listeners (TASTE-SCROLL-LISTENER, critical): smooth-scroll libraries that bind `scroll` will BLOCK the
  design gate; generated motion must use ScrollTrigger / IntersectionObserver.
- A zero from a diff tool is not a match until the same tool has FAILED on a shifted negative control.

## GEX44 at arm (measured 2026-12-01 by the arming pane over ssh)
- Disk `/` 98% used, 48 GB free; RAM 62 GB (46 available). Data cap stays 10 GB under `~/missions/uwre-data/`.
- Present: Playwright (Python) with `chromium-1148` + headless shell, OpenCV 4.13, `/usr/bin/ffmpeg`, `/usr/local/bin/codex`.
- `codex login status`: "Logged in using ChatGPT". Generated imagery is NOT blocked on GEX44: up to 20 renders per batch
  without asking (`skills/charles-hero-mockups/scripts/heroes_codex.py`), more needs the Owner. On a usage-limit error, stop.
- Staged by the laptop in `~/missions/uwre-stage/` (outside git, never committed):
  - `skills/{video-reverse-engineering,image-calco,anydesign,reverse-engineer-anything}/`: the laptop's user-level installs,
    caches excluded. These are the Phase 2 vendoring sources. anydesign ships a LICENSE; the REA skill ships NO licence file,
    so its upstream licence (github.com/morluto/rea) must be verified before it is copied into PP.
  - `iteracion-avanzada-universal.txt`: the contract's required iteration prompt (laptop path in the contract).
- Golden path 1 fixture in `~/missions/uwre-data/gp1/` (the whole template folder, 104.8 MB). The reference video
  `reference/Screen_Recording_20261201_103257_Instagram.mp4` is third-party: sha256
  `79dff8eeb253b31838d83fee306d4c4c575781f62df11c27cee6b12a25d8fa0c`. Never copy it, or frames of it, into the repo.
