---
id: VP-CINE-001
name: Scroll-pinned cinematic chapter (sticky stage driven by one rAF)
type: pattern
domain: visual-patterns
status: active
motion:
  applies_to: [landing, hero]
  excluded_from: [checkout, auth, admin, settings, form, dashboard, destructive, docs]
  min_expressiveness: high
  min_motion_budget: high
  requires_reduced_motion: equivalent
  evidence_level: local
  provenance: cw-cinematic phase 5 prototype, local render 2026-12-01 (not field data)
  purpose: "tell one idea over a pinned stage whose state is a function of scroll progress"
---
# VP-CINE-001 Scroll-pinned chapter

## When to use
One idea per chapter, <= 3 states, a still or poster per state, content that must not be lost without JS.

## Cuando NO usar
- Pages whose goal is a form, checkout, auth, docs or dashboard (see excluded_from).
- More than one pinned chapter back to back (scroll fatigue; the reader loses the page length).
- Text the reader must copy or compare while it changes.
- When the only fallback is a blank stage: no-JS and reduced-motion must receive stacked panels with the same content.

## Technique
Sticky stage; one scroll listener batched in a single requestAnimationFrame writing one CSS variable (`--p`, 0..1); states derive from `--p` in CSS. Stills first, video only after an Owner look approval.

## Evidence limit
Observed in a local Chromium render only. LCP/CLS on real devices is UNKNOWN.
