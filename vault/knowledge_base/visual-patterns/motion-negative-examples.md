---
id: VP-NEG-MOTION-001
name: Motion Negative Examples
type: anti-pattern
domain: visual-patterns
status: active
---

# VP-NEG-MOTION-001 — Motion negative examples (BCAP-2 D21-E08)

Counterexamples, each tied to a CDIO-07 contract field and to the check in
`modules/cdicf/motion_select.py` that refuses it. CPP-authored; no third-party
content. Evidence level: cases 3-6 observed in headless Chromium (see Evidence);
cases 1, 2 and 7 reasoned from CDIO-07 and WCAG and refused by contract checks.

## 1. Spring overrun on a destructive control
A delete or confirm-payment button that overshoots and settles. Overshoot moves
the hit target under a pointer already committed to a click. Contract: a
`trust_posture: critical` surface carries `expressiveness: none|restrained`;
bounded overshoot is only defensible where nothing irreversible hangs on it.

## 2. Unnecessary animation in a payments console
Entrance choreography on a ledger table. The contract is `restrained`, budget
`low`; the animation delays reading numbers and serves no purpose. `no_animation`
is a valid E05 decision and `expressiveness: none` is a passing contract.

## 3. Hover-only content
Information or actions revealed only on hover. Unreachable by touch and keyboard.
Every hover reveal needs a focus and tap path with identical content.

## 4. Drag action without keyboard alternative
A reorder or slider that only responds to pointer drag. A keyboard or button
equivalent must exist and reach the same state.

## 5. Broken focus after a transition
A route or panel transition unmounts the focused element, so focus resets to the
document body. Focus must be moved deliberately to the new context before the
transition is declared done.

## 6. Animated text that is inaccessible
Per-letter or split-text effects whose accessible name becomes a run of single
characters, or text that is unreadable mid-animation. The full string must be the
accessible name and the final state must be reachable under reduced motion.

## 7. Fake loading and progress illusion
A spinner or bar timed to look busy with no operation behind it. Refused by
`check_motion_semantics` (`fake_loading`, `progress_illusion` must be ruled out).

## Evidence
Observed 2026-12-14 in headless Chromium (Playwright 1.60, file:// pages; not Safari, Firefox or a screen reader).
Each case has a correct reference and a `?mutant=` counterexample, and the same check passes one and rejects the other:

| Case | Reference | Check | What the counterexample did |
|---|---|---|---|
| 3 hover-only | `vault/programs/bcap-2/negatives/browser/motion-negatives.html` | `V-NEG-BROWSER-HOVER(-RED)` | opened on hover, stayed closed by Tab + Enter |
| 4 drag only | `vault/programs/bcap-2/animejs/browser/vp-ajs-002-draggable.html` | `V-AJS-BROWSER-DRAG-RED` | two ArrowRight presses did not move the carousel |
| 5 focus lost | `motion-negatives.html` | `V-NEG-BROWSER-FOCUS(-RED)` | focus fell to `body` once the transition hid the trigger |
| 6 split text | `motion-negatives.html` | `V-NEG-BROWSER-NAME(-RED)`, `-REDUCED` | heading named "W e l c o m e" |

Runs: `python tools/test_bcap2_negatives_browser.py` (7/7) and `python tools/test_bcap2_animejs_browser.py`.

Case 6 detail: letters set to `display: inline-block` (needed for per-letter transforms) each count as a separate
part of the name, so Chromium joins them with spaces. Plain inline spans keep "Welcome"; so does a hidden full string
next to an `aria-hidden` letter run, which is the reference fix.

Cases 1, 2 and 7 are contract decisions, not rendered behaviour: `check_motion_decision` and
`check_motion_semantics` in `modules/cdicf/motion_select.py` refuse them (D21-E05/E06 in `tools/test_bcap2_d21_bc.py`).
They have no rendered instance yet.
