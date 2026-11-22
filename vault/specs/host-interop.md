---
title: Host interop, one CPP core usable from Claude Code and Codex
status: derives from the Owner-approved plan of record of 2026-11-22 (.planning/workstreams/host-interop/ROADMAP.md); Phase 1 plan 01-06 draft, tier 2
tier: 2
covers: [host-interop, codex, codex-adapter, codex-hooks, codex-skills, codex-mcp, codex-agents, ccr-codex, per-host-compat, codex-installer, codex-run-cap]
owner: workstream host-interop, Phase 1 plan 01-06
---

# Host interop: one CPP core, Claude Code and Codex as verified hosts

## Problem

Claude Power Pack was built for Claude Code. On the Codex host installed here (codex-cli 0.153.4) it consumes nothing of CPP:
no AGENTS.md, no CPP skills, no hooks, no MCP server. Where CPP assets exist for both hosts, nothing says which copy is the
authority, so a hand edit of a derived copy would silently fork the institutional core. This spec records the verified Codex
contracts (01-CODEX-CONTRACTS.md), names one canonical source per institutional asset, and fixes what each later phase must
prove before a surface is called certified.

## Authority map

R3: the institutional core has one identifiable canonical source per asset. The table lists that source. EXISTS paths are repo-relative
and were checked on disk by the V-HIA-SPEC-AUTHORITY gate. PLANNED rows name the phase that creates the asset and are never presented
as existing. `~/.claude/CLAUDE.md` belongs to the Owner and is never a CPP authority.

| asset | canonical path | status | derived copies |
|---|---|---|---|
| Policy authority (CCR) | `mods/cpp-cognitive-runtime/hooks/policy.ts` | EXISTS | none; the Codex adapter imports it and never copies it |
| Kernel (hard-rules digest CCR links) | `mods/cpp-cognitive-runtime/kernel/HARD-RULES-DIGEST.md` | EXISTS | the kernel part of the compiled AGENTS.md |
| Repo instructions | `CLAUDE.md` | EXISTS | the repo-instructions part of the compiled AGENTS.md |
| HR archive | `vault/hard_rules/HARD_RULES.md` | EXISTS | the HARD RULES block inside CLAUDE.md (inline mirror) |
| UKDL corpus | `vault/knowledge_base/ukdl-universal.md` | EXISTS | none |
| Agent inventory | `tools/_inventory/agents.json` | EXISTS | the installed Claude agents; a Codex agent projection only if a later phase certifies it |
| Command inventory | `tools/_inventory/commands.json` | EXISTS | the installed Claude commands |
| Hook inventory | `tools/_inventory/hooks.json` | EXISTS | the Claude hook registration; the Codex hooks projection is Phase 3 |
| Skill inventory | `tools/_inventory/skills.json` | PLANNED P2 | the Codex skill projection under CODEX_HOME/skills |
| Liveness registry | `vault/liveness/reachability_registry.json` | EXISTS | none |
| Codex contract table | `.planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-CODEX-CONTRACTS.md` | EXISTS | the architecture table of this spec |
| Mission run ledger | `.planning/workstreams/host-interop/codex-run-ledger.jsonl` | PLANNED P2 | none; one row per real codex exec run, created with its cap guard |
| Compiled AGENTS.md (derived, never an authority) | `AGENTS.md` | PLANNED P2 | the global copy in CODEX_HOME, both compiled from the kernel plus CLAUDE.md |

A derived copy is regenerated from its authority, never hand-edited, and an asset with two writers is a defect.
