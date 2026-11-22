---
phase: 01-spec-and-host-contract-probe-p0
plan: 02
subsystem: host-interop / CCR compatibility observation
tags: [ccr, policy-ts, compat, receipts, observer, v-gates]
requires: []
provides:
  - "tools/ccr_compat_observe.py: host-version, COMPAT, pure-policy (node) and live-receipt observer for CCR"
  - "tools/test_ccr_compat_observe.py: V-CCRO-* gates (5 gates, mutant-driven)"
  - "01-probe-ccr.json: CCR-MODE row consumed by 01-EVIDENCE.md SC3 (plan 01-06)"
affects: [01-06, phase-5-ccr-policy-baseline]
tech-stack:
  added: []
  patterns: ["policy.ts is the single authority: node imports a hashed scratch copy, no Python re-implementation", "every gate driven from both poles with a mutant that must be caught"]
key-files:
  created:
    - tools/ccr_compat_observe.py
    - tools/test_ccr_compat_observe.py
    - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-probe-ccr.json
  modified: []
key-decisions:
  - "CCR-MODE is OBSERVED only when live receipts and policy.ts's own node-computed verdict agree; disagreement or an unavailable pure verdict gives UNVERIFIED, never upgraded"
  - "The active release (~/.claude/ccr/active) governs; the worktree mod is a second, labelled subject"
  - "Receipt lines are reduced to seven allowlisted fields inside the reader; sid, repoKey and release paths never reach the report"
requirements-completed: [R5, R9]
status: complete
estimate:
  tokens: 70000
  tasks: 2
  confidence: low
actuals:
  tokens: 16600   # chars/4 over the three committed files (66,380 chars), same scale as the estimate
  tasks: 2
  commits: 2      # MEASURED: git rev-list --count ${PLAN_HEAD_BEFORE}..HEAD at SUMMARY write (task commits only; the docs commit follows)
plan_head_before: b09444ec5c532f0ae9edbd32c279a0525627e78e
duration: "single session"
completed: 2026-11-22
---

# Phase 1 Plan 02: CCR mode observation Summary

**Claude Code 2.1.330 on this host runs CCR in SHADOW, observed from 86 live start receipts (all compatible:false) plus 86 compat SHADOW receipts, and confirmed by policy.ts's own verdict executed by node (COMPAT ends at 2.1.318).**

## What was built

- `tools/ccr_compat_observe.py` (stdlib only). `claude --version` is the only claude subcommand it spawns. `policy_verdict()` copies a policy.ts to a scratch dir under %TEMP%, checks the copy's sha256 against the source, and has node 24.15.0 import the copy (`--experimental-strip-types`, URL and version as process args). It prints `compatible`, `compatStatus`, `effectiveModes` and `COMPAT` computed by the file itself. There is no Python fallback: an old node or a strip-types failure gives BLOCKED.
- `read_compat()` (None on any parse doubt, `[]` only for a real empty array), `read_state_overrides()` (OFF, modes.json), `aggregate_receipts()` (streams the newest 400 files inside a 14-day window, keeps only start/compat lines, seven allowlisted fields), `classify_mode()` (SHADOW_OBSERVED / COMPATIBLE_OBSERVED / INCONSISTENT / UNVERIFIED) and `guard_snapshot()` (sha256 of settings.json, CLAUDE.md and every file under ccr/active).
- `tools/test_ccr_compat_observe.py`: V-CCRO-SINGLE-AUTHORITY, V-CCRO-TRACER, V-CCRO-COMPAT-PARSE, V-CCRO-RECEIPTS, V-CCRO-LIVE.

## Observed results (01-probe-ccr.json, 12 rows)

| Row | Verdict | Finding |
|---|---|---|
| CCR-HOST-VERSION | OBSERVED | 2.1.330 |
| CCR-PURE-HOST (active policy, governing) | OBSERVED | compatible false, shadowed true, status "CCR SHADOW: host 2.1.330 not in COMPAT"; effective main/subagent/unit/project all shadow; node v24.15.0; policy sha256 8a0de9d609c5... |
| CCR-PURE-CONTROL-MEMBER / -EMPTY | OBSERVED | first COMPAT member (2.1.296) compatible and not shadowed; empty string incompatible |
| CCR-COMPAT-ACTIVE / -WORKTREE / -EQUAL | OBSERVED | both lists are the same 8 members, 2.1.296 through 2.1.318; parser equals node's own COMPAT |
| CCR-PURE-HOST-WORKTREE | OBSERVED | same verdict as the active policy |
| CCR-STATE-OVERRIDES | OBSERVED | no state/OFF, no modes.json: release defaults apply |
| CCR-RECEIPTS-AGGREGATE | OBSERVED | 390 in-window files streamed (2,171 total), 1,029 start/compat lines kept, 0 corrupt |
| CCR-MODE | OBSERVED, mode SHADOW | 86 starts for 2.1.330, 86 compatible:false, 0 true, 86 compat SHADOW; all from release 0.1.0-05998d9a, which is the active release; no surface enforcing in any observed start |

