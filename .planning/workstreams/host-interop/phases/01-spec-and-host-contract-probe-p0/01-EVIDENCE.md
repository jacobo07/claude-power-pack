# Phase 1 evidence: spec and host contract probe (P0)

- Date: 2026-11-22
- Worktree: C:\Users\User\Apps\pp-host-interop
- Branch: feature/host-interop
- Base commit: f166bdb5 (workstream base); plan 01-06 started at 6012384e
- Host versions: codex-cli 0.153.4, Claude Code 2.1.330, node v24.15.0, Python 3.12.10, Windows 11
- Verdict vocabulary: PROVEN, OBSERVED, UNVERIFIED, BLOCKED. A verdict never exceeds its source: a state answer is OBSERVED, a decisive two-pole probe is PROVEN, a planned or undetermined item is UNVERIFIED.
- Evidence file naming: the probe reports are 01-probe-codex.json, 01-probe-codex-mock.json and 01-probe-ccr.json; the mock execs are in 01-mock-exec-ledger.jsonl; contracts in 01-CODEX-CONTRACTS.md; doc sources in 01-DOCS.md. The reports 01-probe-codex.json and 01-probe-ccr.json were rewritten by the live gates run for this file, so the counts below are the ones now on disk.
- Gates ran under PowerShell (powershell.exe). The Git Bash environment has no resolvable `~`, which crashed two gates before any measurement, so those runs are not recorded.

## SC1

Spec binds host-interop work, names one authority per institutional asset, and fits the run budget.

| row | verdict | command | exit |
|---|---|---|---|
| SC1 | PROVEN | `python tools/test_host_interop_artifacts.py --only V-HIA-SPEC-BINDING,V-HIA-SPEC-AUTHORITY,V-HIA-SPEC-SECTIONS` | 0 |

- V-HIA-SPEC-BINDING: host-interop task bound STRONG to vault/specs/host-interop.md, tier 2, 11 covers; unrelated, one-word and generic CCR tasks do not capture it; 2 covers mutants unbound.
- V-HIA-SPEC-AUTHORITY: 13 assets, one canonical path each, 10 EXISTS on disk, 3 PLANNED with a phase; 6 mutants rejected.
- V-HIA-SPEC-SECTIONS: 9 sections, 7 architecture rows capped by the contract table, 24 AC lines over P1-P7 citing all 27 requirements, run budget 30/30; 10 mutants rejected.

## SC2

Every Codex contract the Owner named has a verdict with its decisive row.

| row | verdict | command | exit |
|---|---|---|---|
| SC2 | PROVEN | `python tools/test_host_interop_artifacts.py --only V-HIA-CONTRACTS` | 0 |
| SC2/AGENTS-LOOKUP | PROVEN | `python tools/test_codex_mock_provider.py --only V-MOCK-REPORT` | 0 |
| SC2/SKILLS-DIR-FORMAT | PROVEN | `python tools/test_codex_mock_provider.py --only V-MOCK-REPORT` | 0 |
| SC2/HOOKS-CONFIG-EVENTS | PROVEN | `python tools/test_codex_mock_provider.py --only V-MOCK-REPORT` | 0 |
| SC2/HOOK-POSTTOOLUSE-REPLACE | PROVEN | `python tools/test_codex_mock_provider.py --only V-MOCK-REPORT` | 0 |
| SC2/MCP-CONFIG | PROVEN | `python tools/test_host_interop_probe.py` | 0 |
| SC2/SUBAGENTS | PROVEN | `python tools/test_host_interop_probe.py` | 0 |

Gate summary: 23 contract rows (18 PROVEN, 5 UNKNOWN), 23 required ids present, 50 probe rows and 61 doc ids resolved; 14 mutants rejected.

