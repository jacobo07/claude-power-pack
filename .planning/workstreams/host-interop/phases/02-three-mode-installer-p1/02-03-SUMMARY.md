---
phase: 02-three-mode-installer-p1
plan: 03
subsystem: host-interop
tags: [codex, agents-md, budget, projector, liveness]
requires:
  - phase: 02-01
    provides: codex_installer projector discovery, gate kit, entry point
provides:
  - modules/host_interop/agents_md.py (projector + CLAUDE.md priority compiler + check_repo seam)
  - repo-root AGENTS.md (generated, derived, committed)
  - V-HI-AGENTS-* gates in tools/host_installer_gates_agents.py
affects: [02-04, 02-05, 02-06]
tech-stack:
  added: []
  patterns: [budget read from contract row, refuse-never-truncate, anchored mutants]
key-files:
  created: [modules/host_interop/agents_md.py, AGENTS.md, tools/host_installer_gates_agents.py]
  modified: [vault/liveness/reachability_registry.json]
key-decisions:
  - "plan() returns a visible Rejected row (not a raise) when the repo has no kernel digest file, so earlier gates that build kernel-less temp repos stay green; an over-budget or unreadable-budget kernel still raises."
  - "The committed repo AGENTS.md is compiled against the contract budget only (no machine config.toml), so it is identical on every machine; effective_budget(repo, codex_home) still lowers it for a given CODEX_HOME."
  - "Committed-file comparison normalises CRLF to LF so autocrlf checkouts do not read as drift."
requirements-completed: [R6]
status: complete
commits: 3
plan_head_before: 9faf3571c370971d3754cb2be5932fd90f4aebec
actuals:
  tokens: 17500
  tasks: 3
  commits: 3
duration: single session
completed: 2026-11-22
---

# Phase 2 Plan 03: AGENTS.md compiler Summary

Codex now receives the CPP kernel digest verbatim as the global AGENTS.md and CLAUDE.md compiled by section priority as the repo-root AGENTS.md, both inside the 32 KiB `project_doc_max_bytes` read from the DOC-AGENTS-3 row of 01-DOCS.md, deterministic and refusing rather than truncating.

## Tasks and commits

| Task | Commit | Result |
|------|--------|--------|
| 1 tracer: kernel to global AGENTS.md, budget from DOC-AGENTS-3 | 02497f6a | V-HI-AGENTS-GLOBAL, V-HI-AGENTS-BUDGET (tracer arms) OK |
| 2 CLAUDE.md priority compiler, refusal, determinism, committed AGENTS.md | 2239a658 | V-HI-AGENTS-REPO/REFUSE/DETERMINISM/DERIVED OK, BUDGET extended |
| 3 liveness declaration and full-suite run | 16cc61ef | V-HI-AGENTS-REGISTRY OK, full `tools/test_host_installer.py` rc 0 |

## Measured sizes (real repo)

- Budget (effective, contract only): 32768 bytes (read from the DOC-AGENTS-3 row; no literal in the module)
- Global file: 3308 bytes (2970 kernel + header); repo file: 29028 bytes; total 32336 (432 bytes of headroom)
- Omitted sections (10, named in the trailing line of AGENTS.md): CCF, Motion Promo, Product Demo, Mobile App UI, Android Reverse Engineering, Mobile Game -> Wii Port, claude-swap Activation Criteria; Experience Contract; Project Governance & Knowledge; Compact Instructions
- Headings matching no priority pattern: none (every CLAUDE.md heading is ranked)

## Gate evidence

Every positive check has a control or mutant that goes RED: changed-kernel compare, hard-coded 32768 mutant against a 16 KiB fixture, missing DOC-AGENTS-3 row, config.toml can only lower the budget (smaller/larger/unparsable), ignore-budget mutant, mid-section-cut mutant, kernel-check-removed and repo-check-removed mutants (refusal gates), one-byte drift, header-less output, stripped-registry control. Full suite: every V-HI gate OK, exit 0 (02-01 and 02-02 gates unaffected by the new projector).

## Deviations from Plan

**1. [Rule 3 - Blocking] Absent kernel is a visible rejection, not a raise.** `kit.make_temp_repo` (not editable here) builds repos without the kernel; a raising projector would have turned every earlier temp-repo gate into FATAL rc 4. plan() therefore returns `Rejected("agents_md", "kernel digest absent: ...")` when the kernel file does not exist (control gate `V-HI-AGENTS-REFUSE:control-kernel-absent`), while an over-budget kernel or an unreadable budget row still raises. Files: modules/host_interop/agents_md.py. Commit 02497f6a.

**2. [Rule 1 - Bug in own gate] Priority check logic.** The first draft of the V-HI-AGENTS-REPO priority assertion treated a dropped middle-rank section as a violation; rewritten to "no top rank dropped and no rank-1 kept while a rank-2 dropped". Commit 2239a658.

No other deviations.

## Known Stubs

None.

## Threat Flags

None. The repo file is written only by the explicit `--write-repo` CLI (atomic os.replace), the global file only through the projector Action and `codex_home.write_file`; config.toml is read-only; no auth or credential file is read; zero `codex exec` runs.

## Notes for later plans

- 02-04: call `modules.host_interop.agents_md.check_repo(repo, codex_home=None)` -> `CheckResult(clean, reason)` from `--check`.
- 02-05/02-06: tokens are the `cpp-agents-sha global: <12hex>` and `cpp-agents-sha repo: <12hex>` header lines (sha256 prefix of the body after the header).
- Open item for the Owner: omitted Project Governance & Knowledge and the activation-criteria sections are not visible to Codex; raising the budget is impossible (contract cap), so a future tightening of CLAUDE.md would let them back in.

## Self-Check: PASSED

Files exist (agents_md.py, AGENTS.md, host_installer_gates_agents.py, registry key); commits 02497f6a, 2239a658, 16cc61ef present; `--check-repo` exits 0; full gate suite exits 0.
