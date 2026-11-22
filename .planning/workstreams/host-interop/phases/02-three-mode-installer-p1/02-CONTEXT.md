# Phase 2: Three-mode installer (P1) - Context

**Gathered:** 2026-11-22
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss), grounded in Phase 1 evidence and Owner directive D1

<domain>
## Phase Boundary

One command installs CPP for Claude only, Codex only, or both; idempotent and reversible. Requirements R1, R2, R4, R6,
R15, R16, R20. Success criteria are in ROADMAP.md Phase 2 and spec ACs AC-P2-1..3 (`vault/specs/host-interop.md`).
Hooks (P3), CCR adapter and MCP page registration (P4) are out of scope; the installer only needs to leave a clean
seam for them (manifest-owned entries, rollback covering config.toml).

</domain>

<decisions>
## Implementation Decisions

(Unattended run: each answer is the recommended one, chosen from Phase 1 evidence; all are reversible and internal.)

### Installer shape
- Extend `tools/install_global_core.py` with `--host claude|codex|both` (default `claude` = unchanged behaviour, so R2 holds).
  The Codex half lives in a new importable module (e.g. `modules/host_interop/`), not inlined into the 692-line script.
  New module declared in `vault/liveness/reachability_registry.json` or wired in the same commit.
- `--host codex` must not require `claude` on PATH; `--host claude` must not require `codex`. Tested with PATH-without-X arms
  plus a mutant that goes RED.
- Modes: `--dry-run` (default first step, writes nothing), apply, `--rollback`, `--check` (drift report, exit non-zero on drift).

### Codex targets (CODEX_HOME, default ~/.codex; overridable for tests)
- Skills projected into `CODEX_HOME/skills/<name>/SKILL.md` from `tools/_inventory/skills.json`; only skills declared
  host-compatible for codex (per-skill declaration, absent = not projected). Description always quoted (Phase 1 HIP-SKILL-VALIDATE
  REFUTED unquoted ": "); every generated skill must pass Codex's shipped `quick_validate.py`.
- Global `CODEX_HOME/AGENTS.md` and repo `AGENTS.md` compiled from kernel (`mods/cpp-cognitive-runtime/kernel/HARD-RULES-DIGEST.md`)
  plus CLAUDE.md, with a generated-file header, truncated by section priority to stay under `project_doc_max_bytes`
  (read from the installed Codex contract, not hard-coded from memory); over-budget kernel mutant must go RED. AGENTS.md is derived, never an authority.
- `config.toml`: only touched when needed; edits are minimal, manifest-owned, and restored byte-for-byte by rollback. Never touch `[projects]` trust entries or `model`.
- `auth.json` is never opened, hashed or written (V-HIP-GUARD pattern reused).

### Safety and reversibility
- Timestamped backup of every pre-existing touched file; ownership manifest (path, sha256 before/after, owner=cpp-host-interop);
  files not in the manifest are never modified or deleted. Second run is a no-op (hash-equal, zero writes). Drift (owned file changed
  since manifest) is detected and reported, never silently overwritten (needs `--repair`).
- Rollback proof: sha256 of every touched file before install vs after rollback, equal. Tests use a temp CODEX_HOME; the real
  `~/.codex` run is dry-run first, then applied (Owner authorized with backup).
- No writes under `~/.claude` for `--host codex`; Claude-side registrations stay existing behaviour.

### Real run
- Two counted real `codex exec` runs (spec budget P2 = 2): one lists and uses a CPP skill, one confirms AGENTS.md is read, both without
  `claude` on PATH. Reuse `modules/gsd_x/goal/providers/codex.py`; no second runner. A cap guard writes
  `.planning/workstreams/host-interop/codex-run-ledger.jsonl` (created here) and refuses the 31st real run in code. Loopback mock execs are
  ledgered separately with counts_against_cap false (Owner D1 Q1 = NO).

### Claude's Discretion
Module layout, manifest file format, skill compatibility field name, CLI flag spelling beyond `--host`/`--dry-run`/`--rollback`.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `tools/install_global_core.py` (HOME/.claude only: backups, GC, hook registration); `tools/_inventory/skills.json` (SSOT inventory).
- Phase 1 probes and gates: `tools/host_interop_probe.py`, `tools/test_codex_mock_provider.py` (loopback mock provider, ledger),
  `tools/test_host_interop_artifacts.py`; contracts in `01-CODEX-CONTRACTS.md`.
- `modules/gsd_x/goal/providers/codex.py` for real execs.

### Established Patterns
- Gate-per-feature `tools/test_*.py` with V-* ids, each positive check paired with a mutant that must go RED.
- Pathspec micro-commits; PowerShell gates (Git Bash has no resolvable `~`).

### Integration Points
- `CODEX_HOME/config.toml`, `CODEX_HOME/skills`, `CODEX_HOME/AGENTS.md`, repo `AGENTS.md`; manifest consumed later by P3 hooks and P4 MCP registration.

</code_context>

<specifics>
## Specific Ideas

Owner directive D1: loopback mock execs do not count against the 30-run cap. Q2 (CCR COMPAT bump for Claude Code 2.1.330 and an
autonomous re-certification loop) belongs to the CCR phases (P4/P5) and is not part of this installer phase.

</specifics>

<deferred>
## Deferred Ideas

- Codex hooks registration (Phase 3); MCP `page` registration and per-host COMPAT (Phase 4); autonomous COMPAT re-certification loop (D1 Q2, P4/P5).

</deferred>
