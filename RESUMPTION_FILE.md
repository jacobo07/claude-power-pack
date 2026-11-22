# RESUMPTION_FILE: host-interop (GSD autonomous, `--ws host-interop`)

Updated 2026-11-22. Branch `feature/host-interop`, worktree `C:\Users\User\Apps\pp-host-interop`.

## 1. State (verified from git)
- Phase 1 (P0 spec + host contract probe) COMPLETE: 6/6 plans, verification passed 3/3, committed (HEAD 3dc0c859). Spec: `vault/specs/host-interop.md` (SDD T2). Evidence: phase dir `01-EVIDENCE.md`, `01-VERIFICATION.md`.
- STATE.md/ROADMAP.md now point at Phase 2 (Three-mode installer, P1), not yet discussed or planned.
- Not committed by design (orchestrator owns): `.planning/config.json`, `milestone.lock`, `state.json`, `.pp-capabilities`, `docs/*/tools__host_interop_probe.py.md`.

## 2. Blocker
Session budget breaker (15 calls without edit/commit). Rotate the session (`/kclear`) or the Owner lifts it via `python tools/mission_spend.py session-declare ...`.

## 3. Open Owner questions (in 01-EVIDENCE.md, not blocking)
- Q1: do the 20 loopback mock execs count against the 30-run real-codex cap? (spec assumes no)
- Q2: bump CCR COMPAT for Claude Code 2.1.330 (CCR is SHADOW here); a release action under ~/.claude, not performed.

## 4. Gotchas learned
- `verification.cjs` fingerprint check requires every PLAN and SUMMARY file in the VERIFICATION `covered_files`; list them or `phase.complete` says "stale".
- In PowerShell use `$HOME\.claude\gsd-core\bin\gsd-tools.cjs`, not `~`.
- Executors hit the 3M subagent token cap on large plans; keep plans narrow.
- Phase 2 note: CPP skills emitted for Codex must double-quote their description (quick_validate rejects unquoted `Triggers:`).

## 4b. Phase 2 planning status (2026-11-22, epoch 5; supersedes the "not yet discussed" line above)
- 02-CONTEXT.md committed (26853b25). 02-01-PLAN.md and 02-02-PLAN.md written, UNTRACKED. 02-03 was being written by a fork (check the phase dir). 02-04, 02-05, 02-06 NOT written.
- Planner subagents die at a ~30-tool-call cap: use ONE fresh agent (or fork) per plan, dispatched serially (AGENT-SOLO guard).
- DECISION: 02-05 = wave 4 and 02-06 = wave 5 (02-04 and 02-05 both edit vault/liveness/reachability_registry.json). Gates split into tools/host_installer_gates_<area>.py behind tools/test_host_installer.py.
- Design for 02-04/05/06 lives in the transcript C:\Users\User\.claude\projects\C--Users-User-Apps-pp-host-interop\9124a880-4fef-4674-ae9f-402954c6c955.jsonl (search "02-04 (wave 3, R16, R20)"): manifest/backup/rollback/drift/config.toml seam; run_cap ledger wrapping CodexProvider + mock ledger; live ~/.codex procedure, 2 real codex exec runs, 02-EVIDENCE.md.
- Still to do after the plans exist: validate all six (frontmatter.validate, verify.plan-structure), gsd-plan-checker, ROADMAP Phase 2 plan list, pathspec commit `docs(02): create phase plan`; also record these decisions in workstream STATE.md (blocked by the budget breaker this turn).

## 4c. Phase 2 EXECUTION status (2026-11-22 ~20:50Z, epoch 5 end; supersedes 4b: all 6 plans exist and are committed, bb213351)
- /gsd-execute-phase 2 --no-transition started. Plan 02-01 (wave 1) is IN PROGRESS, nothing committed yet.
- UNCOMMITTED, UNRUN work of 02-01 on disk: modules/host_interop/{__init__,codex_home,skills,codex_installer}.py, tools/_inventory/skills.json (38 skills, tracer skill agent-architecture-audit), tools/host_installer_gate_kit.py, edits to tools/install_global_core.py (--host/--codex-home, --host both tail). MISSING: tools/test_host_installer.py (two executors hit the 30-call cap before writing it).
- A third gsd-executor (agent slice A: write test_host_installer.py, run V-HI-LOADER/TRACER/NO-CLAUDE-ON-PATH, commit Task 1) was still running at hand-off. FIRST: Glob tools/test_host_installer.py and `git log -3`. If Task 1 is committed (subject `feat(02-01): T1 tracer...`), continue with Task 2; if not, run slice A again with ONE fresh executor, under 24 tool calls, write-first.
- Remaining 02-01: Task 2 (install-global.ps1 $TargetHost [Alias('Host')], $CodexHome, $Rollback/$Check/$Repair; gates V-HI-CLAUDE-UNCHANGED baseline 26853b25, V-HI-HOST-BOTH, V-HI-PS1-PASSTHROUGH; test_install_population.py exit 0), Task 3 (4 registry keys host_interop/* LIBRARY, V-HI-REGISTRY, V-HI-LIVENESS, never --baseline), then 02-01-SUMMARY.md + state.advance-plan + requirements.mark-complete R1 R2.
- Then 02-02 and 02-03, 02-04, 02-05, 02-06 serially, each cut into ~24-tool-call slices (executors die at 30 calls). One Agent per message (AGENT-SOLO guard).
- Real codex exec runs used: 0 of 30. Phase 2 budget is 2 (plan 02-06 only).

## 5. Next actions
1. New session in this worktree: `node $HOME\.claude\gsd-core\bin\gsd-tools.cjs query workstream.set host-interop --raw --cwd .`
2. Check `.planning/workstreams/host-interop/phases/02-three-mode-installer-p1/` for which of 02-03..02-06 exist, write the missing ones (one agent each), then finish planning (4b), then `/gsd-execute-phase 2 --no-transition`.
3. Continue `/gsd-autonomous --ws host-interop --from 2` through Phases 3-7, then audit/complete.
