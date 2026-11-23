---
phase: 01-spec-and-host-contract-probe-p0
verified: 2026-11-22T00:00:00Z
status: passed
score: 3/3 must-haves verified
covered_files:
  - tools/host_interop_probe.py
  - tools/test_ccr_compat_observe.py
  - tools/test_codex_mock_provider.py
  - tools/test_host_interop_artifacts.py
  - tools/test_host_interop_probe.py
  - vault/specs/host-interop.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-01-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-02-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-03-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-04-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-05-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-06-PLAN.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-01-SUMMARY.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-02-SUMMARY.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-03-SUMMARY.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-04-SUMMARY.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-05-SUMMARY.md
  - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-06-SUMMARY.md
covered_digest: "v1:sha256:ac2d47ff45f0ae99bebc8a8fe87d3389b414e7aa8259f59fb015ddcc49f815db"
behavior_unverified: 0
overrides_applied: 0
re_verification: true
---

# Phase 1: Spec and host contract probe (P0) Verification Report

**Phase Goal:** The integration is designed from verified Codex contracts, not from memory.
**Status:** passed
**Re-verification:** Yes (2026-11-23, GEX44). Phase 2 commit 101c7720 edited covered gate files, making the digest stale. Re-ran `tools/test_host_interop_artifacts.py` on the committed reports: PASS 6/6. `test_host_interop_probe.py` rc 0. Not counted: `test_codex_mock_provider.py` V-MOCK-TRACER (known 20-row cap debt) and `test_ccr_compat_observe.py` (node 18 on GEX44 is too old for policy.ts; laptop-plane). Note: running the artifact/probe gates on GEX44 rewrites `01-probe-codex.json` (no codex binary here, BLOCKED row); that rewrite was reverted, the committed laptop-observed report is the evidence.

## Observable Truths

| # | Truth (ROADMAP SC) | Status | Evidence |
|---|---|---|---|
| SC1 | `vault/specs/host-interop.md` exists with PRD, architecture table, AC per phase, rollback, `covers:` tokens | VERIFIED | File read: front matter `tier: 2`, 11 `covers:` tokens; sections Problem, PRD, Architecture (7-row table, each row capped by contract ids), Authority map (13 assets, 10 EXISTS / 3 PLANNED), Doc sources (7 URLs with fetch date), AC for P1..P7. Gates V-HIA-SPEC-BINDING, -AUTHORITY, -SECTIONS PASS, each with rejected mutants (2, 6, 10). |
| SC2 | Codex contracts verified from the installed binary and docs: AGENTS.md lookup, skills dir/format, hooks config/events/PostToolUse replace, MCP config, subagents; each PROVEN/UNKNOWN | VERIFIED | `01-CODEX-CONTRACTS.md` read: 23 rows (18 PROVEN, 5 UNKNOWN), every row has a decisive probe row. Named contracts: AGENTS-LOOKUP, SKILLS-DIR, SKILL-FORMAT, HOOKS-CONFIG, HOOKS-EVENTS, HOOK-POSTTOOLUSE-REPLACE (proven negative: AUGMENTED/BLOCKED, never REPLACED), MCP-CONFIG, SUBAGENTS. Unprovable items are honestly UNKNOWN (HOOKS-TRUST, TRUST, NOHOST-*). Mock-plane PROVEN rows are labeled "request-plane (mock provider)" and name P4 for real-provider confirmation. `codex doctor` appears in the help-tree probe. Gate V-HIA-CONTRACTS (14 mutants rejected) and V-HIA-DOCS (12 mutants) PASS. |
| SC3 | Claude Code 2.1.330 vs CCR COMPAT: observed CCR mode recorded | VERIFIED | `01-probe-ccr.json` CCR-HOST-VERSION / CCR-PURE-HOST OBSERVED; 01-EVIDENCE SC3: SHADOW on 2.1.330 (all start receipts compatible=false; policy.ts via node agrees). Graded OBSERVED, never PROVEN, which is the correct ceiling. |

**Score:** 3/3 truths verified, 0 behavior-unverified.

Requirements: R3 (authority map, V-HIA-SPEC-AUTHORITY) SATISFIED; R5 (recorded and verified contracts) SATISFIED; R9 (honest absence and host state: NOHOST-* UNKNOWN/OFF, CCR SHADOW recorded) SATISFIED. No orphaned requirements.

## Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| Phase artifact gates | `python tools/test_host_interop_artifacts.py` | `RESULT: PASS pass=6 fail=0 unmeasured=0`, exit 0 (V-HIA-DOCS, -CONTRACTS, -SPEC-BINDING, -SPEC-AUTHORITY, -SPEC-SECTIONS, -EVIDENCE) | PASS |

Other gates (probe, mock, CCR observe) were not re-run, to avoid touching host state; they are covered in the artifact gate only through their JSON reports, which V-HIA-CONTRACTS resolves (50 probe rows, 61 doc ids).

## Constraint checks

- Real codex runs: 0. 01-EVIDENCE records 20 loopback-mock execs, equal to the 20 lines in `01-mock-exec-ledger.jsonl` (counted here). Mission ledger correctly absent (P2 creates it).
- ~/.codex guard: config-class diffs 0 in both probe reports; auth.json present but never opened or hashed (per the reports). Not independently re-measured here.
- Debt-marker scan (the three-token unfinished-work pattern) over the spec and the host_interop tools: zero matches.

## Findings (none blocking)

| # | Severity | Finding |
|---|---|---|
| 1 | Info | Live receipt counts drifted between documents: the contract table and the spec cite 86 CCR start receipts, 01-EVIDENCE and the rewritten probe report cite 88. Cause is expected (receipts grow while the probe re-ran); the mode verdict (SHADOW) is unchanged. |
| 2 | Info | Conflict C-5 still reads "open, settles in P1" in 01-CODEX-CONTRACTS.md although the spec's Doc sources table settles it in substance; 01-EVIDENCE says so openly. |
| 3 | Info | Mock-plane PROVEN rows (AGENTS-*, SKILL-DISCLOSURE, HOOKS-EVENTS, HOOK-POSTTOOLUSE-REPLACE) are request-plane evidence only; the spec (AC-P4-4) makes P4 confirm them against a real provider. Phase 1 does not overclaim. |
| 4 | Info | `git status` in the worktree shows many unrelated tracked `.planning/` and other files as modified (likely line-ending or workflow noise). Not part of this phase; this verification commits only its own file. |

## Owner decisions pending (not verification gaps)

- Q1: do the 20 loopback mock execs count against the 30-run cap (spec assumes no).
- Q2: whether to bump CCR COMPAT past 2.1.318 (a CCR release action under ~/.claude, not performed).

## Gaps Summary

None. The phase goal is achieved: the spec, contract table, doc capture, probe reports and evidence file exist, are substantive, and are cross-checked by a passing gate with negative controls; every unproven item is labeled UNKNOWN rather than asserted.

_Verifier: Claude (gsd-verifier)_
