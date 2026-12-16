---
status: AWAITING_OWNER_APPROVAL
created: 2026-12-14
mission_terms: [CDIO, Constitutive Baseline Ratchet, Capability Materialization, Rendered Product Certification, TransBull Control Tower, Autonomous Capability Activation]
covers: [cbr-materialization, cdio-claim-boundary, capability-activation-cdio]
---

# CBR materialization: from injected advice to enforced completion (plan, 2026-12-14)

Backup of the inline plan shown to the Owner. The inline plan is the authority; this file is its copy.

## Reality Scan evidence (all observed 2026-12-14 unless marked)

- R1 Install drift. Both hosts run `feature/knowledge-acquisition` (laptop HEAD 0787bc0d5, GEX44 449118de5), which is
  2408 ahead / 289 behind `origin/main` ff11a28 (merge-base 5ed8bb529, 2026-10-10). Only on main: modules/cdio/rendered_checks.py
  + rendered_probe.js (55edd3a70), "deny product UI with no design system" (c4f6b523a), the first-value contract
  (ee2976de2, b9622f568), and 5 of the 6 CDIO resource backlogs. The live hooks load from the laptop's working tree
  (settings.json -> hooks/cdio_visual_advisory.js, hooks/capability_activation_hook.py).
- R2 Construction host. GEX44 registers cdio_visual_advisory.js only; no design_route_prompt, no
  capability_activation_hook; ~/.claude/state/cdio holds 0 files; design_route/prompts.jsonl has 41 rows, 0 about TransBull.
  Historical state at phase 13.4 (2026-11-27): UNVERIFIED.
- R3 Applicability. vault/capability_runtime/surfaces.json owns 9 KobiMCP SEO capabilities, no CDIO. The activation
  hook has made 226 decisions since 2026-12-13 21:42 and never activated CDIO; changed surfaces were always empty.
  CDIO's own router (tools/design_route_prompt.py) classifies from the prompt only. Two activation systems, no shared owner.
- R4 Certification (origin/main lines). design_gate.py:1016 exit 0 for APPROVE, SKIP and ABSTAIN; hard filters are
  report-only (:762, :804); nothing renders (:770). rendered_checks.py:1 is a warning-only candidate with no caller.
  tools/prg_assess.py (strength ladder, 13 rungs) is CLI-only, referenced from one command doc. The TransBull master
  done-gate (tools/done_gate.py) has no CDIO row, and the repo has no DESIGN.md.
- R5 Ratchet. Rules reach the agent by injection (gsd_x_tier.js -> family_block). Family is chosen from prompt words.
  web_surface triggers do not include dashboard, console, control tower or OS. The only verdict-changing path is
  tools/family_donegate_stop.py, which blocks on VIOLATED in a session that received a family block. web_surface
  B4 `web_surface-cdio-review-gate` is prose outside the checks.py grammar, so it is expected to judge UNJUDGED and never block (inferred, not run).
  wiki/components/constitutive-baseline-ratchet.md is stale (pinned 298975d).
- TransBull now. main b43171c. The Owner approved a full OS redesign today; a live `claude -p` agent (started 12:21
  GEX44 time) owns worktree os-redesign and committed its spec 04a387d. This mission never writes there.

## Owner approval

Approved by the Owner in chat on 2026-12-14 ("Approve as is"): phases 1-8 below, mission authority 120M tokens with
3 automatic top-ups of 40M, at most 12 cycles and 24 hours. No push, no merge, no deploy. Nothing is written in the
TransBull repo or its os-redesign worktree. Outside this approval, ask first: registering hooks in GEX44's global
~/.claude (it affects the missions running there) and reconciling origin/main with the live branch as a whole.

## Invariants for every phase

- Construction fails open, certification fails closed. A missing, skipped, abstained, timed-out or stale verifier is
  never a pass. Writing code is never blocked by a certification gate.
- Extend the existing owners: modules/capability_runtime (activation, applicability), vault/capability_runtime/surfaces.json,
  tools/design_route_prompt.py, tools/design_gate.py, modules/cdio, modules/tower (families, donegate, ratchet),
  tools/family_donegate_stop.py, modules/done_gate (strength_ladder), tools/prg_assess.py. No new master done-gate,
  no parallel activation system.
- Every gate change carries a red-on-defect and a green-on-valid control. UNKNOWN and UNDETERMINED never print PASS.
- Micro-commits on feature/knowledge-acquisition, only files this mission touched (other panes write in this tree:
  read ~/.claude/rules/concurrent-writers-shared-tree.md before each commit). Never commit the unrelated dirty files.
