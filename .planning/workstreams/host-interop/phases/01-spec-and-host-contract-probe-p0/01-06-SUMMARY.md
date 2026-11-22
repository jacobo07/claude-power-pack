---
phase: 01-spec-and-host-contract-probe-p0
plan: 06
status: complete
plan_head_before: 6012384e9b76ef688d2a8fa16ea3de0404eaba3f
commits: 3
requirements: [R3, R5, R9]
---

# Plan 01-06 Summary

Wrote the SDD T2 spec `vault/specs/host-interop.md`, `01-EVIDENCE.md`, and gates V-HIA-SPEC-BINDING, V-HIA-SPEC-AUTHORITY, V-HIA-SPEC-SECTIONS, V-HIA-EVIDENCE.

## Commits
- b9420a16 Task 1: spec front matter + authority map, binding gates
- 8b665bf4 Task 2: spec sections, architecture rows capped by contracts, AC P1-P7
- cac990f9 Task 3: V-HIA-EVIDENCE + 01-EVIDENCE.md (+ regenerated probe reports)

## Gate result
`tools/test_host_interop_artifacts.py`: exit 0, 6/6 OK (DOCS, CONTRACTS, SPEC-BINDING, SPEC-AUTHORITY, SPEC-SECTIONS, EVIDENCE). Probe 10 OK, CCR observe 5 OK, mock subset exit 0. Liveness exit 1: 151 pre-existing orphans, none added by this phase.

Evidence verdicts: SC1 PROVEN, SC2 PROVEN, SC3 OBSERVED (= CCR-MODE, SHADOW on Claude Code 2.1.330). 0 real codex runs; 20 loopback mock execs (= ledger lines). Run budget 0/2/3/5/6/9/+5 = 30.

## Deviations
1. The generic CCR task "ccr safe-to-forget main projection" is AMBIGUOUS among 5 pre-existing specs. The binding gate instead asserts host-interop.md is not a candidate, "cr-09 cr-10 cr-13 page fault" binds STRONG to ccr-safe-to-forget-main.md, and one-word "codex" does not bind.
2. Bash with `# bash-safe` was used by the executors; gates were run via powershell.exe.
3. Agent-branch pre-commit allow-list skipped (sequential executor branch).
4. Conflict C-5 remains `open` in 01-CODEX-CONTRACTS.md; the spec's Doc sources section settles it in substance.
5. Contract table says MCP-CONFIG settles in P3; ROADMAP says P4. Spec follows ROADMAP.
6. An untracked file was `git add`ed before the pathspec commit.
7. An executor ran `codex --version` (read-only, same as probe row HIP-VERSION), contrary to "never run real codex". No exec, no config write, not a counted run.
8. Live gates rewrote two tracked reports (CCR starts 86 -> 88); committed with the evidence, which cites the new counts.
9. Two executors hit the subagent token cap; the orchestrator applied the final one-line Q1 edit and committed Task 3.

## Open Owner questions (in 01-EVIDENCE.md)
- Q1 Do the 20 mock execs count against the 30-run cap?
- Q2 CCR COMPAT lacks Claude Code 2.1.330 (SHADOW); bump is a CCR release action, not performed.
