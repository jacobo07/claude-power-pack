---
phase: 01-spec-and-host-contract-probe-p0
plan: 01
subsystem: host-interop
tags: [codex, contract-probe, introspection, allowlist, discriminating-arms]
status: complete

requires:
  - phase: none
    provides: first plan of the workstream
provides:
  - tools/host_interop_probe.py, an allowlisted, sandboxed, snapshot-guarded Codex introspection probe and report writer
  - tools/test_host_interop_probe.py, ten V-HIP-* gates
  - 01-probe-codex.json, 25 rows with arms, verdicts and reasons for codex-cli 0.153.4
affects: [01-04 (guard import), 01-05 (CODEX-CONTRACTS table cites HIP-* row ids), 01-06]

estimate:
  tokens: 120000
  tasks: 3
actuals:
  tokens: 42512
  tasks: 3
  commits: 3
plan_head_before: 93af9d1863802f4771e3f428362eedb58529e3b1

tech-stack:
  added: []
  patterns:
    - "Allowlist (not denylist) of argv forms; refusal happens before a process exists"
    - "Every PROVEN verdict comes from discriminate(): a positive arm and a negative control that disagree"
    - "Before/after snapshot of the real ~/.codex config-class set; auth* names are stat-only, checked before any read"

key-files:
  created:
    - tools/host_interop_probe.py
    - tools/test_host_interop_probe.py
    - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-probe-codex.json
  modified: []

key-decisions:
  - "Real-home calls limited to --version, help, features list and mcp list; doctor and mcp add/remove run only in sandbox homes"
  - "A binary-literal hit is recorded as a hint, never as a proven contract"

requirements-completed: [R5, R9]
---

# Phase 1 Plan 01: Codex contract probe Summary

A stdlib-only probe that interrogates the installed codex-cli 0.153.4 through an argv allowlist (zero model-reaching runs), and a committed 25-row report in which every PROVEN verdict was decided by arms that disagree.

## Tasks

| Task | Name | Commit |
|---|---|---|
| 1 | Tracer: MCP-CONFIG and CODEX-HOME proven end-to-end | c6854dc8 |
| 2 | CLI introspection rows (version, help tree, features, overrides, mcp shape, plugin, doctor, app-server schema) | 6b8c16b6 |
| 3 | Shipped-file, binary-literal, rollout and config-key rows plus the live report | 1e0c3335 |

## Verification (observed)

`python tools/test_host_interop_probe.py` exits 0: V-HIP-GUARD, ALLOWLIST (27 refused forms, 14 allowed), DISCRIMINATE (12 poles), REDACT, TRACER, CLI, SHIPPED, BINARY, KEYS, LIVE all OK (10 OK, 0 FAIL, 0 UNMEASURED). The LIVE gate ran the full probe against the real binary and wrote the committed report: 25 rows, real_home_diff config-class and volatile-class both empty, auth.json entry stat-only, the project redactor finds nothing left to change in the report text.

## Findings recorded in the report (verdict by row)

- PROVEN: HIP-MCP-CONFIG, HIP-CODEX-HOME (CODEX_HOME selects the config root), HIP-HELP-TREE, HIP-FEATURES-OVERRIDE (`-c features.hooks=false` reaches the feature table), HIP-CONFIG-OVERRIDE, HIP-MCP-ADD-SHAPE, and typed-parse probes for the keys hooks, agents, skills, project_doc_max_bytes, project_doc_fallback_filenames, mcp_servers, plugins (HIP-KEY-*).
- OBSERVED: version, 135 feature rows, real-home MCP list (0 servers), plugin help, doctor in a sandbox home (25 check rows), app-server schema (191 JSON-RPC method names), shipped skill front-matter keys (6 skills), plugin manifest keys (13 manifests), binary literals (295,408,944 bytes scanned in 8 MiB chunks; present control found, absent control not found), rollout token events (165 token_count events across the newest 20 rollouts, key paths only).
- REFUTED: HIP-SKILL-VALIDATE. Codex's shipped `quick_validate.py` rejects the CPP skill `claude-swap` as written (`Invalid YAML in frontmatter: mapping values are not allowed here`, an unquoted `: ` inside the description). The no-front-matter control fails, the minimal valid skill passes, and the same skill with the description double-quoted passes, which isolates the cause. This is a real compatibility finding for the skill-sharing phases: CPP skill descriptions must be quoted (or validated) before Codex will accept them.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] V-HIP-LIVE redactor check read a truncation as a change**
- **Found during:** Task 3 verification
- **Issue:** the gate called `redact_for_log(raw)` with the default `max_len`; the 75 KB report was truncated and the gate reported "the secret redactor still changes the report text".
- **Fix:** pass `max_len=len(raw) + 16` so the check measures redaction only.
- **Files modified:** tools/test_host_interop_probe.py
- **Commit:** 1e0c3335

Not a deviation but worth knowing: running the suite under the MSYS `timeout` wrapper strips USERPROFILE (`os.path.expanduser('~')` returns `~`), which makes V-HIP-REDACT and V-HIP-LIVE fail for an environmental reason. Run the suite directly.

## Auth gates

None.

## Known Stubs

None. Contracts the binary could not answer are recorded as OBSERVED or INCONCLUSIVE with their evidence, not filled in.

## Threat Flags

None. The probe adds no network endpoint or auth path; it reads the real ~/.codex only through allowlisted commands and stat-only access to auth*.

## Notes for the orchestrator

- Zero `codex exec` runs were made; `codex-run-ledger.jsonl` was not touched (it does not exist yet, count 0 of 30).
- Not committed, by instruction: `.pp-capabilities`, `milestone.lock`, `state.json`. Also left uncommitted: the hook-generated `docs/{arch,changelog,constitution,prd}/tools__host_interop_probe.py.md` (other tools have tracked siblings; the plan does not name them, so the orchestrator decides). Pre-existing modifications to `.planning/config.json` and `RESUMPTION_FILE.md` were not made by this plan.
- The pre-commit agent-branch allow-list was not applied: the orchestrator designated this a sequential executor on feature/host-interop, the same branch the two earlier task commits landed on.

## Self-Check: PASSED

- tools/host_interop_probe.py, tools/test_host_interop_probe.py, 01-probe-codex.json exist.
- Commits c6854dc8, 6b8c16b6, 1e0c3335 are in `git log` (3 commits measured from plan_head_before).
