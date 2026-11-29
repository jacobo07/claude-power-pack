# RESUMPTION — CCR AutoCompat (2026-11-29, updated 20:15)

## 1. Goal
Plan (authoritative copy): `C:\Users\User\.claude\skills\claude-power-pack\vault\plans\ccr-autocompat-20261129.md`
(uncommitted in the main tree). Owner approved with "GO AUTOCOMPAT". Tree: `C:\Users\User\Apps\pp-ccr-autocompat`,
branch `ccr/autocompat` (from feature/host-interop, the release source of the CCR release).

## 2. Done (git-log-verified)
48cacd5d4 import gate · 7bc370bc8 auto unstarved · c4fbd4564 task hourly · 4b37e4d44 per-surface runtime
· bfe1b3d4b certify/health/demote · cc7841048 probe judge + room fix · T5 docs commit (incident, UKDL, spec item 8).
Release 0.1.0-6937bbb6 (source cc7841048) ACTIVE since 20:04:35, rollback = `tools/ccr_release.py rollback`
(prev 0.1.0-a81b5d76). Gates this session on cc7841048: compat 82/82, release 24/24, plugin 47/0.
Fresh headless start verified: releaseId 0.1.0-6937bbb6, compat.basis unknown, per-surface states,
`~/.claude/ccr/state/compat/pending-2.1.332.json` written; health = CERTIFYING.

## 3. State of the world
- Host 2.1.332, all surfaces SHADOW until a certificate exists (correct: no certificate yet).
- Budget-refused verdict renamed `vault/programs/ccr/compat/*.artifact-budget-refusal-20261129T1902.json`; the next
  hourly `auto` sees the verdict absent and re-probes.
- Blocker: the probe needs >= 3,000 MB free RAM; host had ~1,050 MB. Until RAM frees, auto stops NO_RAM, nothing spent.
- Cross-plane EVIDENCE (Owner chose "GEX44 as evidence only", 2026-11-29): probe of this tree's HEAD 476dfae52 on GEX44
  (Linux, private Claude Code 2.1.332 at ~/.local/claude-332, isolated dir ~/ccr-plane-probe/476dfae52, no budget hook),
  2026-11-30 00:15-00:18: S1a..S5 all PASS, spent 1,078,127 (S1b ratio 0.22; S3 rewrite through next(e), ran once;
  S4 79 tools deferred). Files: `vault/programs/ccr/compat/plane-linux-gex44/*.linux-gex44-20261130T0018.json`, kept
  OUTSIDE the verdict path on purpose: it says 2.1.332 did not break the host contract on Linux; it does NOT certify
  win32 (certify() stamps the writer's platform). The laptop probe is still the only certification.

## 4. Next (in order)
1. After an hourly run with >= 3,000 MB free: read `vault/programs/ccr/compat/auto-2.1.332.jsonl` tail; expect
   grant -> reprobe -> certificate `~/.claude/ccr/state/compat/2.1.332.json`; then one fresh start must show
   effective subagent=enforce. Any FAIL case: only that surface stays shadow.
2. T4 holdouts/mutants (zero model) not yet written beyond the 82 gates; review against plan T4 list.

## 5. Debt
L33 test lease (1 of 3 weekly grants used); register.ts types unchecked (no tsc on host); main-tree plan file
uncommitted; liveness 53 offenders are pre-existing (branch touches no modules/).
