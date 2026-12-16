# Phase 7 plan check

**Checker:** gsd-plan-checker (independent, read-only; report persisted by the orchestrator, worker epoch 15)
**Date:** 2026-12-11
**Result:** ISSUES FOUND -- 0 blockers, 2 warnings, 5 info. Both warnings fixed in 07-02-PLAN.md before execution.

## Verdict summary (checker's words, condensed)
- The plans reach the W6 done-gate: 07-03 Task 3 writes `07-heldout.json` from the real build through
  `priors eval --report`; the scrub refuses a failing report; `reproduced` is recomputed from
  `prior_version_sample`; V-DJ-PRIOR-HELDOUT-REPORT re-derives every verdict. NOT_BETTER is a valid pass.
- D0-D6 all appear in `covers` and `must_haves`. Nothing from Deferred Ideas is planned.
- Premises: every cited file, function, gate id and line exists as described (router.py :54-69/:143/:154/:167/:200,
  admission.py :27/:39/:65/:85/:94, store.py :426/:497/:521/:527, job.py :44/:71/:156/:165-167/:178/:182/:248/:275-284,
  transcript_events.py :41/:87/:121/:133/:179/:195/:220/:256/:313, route test REGEX-PARITY :689, remote test
  V-DJ-REMOTE-NO-LOCAL-SLOT :437, hook `hooks/durable_job_route_advisory.js:34-58`).
- Regex: `SEGMENT_HEAD` (07-01:107) stays in the Python/JS shared subset; positives and negatives traced by hand.
- Safety invariants hold (no command text, absent never 0, prior touches only `expected_s`, resource prior only
  tightens, report allowlist-scrubbed).
- The planner's six declared deviations do not conflict with 07-CONTEXT.

## Warnings and dispositions

| # | Finding | Disposition |
|---|---|---|
| W1 | 07-02 Task 3: the MUT-PROMOTION probe would check through a `job.py` subprocess, which the in-process switch flip never reaches (drill "missed") | FIXED in 07-02 Task 3 action: both probes run in-process (`priors.temporal_split`, `router.decide(..., store=st)`); the subprocess check stays in the gate body only |
| W2 | 07-02 Task 2: rollback picked "largest version below active", so build v1, v2, rollback, build v3, rollback re-activates the rejected v2 | FIXED in 07-02: new append-only `prior_activation` log (artifacts section + Task 2 action); rollback returns to the version active before; three-build pole added to V-DJ-PRIOR-ROLLBACK |

## Info and dispositions

| # | Finding | Disposition |
|---|---|---|
| I1 | MUT-SHUFFLE probe scope should be in-process | FIXED with W1 (same edit) |
| I2 | A separator inside quotes counts as a segment start (`git commit -m "x; make"` -> build) | Accepted; executor adds a known-limitation sentence to the config `_doc` in 07-01 |
| I3 | Mined commands are redacted and cut to 300 chars before classify; the live router sees full text | Accepted; report note kept; executor counts truncated commands in exclusions if cheap |
| I4 | 07-02 is heavy (3 tasks x 5-6 files, ~120k tokens, low confidence) | Accepted; executed per task in the main thread with a commit after each |
| I5 | The global resource term tightens admission for every class | Accepted (inside D5); recorded in the 07-03 SUMMARY for W7 |
