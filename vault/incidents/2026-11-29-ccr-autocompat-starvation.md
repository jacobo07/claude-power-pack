# Incident 2026-11-29: CCR host compatibility starved for 14 host versions

## What happened
- Every CCR enforce surface (subagent, unit, project) ran in SHADOW on Claude Code 2.1.319..2.1.332 because
  `compatible = COMPAT.includes(version)` was one boolean shadowing all four surfaces. On 2.1.332 alone: 56 session
  starts over 4.6 days (2026-11-25 02:39 -> 2026-11-29 17:38), all `compatible:false`.
- An automatic path already existed (`tools/ccr_compat_gate.py auto`, task PP-CCRCompatAuto). It never recovered:
  25 runs across 12 versions stopped `NO_ROOM` ("lease room 1,940,561 < 2,000,000; nothing was spent"). The floor was
  static and above a lease that was never refilled. 2.1.330 was certified by hand.
- First fix (floor 1.5M, grant 1.7M) was sized to SPEND (0.85-0.95M measured) instead of ROOM. The 18:56 auto probe on
  2.1.332 spent 947,089 tokens and the goal-budget hook refused its Agent/Bash calls at 425k-552k used ("less than one
  call left"). Result: S1a/S1b/S2 INCONCLUSIVE and S3 FAIL, all hook refusals, none a host reading.

## Root causes
1. A static spend threshold with no forward path: UNKNOWN was terminal.
2. One boolean coupled four independent host contracts (S1b/S2 subagent, S3 project, S4 deferral, S5 sections).
3. Room was sized from spend; the estate hook reserves ~300k per live probe session (~8 sessions = ~2.4M room).
4. The judge read a budget-hook refusal as a host FAIL.

## Fix (branch ccr/autocompat, tree C:\Users\User\Apps\pp-ccr-autocompat)
- 7bc370bc8 guard-sized floor + per-version probe grant (now 3.0M floor, 4.0M grant, max 3 per 7 days).
- c4fbd4564 PP-CCRCompatAuto hourly from the autocompat tree.
- 4b37e4d44 per-surface compat from a release-bound certificate; COMPAT is the seed only.
- bfe1b3d4b certify by certificate (no COMPAT edit, no release), health, demotion.
- cc7841048 a probe refused by the goal-budget hook measures nothing (judge, room, re-probe).
- Release 0.1.0-6937bbb6 (source cc7841048) activated 2026-11-29 20:04:35. Verified by a fresh headless start:
  `releaseId 0.1.0-6937bbb6`, `compat.basis unknown`, per-surface states, singleflight `pending-2.1.332.json` written.
- The budget-refused verdict was renamed `verdict-2.1.332.artifact-budget-refusal-20261129T1902.json` (evidence kept),
  so the next hourly run re-probes.

## Still open
- 2.1.332 is not certified yet. The re-probe needs >= 3,000 MB free RAM; the host had ~1,050 MB at 20:04.
- Lease L33 (1.7M, `ccr-compat:2.1.310`) was opened on the live `ccr` ledger by a test run before the fixture guard.

## Rules
UKDL: HR-ROOM-IS-NOT-SPEND-001, PR-PER-SURFACE-DEPENDENCY-COMPAT-001, T-BUDGET-REFUSAL-READ-AS-HOST-FAIL-001.
CBR candidate: External Dependency Compatibility Ratchet (stays CANDIDATE until a second dependency proves it).