- AGENTS.md lookup order: PROVEN by MOCK-AGENTS-ORDER (global, repo root, nested reach the request in that order).
- Skills dir and SKILL.md format: SKILLS-DIR and SKILL-FORMAT PROVEN; decisive rows MOCK-SKILLS-DIRS (listed roots, OBSERVED state answer), HIP-SKILL-VALIDATE (REFUTED: an unquoted ": " in a description fails the shipped validator) and MOCK-SKILL-MALFORMED.
- Hooks config and events: HOOKS-CONFIG and HOOKS-EVENTS PROVEN by MOCK-HOOKS-EVENTS (SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop, SessionEnd fire in exec mode). HOOKS-TRUST stays UNKNOWN (MOCK-HOOK-PROJECT-TRUST INCONCLUSIVE).
- PostToolUse replace: the proven answer is no. MOCK-HOOK-POSTTOOLUSE classified the output AUGMENTED or BLOCKED, never REPLACED, against an executing no-hook control.
- MCP config: PROVEN by HIP-MCP-CONFIG for registration only (three sandbox arms). A working page tool call is not exercised and belongs to a later phase.
- Subagents: PROVEN for the surface only (HIP-KEY-agents typed key, MOCK-TOOLS-LIST). What a child agent sees and costs is not established.

## SC3

CCR state on this host.

| row | verdict | command | exit |
|---|---|---|---|
| SC3 | OBSERVED | `python tools/test_ccr_compat_observe.py` | 0 |

- CCR-MODE is OBSERVED: SHADOW on Claude Code 2.1.330, 88 start receipts (88 compatible=false, 0 true), 88 compat SHADOW receipts, 386 newest files scanned; policy.ts agrees (compatible false, shadowed true). SC3's ceiling is the observation itself, so it is never PROVEN.
- Gate summary: 5 OK, 0 FAIL; 9 guarded files hash-equal before and after; the guard was proven able to fail.

## R3

Institutional authority map.

| row | verdict | command | exit |
|---|---|---|---|
| R3 | PROVEN | `python tools/test_host_interop_artifacts.py --only V-HIA-SPEC-AUTHORITY` | 0 |
| R3/PLANNED | UNVERIFIED | `python tools/test_host_interop_artifacts.py --only V-HIA-SPEC-AUTHORITY` | 0 |

- R3: the 10 assets that exist resolve to one canonical path each on disk.
- R3/PLANNED: the 3 PLANNED assets are UNVERIFIED until their phase creates them.

## R5

Recorded and verified contracts.

| row | verdict | command | exit |
|---|---|---|---|
| R5 | PROVEN | `python tools/test_host_interop_artifacts.py --only V-HIA-CONTRACTS` | 0 |
| R5/UNKNOWN | UNVERIFIED | `python tools/test_host_interop_artifacts.py --only V-HIA-CONTRACTS` | 0 |

- R5: 18 of 23 contract rows are PROVEN, each with a probe row and a doc id that resolve.
- R5/UNKNOWN: 5 rows are UNKNOWN (HOOKS-TRUST, TRUST, NOHOST-ATTACH, NOHOST-PIXELGC, NOHOST-SECTIONS) and stay UNVERIFIED.
- Probe reports: 01-probe-codex.json has 25 rows (13 PROVEN, 11 OBSERVED, 1 REFUTED); 01-probe-codex-mock.json has 14 rows (9 PROVEN, 4 OBSERVED, 1 INCONCLUSIVE).

## R9

Honest absence and host state.

| row | verdict | command | exit |
|---|---|---|---|
| R9/NOHOST | UNVERIFIED | `python tools/test_host_interop_probe.py` | 0 |
| R9/CCR | OBSERVED | `python tools/test_ccr_compat_observe.py` | 0 |
| R9/CONFLICTS | UNVERIFIED | `python tools/test_host_interop_artifacts.py --only V-HIA-DOCS` | 0 |
| R9/LIVENESS | OBSERVED | `python modules/liveness/reachability.py` | 1 |

