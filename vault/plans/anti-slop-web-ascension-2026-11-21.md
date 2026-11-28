---
title: Anti-slop web ascension — creative identity preservation, CDIO runtime verification, production reality gate, constitutive baseline ratchet
date: 2026-11-21
status: PROPOSED (awaiting Owner approval; no code mutated)
mode: PLAN (brief) -> EXECUTION. ULTRA-PLAN not needed: every root cause has an existing owner.
ledger: vault/audits/anti_slop_web/RECONCILIATION_2026-11-21.md
---

# Plan

## Reality
- HEAD 8af361d1, feature/knowledge-acquisition, ~2,988 dirty paths owned by other sessions, 30+ worktrees.
- Audit base ddde1a22 does not exist here; no audit document in-tree. All 80 findings = hypotheses.
- Reconciled: 50 confirmed, 5 partial, 7 design risk, 2 doc-only, 4 already fixed, 5 false positive,
  1 duplicate, 5 unverified. Ten root-cause groups (RC-A..J). No new subsystem is justified.
- Iteration reference read in full (iteracion-avanzada-universal.txt, 162 lines): CLASE 0-6, done-gate with
  pasted output, UKDL seed per non-trivial fix, cross-project check.
- Baseline gates: test_design_route 46/0 PASS, test_design_gate 15/15 PASS; test_cdio ran >10 min with no
  output (recorded as a finding to diagnose in T0, not as a pass).

## Tranches (each = 1..3 microcommits, its own gate run before the next)
T0 Venue + baseline. Worktree `anti-slop-web` from 8af361d1 (shared tree has other writers). Finish the
   baseline run; diagnose the test_cdio stall (CLASE 4).
T1 Failure-becomes-PASS (RC-B, P0): 065 `[step_error]` and unknown step kind -> FAIL; 066 4xx -> FAIL unless the
   step declares `expect_status`; 040 readiness "skipped" -> UNVERIFIED, never pass. Owner:
   modules/sleepless_qa/verdict/log_pattern.py, dumpers/web.py, tools/readiness_check.py. Both-pole tests + a
   mutation drill each.
T2 Write-path blindness (RC-A, RC-F detection): the Stop gate discovers visual files written this session from
   the work-tree diff (git status + mtime >= session start), not from tool names; one shared extension/theme list
   (design_routes.json) read by both the JS hook and design_route.py (003/004/008/022). Owner: modules/cdio/
   design_route.py. Loop-safety cap on re-block kept; after the cap the unresolved review is recorded and
   surfaced at the next SessionStart instead of vanishing (011/014).
T3 Rendered reality (RC-C/J): design_review_record.py `render` gains a probe that waits for settle (network idle +
   document.fonts.ready + images complete), then measures, per viewport (1440, 390): rendered contrast of text
   nodes, tap-target geometry, Tab traversal reaching every CTA with visible focus, reduced-motion emulation,
   fonts actually loaded, broken images, scroll-depth screenshots. Values feed the existing verdicts as
   `observed`. WebKit/Firefox used when installed, otherwise reported UNVERIFIED (never PASS). sleepless_qa web
   dumper gets the same settle + viewport list + a `scroll` step (030-036, 064).
T4 Creative identity preservation (RC-F, 041/044/046/047): DESIGN.md gains `expression:` (e.g. ornamental, warm,
   editorial, operational, experimental) and `approved_features:` (named, measurable traits the Owner approved).
   A declared expression turns the matching Taste bans (pure black/white, serif families, beige palette, custom
   cursor, split header, zigzag) into recorded advisories with the declaration as reason; never raises severity.
   Custom/hybrid family allowed when it names its parent families. approved_features are re-checked at review: a
   change that removes one needs an Owner act. Fixtures: warm artisanal page passes; tokens-only generic page does
   not pass on tokens alone; an a11y fix that keeps the approved warmth passes.
T5 Business web reality (RC-D/E/G, 070/071/075-079): MINE the portfolio's served-page gate into PP as one tool
   (sitemap, title, description, h1, canonical, reciprocal hreflang, JSON-LD parse, robots/noindex, internal
   links, visible-text extraction for V-COPY-01, negative controls). Route a `business-web` kind in
   design_routes.json so a business site loads the SEO overlay and owes the gate at deploy. Business facts
   (NAP, hours, prices, claims) read from a declared `business_facts` source; an unsourced fact is reported
   PENDING_SOURCE (honest demo allowed, never PRODUCTION). 072: audience-scoped word list, not universal.
T6 Institutionalisation: UKDL (traps for RC-A/RC-B, process rule for render-probe-before-verdict, HR only for
   false completion), KNOWN_FALSE_POSITIVES, web_surface baseline (B7) updated with promoted contracts,
   inheritance test that a fresh web fixture discovers and runs them and a CLI fixture does not, liveness
   reachability, PORTFOLIO_LEARNINGS.
T7 Meta-analysis + handoff (RESUMPTION_FILE, HANDOFF BLOCK).

## Deferred (recorded, not built)
048 cross-project repetition, 063 motion artistry (human judgment), 080 CRO learning loop, 050/051 pixel OCR of
wordmarks (no OCR dependency; routed to cdio-reviewer vision instead), 055 photo provenance (field only if cheap
in T5), 077 external NAP comparison (needs authorised external sources -> BLOCKED_BY_AUTHORIZATION), 023/024
token sync and componentry wiring (P2).

## Risks
Shared-tree writers (worktree); Stop-hook loops (cap kept); over-blocking creative work (both-pole fixtures,
advisory-not-block for expression); Playwright browser availability (UNVERIFIED path); test_cdio stall.

## Budget
Reality Scan spent far over its 30k line: two reconciliation agents used ~317k subagent tokens (measured by the
harness) plus ~90k estimated in the integrating session. Remaining work estimate: 180-260k session tokens across
2-4 context epochs. Mission: Ralph via gsd_mission.py arm in the worktree, --max-cycles 12 --max-hours 24,
authority proposed 120M with 3 x 40M top-ups (harness unit, includes cache reads).

## Done
Gates 1-14 of the Owner prompt; per tranche: its V-gate exit 0 with red drills, existing suites green
(test_design_route, test_design_gate, test_cdio, test_experience_contract, test_baseline_inheritance).

## Rollback
Every tranche is its own commit set on branch anti-slop-web; revert per commit. Kill switches already exist
(CPP_DESIGN_DONEGATE=off); new probes get CPP_RENDER_PROBE=off.