- Host RAM is tight (1.4 GB free at plan time): no dev servers left running, bounded foreground test runs.
- Subagent briefs and any generated prompt contain no inline code (Owner kill switch).

## Phases

Phase 1: Bring the main-only CDIO capability to the live line
Cherry-pick into feature/knowledge-acquisition only the origin/main commits this mission needs: 55edd3a70 (rendered
checks candidate), c4f6b523a (deny product UI with no design system; make the design agents loadable), ee2976de2 and
b9622f568 (first-value contract), and the five CDIO backlogs missing here. Resolve conflicts against the live versions,
never by taking main wholesale. Acceptance: their own test suites pass on the live branch; modules/liveness/reachability.py
names no new unreachable module; a short ledger lists each picked commit and its result.

Phase 2: Activation by artifact, not only by words
Register CDIO (product UI surface) as an owned capability in vault/capability_runtime/surfaces.json with changed-path
triggers (templates, stylesheets, html, component files) as well as intent words; make tools/design_route_prompt.py the
CDIO entry the activation path reaches instead of a parallel decision. Add dashboard, console, control tower, cockpit and
operating-system vocabulary (English and Spanish) to the web_surface family, and wire repo membership (repo_families) so
a repo with product UI surfaces is a web_surface member even when the prompt says "intelligence engine". Acceptance:
scenario tests in the activation benchmark: a backend mission that later adds a dashboard activates CDIO after the
change; a backend-only fix does not; a Spanish underspecified prompt with a UI change activates it.

Phase 3: Fail-closed certification at the claim boundary
Give tools/design_gate.py a certification mode in which ABSTAIN and SKIP do not share the success exit with APPROVE
(the advisory write-time path keeps its current behaviour). Make web_surface B4 web_surface-cdio-review-gate machine
checkable through a delegated verifier that reads a CDIO verdict artifact bound to the build's commit SHA (stale SHA =
not certified). In tools/family_donegate_stop.py, a done/ship/ready claim with a mandatory entry UNJUDGED is not
certifiable (surfaced, not silently passed); NOT_APPLICABLE never blocks. Reach tools/prg_assess.py from that claim
path so the claimed strength rung is checked. Acceptance: negative controls for empty assessment, timeout, stale
evidence, declaration without render, gate invoked but result unconsumed; green on a valid fixture.

Phase 4: Rendered product verification as a certification input
Promote modules/cdio/rendered_checks.py from warning-only candidate to an input of the certification verdict in phase 3,
run against the real served page (post-JavaScript, 1440 and 390 viewports), never as a write-time blocker. Acceptance:
red on seeded fixtures (declared design system that does not match the render; working controls with no hierarchy;
visually rich page with a dead control), green on the valid fixture.

Phase 5: TransBull evidence, read-only
In an isolated throwaway clone on GEX44 (never the live repo, never the os-redesign worktree, no commits there), run the
certification built in phases 3 and 4 on: the baseline release tree caa95bf (expected NOT CERTIFIED with the missing obligations named),
the os-redesign branch result once that pane has finished (whatever its outcome), and seeded mutants. Respect the
TransBull CLAUDE.md resource rules (nice, stop the demo server and verify the port). Acceptance: one typed report per
artifact with commands and observed output, committed in this repo under vault/audits/.

Phase 6: Non-visual slice
Apply the same claim-boundary mechanism to the persistent_state family on a headless tool in this repo: obligations
derived differ from web_surface, a violated one is detected, and a non-applicable visual obligation does not block.
Acceptance: red/green tests in the tower test suite.

Phase 7: Generation benchmark (budget-gated, runs only if budget remains after phase 6)
Two fresh agents build the same small isolated dashboard fixture from one synthetic spec: condition A plain Claude Code,
condition D the new Power Pack path; the os-redesign pane stands in for condition C (explicit manual activation). Score
both with the phase 3-4 certification plus an independent cdio-reviewer pass. Report cost, interventions and limits; no
causal claim beyond what the comparison supports.

Phase 8: Ratchet promotion, institutional learning and closure
Promote web_surface B5 containing only obligations proven in phases 3-5 (anti-downgrade chain check green); refresh
wiki/components/constitutive-baseline-ratchet.md; record UKDL entries (hard rules, process rules, traps) for the five
Reality Scan causes and any found during execution, extending existing entries before adding new ones; write the
meta-analysis and a handoff in the canonical resumption infrastructure. Acceptance: a fresh-session inheritance test
shows the B5 obligation verified, not merely injected; the final verdict comes from tools/prg_assess.py with its typed
state.
