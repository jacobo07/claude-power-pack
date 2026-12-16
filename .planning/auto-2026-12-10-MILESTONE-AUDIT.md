---
milestone: auto-2026-12-10 (UAEF, Phases 1-9)
audited: 2026-12-11
status: tech_debt
scores:
  requirements: n/a (no REQUIREMENTS.md; the campaign plan vault/plans/uaef-campaign-20261210.md packets W0-W8 are the contract)
  phases: 9/9 verified (8 passed, phase 9 human_needed 24/24)
  integration: 27/27 mandatory donegate rows PASS
  flows: donegate exit 0, banner COMPLETE EXCEPT BLOCKED: live API certification
gaps: none critical
---

# Milestone audit: UAEF auto-2026-12-10

## Phase verifications
Phases 1-4 passed; 5 (15/15), 6 (19/19), 7 (33/33), 8 (29/29) passed; 9 human_needed 24/24 (re-verified 2026-12-11 after the
`cpp-gsd-long.md` deploy, commit c38ad14d7). No phase lacks a VERIFICATION.md.

## Integration
Decision: the integration-checker subagent was not spawned. `python tools/uaef_donegate.py` is the milestone's own cross-phase
oracle and ran on this tree with exit 0: MANDATORY 27/27 PASS, FAIL=0 (hook_boundary, reachability 0 offenders, reconciliation,
gsd_epoch/mission/continuity, router, adversarial, w8 rows). A second subagent pass would re-derive the same facts.
Reason it is safe: read-only decision, reversible; re-run the checker any time.

## Tech debt (non-blocking, all Owner-class or recorded)
- BLOCKED (optional): live_messages_async, live_managed_agents (no ANTHROPIC_API_KEY / ant CLI).
- UNVERIFIED (optional): remote_live_gex44, priors_live_recheck, posix_hard_timeout, wall_guard_wired (7d1603178 not an ancestor; wiring outside W8), adv_flake_41_42.
- Phase 9 Owner decisions: ratify or revert persistent_state B2; long_sleep WRONG_SYNC threshold (recommended: keep 30 s);
  hook path re-point and merge order vs 7d1603178; whether any HR-class UKDL entry is sealed; UKDL block location.
- DEBT from handoff: `deferred-items.md` damaged section, V-DG gate for unset HOME, `test_tower_ratchet` web_surface chain.
- Committed `vault/programs/uaef/donegate-final.*` still shows the earlier exit-1 run; regenerate with
  `python tools/uaef_donegate.py --out vault/programs/uaef/donegate-final` (about 10 min).

## Route
Not "passed" because of the Owner decisions and unverified rows above. No blocker: `/gsd-complete-milestone` may proceed once the
Owner accepts the debt. Push, merge and hook re-point are Owner-class and were not done.
