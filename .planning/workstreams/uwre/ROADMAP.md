# Roadmap: Universal Web Reconstruction Engine (UWRE), workstream `uwre`

Plan of record: the Owner's mission prompt of 2026-12-01 (`/cpp-gsd-long`), verbatim in `vault/programs/uwre/CONTRACT-VERBATIM.md`.
Reality scan, owner table, novelty proof and decisions D1..D8: `vault/programs/uwre/MISSION.md`. Read both before Phase 1 closes.

The contract's 12-phase order (FASE 0-11) is "orientativa". This roadmap reorders it by dependency and ROI into 8 phases:
FASE 7 (accumulated intelligence) and FASE 9 (autonomous loops) are folded into Phases 4 and 7, because a loop and its learning
cannot be judged before the benchmark exists. FASE 10 (WebGL, canvas, shaders, fusion, historic webs) is EXPERIMENTAL backlog,
activated only by evidence. Completion condition: REQUIREMENTS.md (the contract's DEFINITION OF DONE GLOBAL, 41 items).
UNKNOWN, INCONCLUSIVE, BLOCKED and UNVERIFIED are never PASS.

## Operating constraints (every phase)
- Branch `mission/uwre` in a dedicated worktree. Commit by explicit pathspec, micro-commits per sealed unit, never `.pyc`.
- No paid APIs. Codex image renders (ChatGPT plan) up to 20 per batch without asking; more needs the Owner's yes.
- Reference sources: public or authorised only; robots and terms recorded; no auth bypass, no secrets, no private backends.
  Third-party reference media (videos, screenshots) live outside git, referenced by path + sha256.
- External repos from the contract list: inspected before running, run isolated (own venv / container named `uwre-*`),
  version-pinned, licence recorded. Non-commercial or unknown licences are benchmark-only or rejected.
- Never ask the Owner mid-phase: write the blocker into the phase EVIDENCE.md, mark the step BLOCKED, continue.
  Two identical failures mean a change of method (Regla 12). Three consecutive phase-gate failures stop the run (HR-ONESHOT-003).
- Each phase ends with `phases/NN-*/EVIDENCE.md` (commands, exit codes, verdicts) and an updated `RESUMPTION_FILE.md`.
- New modules pass `python modules/liveness/reachability.py`. New tests get a V-UWRE-* gate in `tools/test_uwre.py`.

## Phases

| # | Phase | Mode | Sessions (est.) | Tokens (est.) | Depends on |
|---|---|---|---|---|---|
| 1 | Discovery, capability matrix, executable done-gate | PLAN | 1-2 | 25M | - |
| 2 | Foundations: Web DNA contract, evidence store, adapters, `/uwre` entry | ULTRA (DNA) + EXEC | 2 | 45M | 1 |
| 3 | URL-to-website golden path | EXEC | 2 | 40M | 2 |
| 4 | Self-healing fidelity loop + first benchmark | PLAN | 2 | 45M | 2, 3 |
| 5 | Video, screenshot and component golden paths | EXEC | 2 | 45M | 2, 4 (parallel with 6) |
| 6 | Template factory + component library | EXEC | 1-2 | 30M | 3 (parallel with 5) |
| 7 | Benchmark expansion, accumulated intelligence, one learning cycle | PLAN | 1-2 | 30M | 4, 5, 6 |
| 8 | Hardening: reality gate, fresh-agent test, ratchet, UKDL, handoff | EXEC | 1 | 20M | all |
| | Reserve for uncertainty and repair (released per phase on evidence) | | | 60M | |
| | **Total** | | **12-15** | **340M** | |

Budget basis, stated so it can be checked: these are estimates, not measurements. The comparable is USIE (9 phases, armed at
240M on 2026-12-01). UWRE carries heavier phases (browser capture, video, image generation, multi-agent review), hence +40%.
Golden path 1 took one long session with one compaction. Phase 1 records the first measured per-phase spend; every later
phase estimate is re-derived from it. A phase that exceeds 1.5x its estimate stops and reports before drawing on the reserve.

- [x] **Phase 1: Discovery** (DONE-WITH-LIMITS 2026-12-01, see `phases/01-discovery/EVIDENCE.md`) - read the iteration prompt and `ukdl-universal.md`; due diligence of the 25 contract repos
  (existence, licence, last activity, real behaviour on one fixture where cheap) classified as integrate / adapter / pattern /
  benchmark-only / inspiration / experimental / reject; capability matrix vs the owner table; the 41 DoD items as one runnable
  checker (`tools/uwre_done_gate.py`, first honest run mostly FAIL/UNKNOWN); baseline: golden path 1 re-run timed and scored.
- [x] **Phase 2: Foundations** (DONE-WITH-LIMITS 2026-12-01, see `phases/02-foundations/EVIDENCE.md`) - ULTRA decision: the Universal Web DNA schema (layout, tokens, typography, assets, motion rows,
  behaviour, breakpoints; every field carries observed / inferred / unknown + evidence pointer + confidence), versioned and
  validated; evidence store (run dir, content-addressed assets, provenance, resume state); adapters for VRE, image-calco,
  anydesign, visual_residual, Playwright, design gate (version-checked); `/uwre` command + skill card + `reconstruction`
  route kind; source classifier (URL / video / screenshots / component / project) with coverage map.
- [x] **Phase 3: URL-to-website** (DONE-WITH-LIMITS 2026-12-01, see `phases/03-url-to-website/EVIDENCE.md`) - reproducible acquisition (DOM snapshot, computed styles, fonts in use, breakpoint
  screenshots, scroll recording, network asset list, robots/terms record); DNA from URL; rebuild into the config-driven
  template pattern; validated against the known-truth fixture (our own template served locally) before any third-party URL.
- [x] **Phase 4: Self-healing fidelity loop** (DONE-WITH-LIMITS 2026-12-01, see `phases/04-self-healing-loop/EVIDENCE.md`) - compare (visual_residual grid + image-calco boxes + VRE motion timing +
  DOM/behaviour checks), diagnose into a repair packet, repair, re-verify by an independent reviewer (cdio-reviewer), detect
  regressions; capped 2-5 rounds with stall detection; judge frozen before the first candidate and proven to fail on a
  negative control. First benchmark: known-truth fixture x {URL, screenshots, recording}.
- [x] **Phase 5: Video / screenshot / component** (DONE-WITH-LIMITS, gaps_found: UWRE-09, UWRE-12 EXPERIMENTAL) - golden path 1 codified: perspective crop of a filmed screen, frame
  extraction, motion rows to GSAP/ScrollTrigger, mobile marked inferred; screenshot path via image-calco scale detection;
  single-component mode. Each mode scored on the benchmark.
  Executed 2026-12-02, verification gaps_found (not ticked): UWRE-09: EXPERIMENTAL; UWRE-10: DONE-WITH-LIMITS; UWRE-11: DONE-WITH-LIMITS; UWRE-12: EXPERIMENTAL. Plans 05-01 to 05-05 below.
- [x] **Phase 6: Template factory + library** - content/structure split (`site.js` pattern), re-skin test as a gate,
  extracted components with provenance and licence, reuse validated by rebuilding a second brand from the library alone.
- [x] **Phase 7: Benchmark and accumulated intelligence** (DONE-WITH-LIMITS 2026-12-02) - holdout fixtures (at least one per mode, one never seen while
  tuning), cost and autonomy metrics (Owner interventions per run), tool-selection learning; ONE learning cycle with its
  promotion rule fixed before the result; UKDL entries for every incident.
- [x] **Phase 8: Hardening and handoff** (DONE-WITH-LIMITS 2026-12-02, see `phases/08-production-reality/08-VERIFICATION.md`) - Production Reality Gate on the declared scope, fresh-agent test (a new session
  reconstructs a holdout from `/uwre` alone), liveness clean, constitutive baseline ratchet with one inheritance test,
  meta-analysis, residual backlog by ROI, final done-gate run on a clean tree, handoff block.

## Phase Details

### Phase 1: Discovery
**Goal**: evidence-based capability matrix (existing owners + the 25 contract repos, licence and real behaviour), the 41 done items as a runnable checker `tools/uwre_done_gate.py`, golden path 1 baseline measured. Requirements UWRE-05, UWRE-06, UWRE-22. Depends on nothing.

### Phase 2: Foundations
**Goal**: Universal Web DNA schema (ULTRA decision), evidence store with provenance and resume, the four skills vendored with NOTICE.md (licence first), adapters, `/uwre` entry + skill card + `reconstruction` route kind, source classifier. Requirements UWRE-01..04, 07, 17, 18, 21, 23..25, 32. Depends on 1.

### Phase 3: URL-to-website
**Goal**: reproducible URL acquisition and a rebuild into the config-driven template pattern, proven first on the known-truth fixture. Requirements UWRE-08, UWRE-12, UWRE-22. Depends on 2.

### Phase 4: Self-healing fidelity loop
**Goal**: compare, diagnose, repair, independent re-verify, regression detection, capped rounds; judge frozen and proven to fail on a negative control; first benchmark. Requirements UWRE-13..16, 27, 28. Depends on 2, 3.

### Phase 5: Video, screenshot and component
**Goal**: golden path 1 codified (filmed-screen crop, frames, motion rows), screenshot path via image-calco, single-component mode, each scored on the benchmark. Requirements UWRE-09..12. Depends on 2, 4.
Status 2026-12-02: executed, VERIFICATION gaps_found. UWRE-09 EXPERIMENTAL (VID-03,05,06,07,08,09 fail), UWRE-10 DONE-WITH-LIMITS, UWRE-11 DONE-WITH-LIMITS, UWRE-12 EXPERIMENTAL (class O4).
Plans: 05-01 residual, pseudo-element repair, band judge; 05-02 screenshot and component modes; 05-03 motion measurement and UWRE-12 claim; 05-04 video pipeline and gates VID-01..11; 05-05 variants, claim tool, docs, phase close.

### Phase 6: Template factory and component library
**Goal**: content/structure split, re-skin gate, components with provenance and licence, second-brand rebuild from the library alone. Requirements UWRE-19..21. Depends on 3.

### Phase 7: Benchmark and accumulated intelligence
**Goal**: holdout fixtures per mode, cost and autonomy metrics, tool-selection learning, one learning cycle with its rule fixed in advance, UKDL entries. Requirements UWRE-28..31, 35. Depends on 4, 5, 6.

### Phase 8: Hardening and handoff
**Goal**: Production Reality Gate, fresh-agent test, liveness clean, baseline ratchet with an inheritance test, meta-analysis, residual backlog, final done-gate run on a clean tree. Requirements UWRE-24, 26, 33, 34, 36..41. Depends on 1-7.

## Agent distribution
- Main pane: orchestration, ULTRA decision, integration, gates. At most 2 subagents in parallel (global rule).
- Sonnet subagents: repo due diligence (Phase 1), fixture capture, doc passes. Opus: DNA contract review, final code review.
- Independent judges, never the builder: `cdio-reviewer` (design), `pp-code-reviewer` (code, 3+ files before commit),
  `oneshot-architect-auditor` (ULTRA output).

## Deferred experimental items
Not in scope for this milestone; each needs evidence to activate.
WebGL / canvas / shader reconstruction, multi-reference fusion (`/uwre fusion`), historic webs via public archives,
Figma / Framer / Webflow project import with authorisation, GPU engines on GEX44 (SAM 2, RAFT) for VRE.