R9 consequence: on this host, today, CCR gives no enforcement on any surface. The host auto-updated past the COMPAT list (last member 2.1.318): every version from 2.1.319 observed in the receipts (10 versions) shows compatible:false with a matching compat SHADOW receipt, in line with the CLASS 0 note in policy.ts. The earlier SessionStart SHADOW line was a hint; the receipts are the evidence and they agree.

Two real-data oddities the classifier handles and the report records: 2.1.309 has 2 incompatible starts and no compat receipt (INCONSISTENT by construction, from an older release), and 2.1.318 is mixed (1 compatible, 2 not, across two release ids).

## Verification

`python tools/test_ccr_compat_observe.py` exit 0, 5 OK / 0 FAIL / 0 UNMEASURED (observed):

- V-CCRO-SINGLE-AUTHORITY: a scratch policy.ts whose COMPAT holds `9.9.9-hip-sentinel` flips the verdict for the sentinel (compatible true, status null) and for the host version (false); the unmodified copy gives the opposite. A Python-copy mutant is caught. Source policy.ts hashes unchanged.
- V-CCRO-TRACER: four tracer rows, member control true, empty control false, host row names the active policy path and its sha256, `git status mods/` clean (Git for Windows).
- V-CCRO-COMPAT-PARSE: 9 cases including unterminated bracket, empty array, duplicates, non-string member; the `or []` mutant is caught.
- V-CCRO-RECEIPTS: fixture gives SHADOW_OBSERVED / COMPATIBLE_OBSERVED / UNVERIFIED, one corrupt line without raising; removing the compat line gives INCONSISTENT; an out-of-window file drops out; `max_files` caps; no sid, repoKey or release path in the aggregate; a mutant that ignores the compat receipt is caught.
- V-CCRO-LIVE: 9 guarded files (settings.json, CLAUDE.md, 7 under ccr/active) hash-equal before and after; the guard is first proven able to fail on a fake tree; report has CCR-MODE and no `sid`/`repoKey`.

Tracer feedback gate: `<verify>` re-run end to end after Task 1 (2 OK) before expanding.

## Deviations from Plan

**1. [Rule 3 - Blocking] Wrong git oracle in the V-CCRO-TRACER mods/ check**
- **Found during:** Task 1
- **Issue:** the gate's `git status mods/` used the first `git` on PATH (an MSYS git without this clone's `core.autocrlf=true`), which reported 6,582 false modifications including all of mods/. The gate failed although mods/ was untouched.
- **Fix:** the gate now prefers `C:\Program Files\Git\cmd\git.exe`, falling back to PATH. Confirmed with that exe: only the 3 pre-existing modified files and the pre-existing untracked files appear.
- **Files modified:** tools/test_ccr_compat_observe.py
- **Commit:** 1e160cfe

**2. [Rule 1 - Bug] Test helper reused scratch directory names** (second call of `single_authority_failures` collided). Fixed with `mkdtemp` per scratch policy before the first commit. No separate commit.

No architectural changes, no auth gates, no package installs.

## Limits to carry forward

- "Corrupt" lines are counted only when they carry an `"ev":"start"` or `"ev":"compat"` marker and then fail to parse. A corrupt line with no marker is not detectable without parsing every tool-result line (666 MB of receipts on this host). The row says so.
- The receipt window is the newest 400 files within 14 days, chosen by file mtime. That bounds the cost, and it means the SHADOW observation covers the last two weeks of this host, not its whole history.
- Receipts prove what ran in past sessions; the pure verdict proves what the current active policy computes. Both are recorded, and CCR-MODE rests on their agreement. The running session's own start receipt is not separately identified (sid is deliberately not kept).
- The CCR policy.test.ts regression baseline stays with Phase 5 (R21), as planned.

## Known Stubs

None.

## Threat Flags

None. T-01-08 to T-01-11 mitigations are implemented and gated (scratch copy + `--version` only + before/after hash, process-arg passing and sha check, seven-field allowlist, UNVERIFIED on disagreement).

## Self-Check: PASSED

- FOUND: tools/ccr_compat_observe.py, tools/test_ccr_compat_observe.py, 01-probe-ccr.json (CCR-MODE row present, no sid/repoKey)
- FOUND commits: 1e160cfe (Task 1), d3264d48 (Task 2)
- mods/ and ~/.claude untouched (V-CCRO-TRACER, V-CCRO-LIVE)