- R9/NOHOST: no host API was found for attachment projection, pixel GC or section control on the scanned surfaces. Absence on the scanned surfaces is not absence on the host, so these stay UNVERIFIED and are documented as unsupported (target OFF).
- R9/CCR: CCR runs SHADOW on this host; no surface enforces in any observed start.
- R9/CONFLICTS: 7 documented conflicts. C-4, C-6 and C-7 are settled by probe rows. C-1, C-2 and C-3 are open and settle in P3 and P4. C-5 still reads open in 01-CODEX-CONTRACTS.md; the spec's Doc sources section records the canonical URL and fetch date of each doc it relies on, so it is settled in substance.
- R9/LIVENESS: the run exits 1 on standing debt (524 modules, 151 ORPHAN, 53 gate offenders). This phase added nothing under modules/, and no reported name is a file this phase added.

## Negative controls

- V-HIA-DOCS: 12 mutants rejected, minimal valid doc accepted.
- V-HIA-CONTRACTS: 14 mutants rejected, among them doc-only, non-decisive, dangling, unsettled and missing rows.
- V-HIA-SPEC-BINDING: unrelated, one-word and generic CCR tasks do not bind; two covers mutants unbind; a positive control binds.
- V-HIA-SPEC-AUTHORITY: 6 mutants rejected.
- V-HIA-SPEC-SECTIONS: 10 mutants rejected (budget 31, P1 budget 1, missing P4 AC, dangling contract id, projection raised above its contract, dropped requirement, changed cap-guard row, dropped replace rule, renamed Never heading, doc URL absent from 01-DOCS.md).
- V-HIA-EVIDENCE: 13 mutants rejected (verdict PASS, missing command, bad exit code, SC3 raised and lowered against CCR-MODE, mock count off by one, a real run claimed, ledger claimed present, a guard diff the reports do not hold, renamed section, dropped Q2, dropped control line, COMPLETE over a BLOCKED row).
- Earlier probe gates (V-HIP-*, V-CCRO-*, V-MOCK-*) carry their own poles; each phase gate run is listed under SC2, SC3 and R9 above.

## ~/.codex guard

- Config-class diffs: 0 in 01-probe-codex.json, 0 in 01-probe-codex-mock.json (real ~/.codex config-class files before versus after every probe and mock run).
- auth.json was never opened or hashed, per V-HIP-GUARD (present: true, hashed: false, opened: false).
- No file under ~/.claude was written by this plan; the Owner-side steps are recorded below and not performed.

## Codex runs

- Real codex runs: 0
- Mission ledger: absent (.planning/workstreams/host-interop/codex-run-ledger.jsonl is not created in Phase 1; P2 creates it together with its cap guard).
- Mock exec count: 20 (one JSON line each in 01-mock-exec-ledger.jsonl). Every mock exec ran against a loopback-only mock provider with no network egress and no spend, and each ledger row has counts_against_cap false.

## Owner steps and questions

- Owner steps: none required by Phase 1.
- Q1 Do the 20 loopback mock-provider execs count against the 30-run cap on real codex runs? The spec's run budget assumes they do not, and the table sums to 30 with P7 spending none.
- Q2 CCR COMPAT does not list the installed Claude Code build 2.1.330, so CCR runs SHADOW here. Bumping COMPAT is a CCR release action (tools/ccr_release.py writes under ~/.claude) that this workstream does not perform. Do you want it done, and when?

## Blockers

- None. No row in 01-probe-codex.json, 01-probe-codex-mock.json or 01-probe-ccr.json is BLOCKED. Open items are UNKNOWN or INCONCLUSIVE, not blockers: HOOKS-TRUST and TRUST (P4), NOHOST-* (documented unsupported).

## Phase verdict

Phase verdict: COMPLETE FOR PHASE SCOPE. SC1 PROVEN, SC2 PROVEN, SC3 OBSERVED, with no SC BLOCKED. Not upgraded: 5 contracts stay UNKNOWN and the 3 PLANNED assets stay UNVERIFIED until their phases.
