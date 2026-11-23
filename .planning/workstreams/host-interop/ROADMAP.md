# Roadmap: HOST-INTEROP -- one CPP core, Claude Code and Codex as verified hosts, CCR parity per surface

Plan of record: the inline plan approved by the Owner on 2026-11-22 (four answers: plan "Approve as is",
global `~/.codex` writes "Yes, with backup", Codex spend "Up to ~30 short runs", long-run "Arm /cpp-gsd-long").
Requirements: `REQUIREMENTS.md` (the 27-point done contract). Mode: EXECUTION. The one ULTRA-class decision is
already settled, see "Architecture decision" below. Do not re-open it.

## Reality at arm time (2026-11-22, observed)

- Hosts: `codex-cli 0.153.4` at `C:\Users\User\AppData\Local\Programs\OpenAI\Codex\bin\codex.exe`;
  `claude 2.1.330` at `C:\Users\User\.local\bin\claude.exe`.
- `codex features list`: `hooks` stable/true, `goals` stable/true, `context_management` under development/false.
- `~/.codex/skills` holds only `.system` (OpenAI's). No `AGENTS.md` in repo or `~/.codex`. `config.toml` has
  `model`, two `[projects]` trust entries, no `hooks`, no `mcp_servers`. => Codex consumes nothing of CPP today.
- Existing Codex owner: `modules/gsd_x/goal/providers/codex.py` (Codex as an epoch WORKER, gate
  `tools/test_gsd_x_goal_codex_provider.py`). Reuse it for real `codex exec` runs; do not write a second runner.
- CCR: `mods/cpp-cognitive-runtime/` is a Claude Code mod (`hooks/hooks.json` -> `register.ts`, `$.tool.register`).
  `hooks/policy.ts` is pure and exported (modes, linking, work units, projection, pixel GC, rotate advice), with
  `policy.test.ts`. `COMPAT` lists Claude Code 2.1.296..2.1.318 only; the installed Claude Code is 2.1.330 =>
  by `compatStatus` CCR should be SHADOW on this host today. Verify, do not assume.
- Installer: `tools/install_global_core.py` (HOME/.claude only: backups, GC, hook registration).

## Architecture decision (settled, Owner-approved)

Functional parity PER SURFACE, never a request-rewriting gateway/proxy (touches auth, fragile across weekly
Codex releases, would manufacture equivalence). `policy.ts` stays the ONE policy authority; the Codex adapter
imports it, never re-implements it. Per-host COMPAT: an unknown host version runs SHADOW.

| CCR capability | Codex mechanism | Target |
|---|---|---|
| Instruction linking / kernel | `AGENTS.md` compiled from the CLAUDE.md kernel (byte budget) | certify |
| Lean skill/agent listing | Codex native skills (name+description progressive disclosure) | certify |
| Context page faults | CCR MCP `page` server registered in Codex `mcp_servers` | certify |
| Tool output projection | Codex `PostToolUse` hook ONLY IF its contract can replace output (probe empirically) | else SHADOW/OFF documented |
| Token accounting / receipts | `token_count` events in `~/.codex/sessions` rollouts | SHADOW certify |
| Attachment projection, Pixel GC, sections | no host API | OFF, uncertified, with evidence |
| Subagent optimization | Codex subagent contract UNKNOWN | measure |

## Operating constraints (every phase)

- Work ONLY in this worktree `C:\Users\User\Apps\pp-host-interop`, branch `feature/host-interop`. Never write the
  main checkout `C:\Users\User\.claude\skills\claude-power-pack` (other sessions are live there). NEVER push,
  never deploy, never change credentials. `~/.codex/auth.json` is never read, copied or written.
- Git: `& 'C:\Program Files\Git\cmd\git.exe' -C C:\Users\User\Apps\pp-host-interop ...`. Python:
  `C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe`, `$env:PYTHONIOENCODING='utf-8'`.
  Micro-commits, pathspec-scoped (`git commit -F <msgfile> -- <paths>`), verify `git log -1 --format=%s` after each.
- Global writes AUTHORIZED only under `~/.codex/` (skills, AGENTS.md, hooks, `mcp_servers`/hooks in
  `config.toml`), always: `--dry-run` first, timestamped backup, ownership manifest, rollback verified
  byte-for-byte. Writes to `~/.claude/settings.json`, `~/.claude/CLAUDE.md`, `~/.claude/hooks/` are OWNER STEPS:
  write them into the phase EVIDENCE.md, do not perform them (HR-001).
- Real `codex exec` runs: HARD CAP 30 for the whole mission, counted in
  `.planning/workstreams/host-interop/codex-run-ledger.jsonl` (one row per run: ts, phase, purpose, exit code,
  session id). The 31st run is refused by the harness, not by memory.
- Never ask the Owner mid-run: write the blocker into the phase EVIDENCE.md, mark the phase BLOCKED, continue.
- Every phase ends with `.planning/workstreams/host-interop/phases/<NN>-*/EVIDENCE.md`: commands, exit codes,
  observed output, verdict PROVEN / OBSERVED / UNVERIFIED / BLOCKED (never upgraded). Every positive check is
  paired with a negative control that must go RED on the real defect.
- On any failure apply `C:\Users\User\Downloads\Promptsss\Prompts pa iterar\Universal\iteracion-avanzada-universal.txt`
  (REALITY CHECK, class 0-6, empirical done-gate, UKDL seed). Two equivalent failures => change method.
- New modules: declare in `vault/liveness/reachability_registry.json` in the same commit, or wire them.
- Read `governance/KNOWN_FALSE_POSITIVES.md` first on any confusing hook/gate signal.

## GEX44 plane (from 2026-11-23, Owner "armalo en GEX44"; overrides the Windows paths above)

The laptop mission m-da426478e6ca HALTED at 12/12 cycles and re-arming was refused by RAM admission (2.2 GB < 3 GB).
The run continues on GEX44 (Linux 6.8, 20 cores, ~48 GB free) in the clone `~/missions/host-interop`, branch
`feature/host-interop`. Observed there: `codex-cli 0.155.1` (`/usr/local/bin/codex`, logged in), Claude Code 2.1.325.

- Use Bash, `python3`, plain `git` in the clone. Commits need repo-local identity (already set in the clone). NEVER push
  from GEX44; the laptop fetches the branch back.
- GEX44's global `~/.codex` is SHARED with other missions' Codex runs (ascension runner, gsd_x codex provider). Do NOT
  write it (no skills, AGENTS.md, hooks or mcp_servers there), and never read/copy `~/.codex/auth.json`. Global-install
  behaviour was already proven on the laptop in Phase 2; on GEX44 use a temp `CODEX_HOME` for mock/loopback runs and
  PROJECT-scope assets (repo AGENTS.md, project skills/config in the clone) for real counted runs. If a surface can
  only be proven through the global `~/.codex`, record it as an OWNER STEP and continue.
- Codex 0.155.1 (GEX44) is a different host version from 0.153.4 (laptop): per-host COMPAT certifies each separately;
  nothing certified on one inherits to the other. Laptop-only items (Windows hooks, laptop `~/.codex`, laptop
  Claude Code 2.1.330 CCR mode) are marked LAPTOP-PLANE UNJUDGED, never inferred from GEX44.
- Owner D2 (RESUMPTION_FILE.md) applies: one extra real counted run to close Phase 2 SC4, through the run-cap guard.
- Real-run cap (30) and ledger travel with the repo; GEX44 runs are counted in the same ledger.

## Phases

- [x] **Phase 1: Spec and host contract probe (P0)** - SDD T2 spec with covers/AC/rollback; Codex contracts verified live (completed 2026-11-22)
- [x] **Phase 2: Three-mode installer (P1)** - install_global_core.py --host claude|codex|both, skills + AGENTS.md, manifest, dry-run/repair/rollback
- [ ] **Phase 3: Host-neutral hooks on Codex (P2)** - secret firewall + destructive guard as Codex hooks, negative control in a real run
- [ ] **Phase 4: CCR Codex adapter (P3)** - policy.ts as single authority, MCP page, SHADOW receipts, PostToolUse probe, per-host COMPAT
- [ ] **Phase 5: Cross-host conformance (P4)** - tools/test_host_interop.py real-run matrix + mutants that must go RED
- [ ] **Phase 6: Bounded CCR benchmark (P5)** - OFF/SHADOW/ENFORCE x 3 tasks on Codex, declared methodology
- [ ] **Phase 7: Institutional ratchet and fresh-agent test (P6)** - UKDL/HR, liveness, verify_spp per-host declaration, docs, RESUMPTION_FILE.md

## Phase Details

### Phase 1: Spec and host contract probe (P0)

**Goal**: The integration is designed from verified Codex contracts, not from memory.
**Depends on**: Nothing
**Requirements**: R3, R5, R9
**Success Criteria**:

1. `vault/specs/host-interop.md` exists: PRD, architecture (table above), AC per phase, rollback, `covers:` tokens.
2. Codex contracts verified from the installed binary (`codex --help`, `codex features`, `codex mcp`, `codex plugin`,
   `codex doctor`) and current official docs: AGENTS.md lookup order, skills dir and SKILL.md format, hooks config
   location + events + whether PostToolUse can REPLACE output, MCP config, subagents. Each recorded PROVEN/UNKNOWN.
3. Claude Code 2.1.330 vs CCR COMPAT: observed CCR mode on this host recorded.

**Plans:** 6/6 plans complete

Plans:

- [x] 01-01-PLAN.md â€” Codex static contract probe (allowlisted, sandboxed, snapshot-guarded; zero model runs) -> 01-probe-codex.json [wave 1]
- [x] 01-02-PLAN.md â€” CCR mode observation on Claude Code 2.1.330 (policy.ts verdict via node + live receipts) -> 01-probe-ccr.json [wave 1]
- [x] 01-03-PLAN.md â€” Official/shipped/tag-pinned docs capture per contract, with conflicts -> 01-DOCS.md [wave 1]
- [x] 01-04-PLAN.md â€” Loopback mock-provider harness: AGENTS.md, skills, tool list, hooks, PostToolUse replace -> 01-probe-codex-mock.json [wave 2]
- [x] 01-05-PLAN.md â€” Contract table PROVEN/UNKNOWN with decisive probe rows + architecture mapping -> 01-CODEX-CONTRACTS.md [wave 3]
- [x] 01-06-PLAN.md â€” SDD T2 spec vault/specs/host-interop.md (authority map, AC, rollback, budget) + 01-EVIDENCE.md [wave 4]

### Phase 2: Three-mode installer (P1)

**Goal**: One command installs CPP for Claude only, Codex only, or both; idempotent and reversible.
**Depends on**: Phase 1
**Requirements**: R1, R2, R4, R6, R15, R16, R20
**Success Criteria**:

1. `--host codex` works with `claude` absent from PATH; `--host claude` unchanged behaviour with `codex` absent.
2. Skills projected from the SSOT inventory (only host-compatible ones, declared per skill); global + repo AGENTS.md
   compiled from the kernel within a byte budget; ownership manifest; second run is a no-op (idempotent).
3. `--rollback` restores `config.toml` and every touched file byte-for-byte (hash evidence); drift detected.
4. A real `codex exec` session lists and uses one CPP skill without `claude` (counted run).

**Plans:** 5/6 plans executed

Plans:

- [x] 02-01-PLAN.md â€” tracer: `--host claude|codex|both`, one skill into a temp CODEX_HOME, claude-unchanged gate, ps1 passthrough, liveness [wave 1]
- [x] 02-02-PLAN.md â€” skills inventory (33) and projection validated by Codex quick_validate, fail-closed [wave 2]
- [x] 02-03-PLAN.md â€” AGENTS.md compiler (kernel global, CLAUDE.md repo) within project_doc_max_bytes [wave 2]
- [x] 02-04-PLAN.md â€” ownership manifest, backup, no-op rerun, --check/--repair/--rollback, config.toml block, guards [wave 3]
- [x] 02-05-PLAN.md â€” run-cap ledger (31st refused), CodexProvider wrapper, mock-exec ledger, loopback discovery gate [wave 4]
- [x] 02-06-PLAN.md â€” real ~/.codex apply/rollback, two counted codex exec runs, 02-EVIDENCE.md [wave 5]

### Phase 3: Host-neutral hooks on Codex (P2)

**Goal**: Safety hooks that matter on both hosts actually fire in Codex.
**Depends on**: Phase 2
**Requirements**: R7, R18, R20
**Success Criteria**:

1. Secret firewall and destructive guard registered as Codex hooks via the installer.
2. Real run: a fixture secret write is blocked (RED path observed) and a clean write passes (control).
3. Hooks absent / unauthorized / incompatible states are reported, never silent.

### Phase 4: CCR Codex adapter (P3)

**Goal**: CCR benefits reach Codex where the host allows, with one policy authority.
**Depends on**: Phase 3
**Requirements**: R8, R9, R10, R11, R12, R13, R28
**Success Criteria**:

0. (Owner D1 Q2, R28) Claude Code 2.1.330 is certified for CCR and the COMPAT bump released through `tools/ccr_release.py` (writes under ~/.claude authorized) with rollback proven; an autonomous re-certification loop runs the CCR gates in SHADOW for any installed host version missing from COMPAT (Claude Code, and per-host Codex COMPAT): all green releases the bump with rollback and a receipt, any red stays SHADOW and is surfaced, and no version enters COMPAT without its gates green (negative control: a red gate leaves COMPAT unchanged).
1. Adapter imports `policy.ts` (no duplicated policy logic; grep proves it). Per-host COMPAT; unknown version => SHADOW.
2. MCP `page` server registered in Codex and a page fault resolved in a real run (deferred data recoverable).
3. SHADOW receipts computed from `~/.codex/sessions` token_count events of a real run.
4. PostToolUse replace capability probed empirically: ENFORCE projection only if PROVEN, else documented OFF.
5. OFF/SHADOW/ENFORCE and kill switch work with a broken install (negative control).

### Phase 5: Cross-host conformance (P4)

**Goal**: A suite that proves both hosts' behaviour and fails on real defects.
**Depends on**: Phase 4
**Requirements**: R6, R7, R18, R19, R21
**Success Criteria**:

1. `tools/test_host_interop.py` covers the Phase J matrix and the Phase T historical replays that are exercisable
   here; unexercisable cells listed UNVERIFIED with reason (e.g. Linux/macOS, cloud).
2. Each check has a mutant that turns it RED; mutation results recorded.
3. Claude Code regression: existing gates still green (`tools/verify_spp.py`, CCR `policy.test.ts`).

### Phase 6: Bounded CCR benchmark (P5)

**Goal**: Measured, not estimated, effect of CCR on Codex.
**Depends on**: Phase 5
**Requirements**: R14
**Success Criteria**:

1. 3 modes x 3 short tasks on Codex within the run cap; tokens from rollouts, quality by a pre-declared check.
2. Methodology, variance limits and host-native optimizations (not CCR's) stated; no extrapolation from Claude.

### Phase 7: Institutional ratchet and fresh-agent test (P6)

**Goal**: The next build on any host starts from this baseline.
**Depends on**: Phase 6
**Requirements**: R17, R22, R23, R24, R25, R26, R27
**Success Criteria**:

1. UKDL entries (HR / PR / T) for each incident found, narrowest scope, no duplicates.
2. Liveness: every new module reachable or declared; `python modules/liveness/reachability.py` exit 0 for new names.
3. Ratchet: a new capability without a per-host compatibility declaration fails a gate (proved with a fixture).
4. `docs/host-interop.md` + `RESUMPTION_FILE.md`: a fresh agent can find what is installed/active/versioned,
   run CCR, check sync, diagnose, verify, roll back, and the next task.
5. Final verdict: COMPLETE FOR AUTONOMOUS SCOPE or NOT COMPLETE, never a false COMPLETE AND PROVEN.

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Spec and host contract probe | 6/6 | Complete    | 2026-11-22 |
| 2. Three-mode installer | 4/6 | In Progress|  |
| 3. Host-neutral hooks on Codex | 0/0 | Not started | - |
| 4. CCR Codex adapter | 0/0 | Not started | - |
| 5. Cross-host conformance | 0/0 | Not started | - |
| 6. Bounded CCR benchmark | 0/0 | Not started | - |
| 7. Institutional ratchet and fresh-agent test | 0/0 | Not started | - |
