---
covers: [hfpe, hfvrs, cpp-hfpe-001, orca-hfpe-001, human-first, value-realization, first-value, experience-contract-value]
status: APPROVED by Owner 2026-12-04 ("Approve all"); P5 BLOCKED (pilot 2 "decide later")
mode: PLAN (one architectural decision, resolved from the scan; every slice after it EXECUTION)
backlog: vault/backlog/2026-12-04_human-first-product-experience.md (on main, 5f188775d; NOT on feature/knowledge-acquisition)
---

# Human-First Value Realization (CPP-HFPE-001 x ORCA-HFPE-001) -- plan

## Reality scan, 2026-12-04 (each line has its source)
- No HFPE implementation exists. `git log --all --grep` finds only the two intake commits (eef614775, 5f188775d, same subject; main holds 5f188775d).
- The intake doc is invisible to the Backlog Autopilot on this checkout. inventory.py:104 globs `vault/backlog/*.md` in the working tree, and this tree is on feature/knowledge-acquisition, which lacks the file.
- F3 REPRODUCED: tools/design_gate.py:700. An absent experience block gives `unassessed` and never blocks. No applicability distinction exists (a headless API and a consumer app get the same treatment).
- F4 PARTLY REFUTED: modules/tower/donegate.py is report-only, but hooks/hook-dispatcher.js:304 runs tools/family_donegate_stop.py at Stop and BLOCKS on a VIOLATED evaluable entry. design_donegate_stop.py (line 309) requires a cdio-reviewer APPROVE. Enforcement already exists; what is missing is an HF obligation for it to enforce.
- F6 CONFIRMED, worse than reported: Orca X main eb690201ca. Both emitters of `activation_checklist_item_completed` send a literal `time_since_completed_ms: 0` (onboarding-project-checklist.ts:28, use-onboarding-flow-persistence.ts:184). The schema (telemetry-events.ts:1124) accepts it, so every row is a constant. The field is a placeholder, not a measurement.
- F7 CONFIRMED: the items addedRepo/addedFolder/choseAgent are activity, not value.
- Orca X local main lacks intake commit 60dfe963 (`not a valid commit name`); a fetch is needed.
- Environment: host RAM 2.5% free; ripgrep times out (use git grep). The CPP checkout is shared with a live writer (HEAD moved c8531637c -> 9fbc3d135 during the scan). The Orca X main checkout is on another branch with 18 dirty files and 13 worktrees.
- Second pilot: no local checkout found under Cursor Projects (depth 1). UNKNOWN until the Owner names it.

## Architecture decision (one)
HFVRS is NOT a new engine. It is:
1. A capability contract in capability_runtime, so ordinary prompts and changed surfaces select it and headless, library and internal work abstain.
2. A `value:` extension of the CDIO-07 `experience:` contract in DESIGN.md, judged by design_gate and the existing scorer (Lens 7, never moves DQS).
3. A CANDIDATE family obligation in modules/tower, enforced by the EXISTING family_donegate_stop, only for families whose surface is user-facing and only after promotion.
No new store, bus, scorer, telemetry or orchestrator.

## Phases
P0 Isolation and mission: new worktrees off fetched main (CPP and Orca X), arm /cpp-gsd-long, prove a live fire and resume.
P1 CPP contract and applicability (HF-01..04). Done-gate: a new V-HF-* suite with EN/ES ordinary prompts and changed-file fixtures; headless/library/CLI negatives abstain; an applicable surface without `value:` cannot certify; planted mutants fail.
P2 Tower candidate and inheritance (HF-11, HF-23 partial). Proven when a fresh scaffold inherits the candidate and a weakening generation is refused.
P3 Orca X reference slice (OX-HF per the reconciled backlog). Fix the F6 placeholder. Split activity events from verified-value events bound to a real effect receipt. Result projection from existing mission receipts. Unit, typecheck and e2e.
P4 Flywheel cycle: F6 as the observed incident. Route it through CEPS, UKDL and the findings bus, then fix, add a regression, and confirm it is retrievable.
P5 Second-family pilot: BLOCKED until the Owner names the product and authorizes fixtures.
P6 Distillation (UKDL HR/PR/T), backlog and issues #26/#15 reconciliation, fresh-agent test, handoff.

## P0 state (2026-12-04, pane claude-power-pack, session 08bf224d)
- Worktree `.claude/worktrees/hfpe`, branch `hfpe/value-realization` off main 5f188775d. Commits: b00baf2cb (plan), ddddf3555 (GSD milestone, 5 phases, gsd preflight passed).
- Mission NOT launched. Attempt 1 was refused (NO_PHASES) because `--workstream` skips the auto-scaffold (tools/gsd_milestone_scaffold.py:94; the global /cpp-gsd-long text omits this). Attempt 2 was refused by resource_admission: 831 MB free, floor 3000 MB. That is a host guard; never bypass it.
- Resume once >= 3 GB is free, from this worktree:
  `python tools/gsd_mission.py arm --cwd <this worktree> --command "/gsd-autonomous" --milestone-from vault/specs/HFPE-PHASES.md --max-cycles 12 --max-hours 24 --goal CPP-HFPE-001 --add-dir "<Orca X checkout>"`
  then `tools/mission_topup.py suggest` / `budget` (Owner figure), then `gsd_mission.py status` to prove `worker_acked`.

## Rollback
Each slice is a separate commit on an isolated branch. The capability contract has a kill switch through the existing applicability veto, and the tower obligation stays CANDIDATE until promoted. Nothing merges or deploys without the Owner.

## Handoff
Mission handoff (verdicts, Owner command index, carried rows by name, gates, lessons, next actions): `vault/specs/hfpe-handoff.md`.
Dispositions for HF-01..25 and the carried rows: section 6 of `vault/backlog/2026-12-04_human-first-product-experience.md`.
