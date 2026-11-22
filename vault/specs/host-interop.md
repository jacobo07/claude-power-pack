---
title: Host interop, one CPP core usable from Claude Code and Codex
status: derives from the Owner-approved plan of record of 2026-11-22 (.planning/workstreams/host-interop/ROADMAP.md), written in Phase 1 plan 01-06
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

## PRD

- Users: the Owner, and fresh agents that start on either host (Claude Code or Codex) with no memory of this workstream.
- Outcome: one CPP core usable from Claude Code and from Codex, with CCR parity on every surface that earned certification, and an explicit UNKNOWN or OFF label on every surface that did not.
- Non-goals: no gateway or proxy between a host and its model API, no re-implemented policy, no change to Claude Code behaviour, no use of Codex credentials.
- Success measures: REQUIREMENTS.md R1 to R27. A requirement is PROVEN only with observed evidence in a phase evidence file, UNVERIFIED with a concrete reason otherwise, and the final verdict is never a false "COMPLETE AND PROVEN".
- Evidence-file convention: each phase ends with `phases/<NN>-*/<NN>-EVIDENCE.md`. The ROADMAP wording `EVIDENCE.md` is read as this form; Phase 1's file is 01-EVIDENCE.md.

## Architecture

Settled decisions (Owner-approved on 2026-11-22, not reopened here):

- Functional parity per surface, never a request-rewriting gateway or proxy: a gateway touches authentication, is fragile across weekly Codex releases and would manufacture equivalence.
- policy.ts is the one policy authority. The Codex adapter imports it and never re-implements it.
- Per-host COMPAT: a host version that is not in that host's COMPAT list runs SHADOW.

CCR on this host, observed: CCR-MODE (OBSERVED, 01-probe-ccr.json) is SHADOW on Claude Code 2.1.330, from 86 start receipts that are all compatible=false and from policy.ts's own verdict run by node (COMPAT ends at 2.1.318). The effective mode of main, project, subagent and unit is shadow, so no CCR surface enforces on this host today (R9). Raising COMPAT is a CCR release action and an Owner question recorded in 01-EVIDENCE.md.

Each target is capped by the verified contracts of 01-CODEX-CONTRACTS.md (Architecture mapping) and is never higher. The certifying phase follows ROADMAP Phase Details; where the contract table's own "settles in" differs (MCP-CONFIG names P3), the phase that builds the surface certifies it.

| capability | mechanism | contract ids | target today | certifying phase |
|---|---|---|---|---|
| Instruction linking / kernel | AGENTS.md compiled from the kernel plus CLAUDE.md, within project_doc_max_bytes | AGENTS-LOOKUP, AGENTS-OVERRIDE, AGENTS-BUDGET, AGENTS-FALLBACK | certify-candidate | P2 |
| Lean skill/agent listing | Codex native skills, name and quoted description only | SKILLS-DIR, SKILL-FORMAT, SKILL-DISCLOSURE | certify-candidate | P2 |
| Context page faults | CCR MCP page server registered in Codex mcp_servers | MCP-CONFIG, CONFIG-OVERRIDE, CODEX-HOME | certify-candidate | P4 |
| Tool output projection | Codex PostToolUse hook, which can augment or block but not replace output | HOOK-POSTTOOLUSE-REPLACE, HOOKS-EVENTS, HOOKS-TRUST | SHADOW | P4 |
| Token accounting / receipts | token_count events in Codex rollout files | ROLLOUT-TOKENS | SHADOW | P4 |
| Attachment projection, Pixel GC, sections | no host API found on the scanned surfaces | NOHOST-ATTACH, NOHOST-PIXELGC, NOHOST-SECTIONS | OFF | none |
| Subagent optimization | Codex subagent tools; what a child agent sees and costs is not established | SUBAGENTS | measure | P6 |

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

## Doc sources

Official pages this spec relies on, with their canonical URL and the date they were fetched (conflict C-5 of 01-DOCS.md). They were fetched as untrusted data and quoted in 01-DOCS.md. Version-pinned claims use the repository tag rust-v0.153.4, never main.

| source | canonical url | fetch date |
|---|---|---|
| Codex AGENTS.md guide | https://developers.openai.com/codex/agents-md | 2026-11-22 |
| Codex skills | https://developers.openai.com/codex/skills | 2026-11-22 |
| Codex hooks | https://developers.openai.com/codex/hooks | 2026-11-22 |
| Codex MCP | https://developers.openai.com/codex/mcp | 2026-11-22 |
| Codex subagents | https://developers.openai.com/codex/subagents | 2026-11-22 |
| Codex advanced configuration | https://developers.openai.com/codex/config-advanced | 2026-11-22 |
| Codex plugin build | https://developers.openai.com/codex/plugins/build | 2026-11-22 |

## Acceptance criteria

Each line reads: AC id, then the requirements it serves and the contract ids it relies on in brackets, the checkable statement, and the gate or evidence that will prove it. Phase Pn is ROADMAP Phase n.

### P1

- AC-P1-1 [R3; contracts: none] The authority map names one canonical path per institutional asset, each EXISTS path is on disk, and each later asset is PLANNED with its phase. Gate: V-HIA-SPEC-AUTHORITY.
- AC-P1-2 [R5; contracts: AGENTS-LOOKUP, SKILLS-DIR, HOOKS-CONFIG, HOOK-POSTTOOLUSE-REPLACE, MCP-CONFIG, SUBAGENTS] Every Codex contract is recorded PROVEN or UNKNOWN with a decisive probe row, and documentation alone never proves one. Gate: V-HIA-CONTRACTS and V-HIA-DOCS.
- AC-P1-3 [R9; contracts: NOHOST-ATTACH, NOHOST-PIXELGC, NOHOST-SECTIONS, CLAUDE-CCR-MODE] Surfaces with no host API are UNKNOWN with target OFF, and CCR's SHADOW state on Claude Code 2.1.330 is recorded instead of implied away. Gate: V-HIA-CONTRACTS. Evidence: CCR-MODE in 01-probe-ccr.json and SC3 of 01-EVIDENCE.md.
- AC-P1-4 [R3, R5, R9; contracts: none] This spec binds host-interop work, holds every required section, and the phase evidence caps each verdict at its source row. Gate: V-HIA-SPEC-BINDING, V-HIA-SPEC-SECTIONS and V-HIA-EVIDENCE.

### P2

- AC-P2-1 [R1, R2; contracts: CODEX-HOME] The installer's `--host codex` completes with claude absent from PATH, and `--host claude` behaves as before with codex absent, never touching ~/.claude/CLAUDE.md. Gate: the Phase 2 installer test with a PATH-without-claude arm and a PATH-without-codex arm, each with a mutant that goes RED.
- AC-P2-2 [R4, R6; contracts: SKILLS-DIR, SKILL-FORMAT, SKILL-DISCLOSURE, AGENTS-BUDGET] Skills are projected from tools/_inventory/skills.json into CODEX_HOME/skills (only host-compatible ones, declared per skill, description quoted), and the global and repo AGENTS.md are compiled from the kernel plus CLAUDE.md within project_doc_max_bytes. Gate: every generated skill passes Codex's shipped quick_validate.py, and an over-budget kernel mutant goes RED.
- AC-P2-3 [R15, R16, R20; contracts: CODEX-HOME] The installer runs --dry-run first, writes a timestamped backup and an ownership manifest, `--rollback` restores config.toml and every touched file byte-for-byte with hash evidence, a second run is a no-op, and drift is detected and reported. Gate: hash comparison after rollback, a second-run no-op check and a drift mutant. Writes stay under CODEX_HOME and auth.json is never read.
- AC-P2-4 [R6; contracts: SKILLS-DIR, AGENTS-LOOKUP] One counted real `codex exec` session lists and uses one CPP skill without claude present. Evidence: its row in codex-run-ledger.jsonl and its rollout.
- AC-P2-5 [R20; contracts: none] The mission cap guard counts rows in .planning/workstreams/host-interop/codex-run-ledger.jsonl and refuses dispatch at row 31 before spawn, wrapping modules/gsd_x/goal/providers/codex.py instead of adding a second runner, and it accounts for that provider's lock file under its codex_home and its append to the ~/.hermes/codex_usage.jsonl account ledger. Gate: a guard test that seeds 30 rows and observes the 31st refused with zero processes spawned, plus a mutant that counts after spawning going RED.

### P3

- AC-P3-1 [R7, R20; contracts: HOOKS-CONFIG, HOOKS-EVENTS] The secret firewall and the destructive guard are registered as Codex hooks by the installer under CODEX_HOME, with rollback. Gate: the installer hooks test, where a hooks file with a misspelled key is reported and never silent.
- AC-P3-2 [R7, R18; contracts: HOOKS-EVENTS, HOOKS-TRUST] In a real run a fixture secret write is blocked (the RED path observed) and a clean write passes (the control). Evidence: the counted run's ledger rows. The run states whether --dangerously-bypass-hook-trust was needed, since project-level trust is UNKNOWN today.
- AC-P3-3 [R7, R18; contracts: HOOKS-TRUST] Hooks absent, unauthorized or incompatible states are reported and never silent. Gate: negative controls for absent hooks, an untrusted project and an unknown host version.

### P4

- AC-P4-1 [R10; contracts: none] The Codex adapter imports policy.ts and holds no copy of its logic, and a Codex version outside its COMPAT list runs SHADOW. Gate: the adapter test with a grep for duplicated policy logic and a mutant that copies a policy function going RED.
- AC-P4-2 [R8, R12; contracts: MCP-CONFIG, CONFIG-OVERRIDE, CODEX-HOME] The CCR MCP page server is registered in Codex mcp_servers and a page fault is resolved in a counted real run, so deferred data is recoverable. Evidence: the run's ledger row and the page receipt.
- AC-P4-3 [R8, R9; contracts: ROLLOUT-TOKENS] SHADOW receipts are computed from token_count events in a real run's rollout. Gate: the receipt test over that rollout, with a rollout lacking token_count reported UNVERIFIED.
- AC-P4-4 [R9, R11; contracts: HOOK-POSTTOOLUSE-REPLACE, HOOKS-EVENTS, HOOKS-TRUST] The PostToolUse replace contract is a proven negative in the mock plane (additionalContext augments, decision block blocks, nothing replaces), so ENFORCE projection ships only if HOOK-POSTTOOLUSE-REPLACE is PROVEN "Yes:" against the real provider, and otherwise projection stays SHADOW or OFF and documented. Phase 4 also confirms every mock-plane PROVEN row (AGENTS-LOOKUP, AGENTS-OVERRIDE, AGENTS-BUDGET, AGENTS-FALLBACK, SKILL-DISCLOSURE, HOOKS-EVENTS) with a real-provider run before anything is certified. Gate: real-provider confirmation rows in the ledger and an ENFORCE-mode mutant, with the replace contract not "Yes:", going RED.
- AC-P4-5 [R13; contracts: none] OFF, SHADOW and ENFORCE and the kill switch meet their contracts, including with a broken install. Gate: the adapter mode tests with a broken-install negative control.

### P5

- AC-P5-1 [R6, R7, R18; contracts: HOOKS-EVENTS, SKILLS-DIR] tools/test_host_interop.py covers the Phase J matrix and the Phase T historical replays exercisable here, lists every unexercisable cell as UNVERIFIED with its reason, and each check has a mutant that turns it RED. Gate: tools/test_host_interop.py and its recorded mutation results.
- AC-P5-2 [R19; contracts: none] The Production Reality Gate runs on the critical flows of both hosts. Evidence: the gate's output recorded in 05-EVIDENCE.md.
- AC-P5-3 [R21; contracts: none] Claude Code regressions are ruled out on the surfaces actually tested. Gate: tools/verify_spp.py and the CCR policy.test.ts stay green.

### P6

- AC-P6-1 [R14; contracts: ROLLOUT-TOKENS, SUBAGENTS] Three modes (OFF, SHADOW, ENFORCE) times three short tasks run on Codex within the run budget, tokens come from rollouts and quality from a pre-declared check. Evidence: the benchmark report states its methodology, variance limits and the host-native optimizations that are not CCR's, and extrapolates nothing from Claude Code.

### P7

- AC-P7-1 [R17, R23, R24; contracts: none] Every incident found is recorded in the Knowledge Vault and as a UKDL entry (HR, PR or T) at the narrowest scope with no duplicate. Gate: the UKDL and vault checks of Phase 7.
- AC-P7-2 [R22, R25; contracts: none] Every new module is reachable or declared, and a new capability without a per-host compatibility declaration fails a gate, proved with a fixture. Gate: modules/liveness/reachability.py exit 0 for the new names and the ratchet fixture.
- AC-P7-3 [R26, R27; contracts: none] docs/host-interop.md and RESUMPTION_FILE.md let a fresh agent find what is installed, active and versioned, run CCR, check sync, diagnose, verify, roll back and take the next task, and the final verdict is COMPLETE FOR AUTONOMOUS SCOPE or NOT COMPLETE, never a false COMPLETE AND PROVEN. Evidence: the fresh-agent test and the Product Delta and Intelligence Delta records.

## Rollback

- P1: revert its commits. Phase 1 wrote only repo files (probes, documents, gates and this spec).
- P2: `install_global_core.py --rollback` restores config.toml and every touched ~/.codex file byte-for-byte from the timestamped backup, verified by hash, then revert the repo commits.
- P3: remove the Codex hook entries through the installer rollback, then revert the repo commits.
- P4: switch the adapter to OFF with its kill switch, unregister the MCP page server through the installer rollback, then revert the repo commits.
- P5: the phase adds gates only, so revert its commits.
- P6: benchmark artifacts only, so revert its commits. Ledger rows stay, since they are the spend record.
- P7: revert the documentation and ratchet commits, which removes the UKDL entries they added.

## Never

- No gateway or proxy that rewrites requests.
- No policy copy: policy.ts is imported, never re-implemented.
- No read of ~/.codex/auth.json.
- No push, deploy or credential change.
- No write to ~/.claude settings.json, CLAUDE.md or hooks/ (those are Owner steps, HR-001).
- No certification without a PROVEN contract.
- No ENFORCE projection unless the replace contract is PROVEN "Yes:".
- No run past the cap of 30 real codex exec runs.

## Owner steps

Convention: a change to ~/.claude/settings.json, ~/.claude/CLAUDE.md or ~/.claude/hooks/ is written into the phase evidence file as an Owner step and never performed by the agent (HR-001). Writes under ~/.codex are authorized, always with --dry-run first, a timestamped backup and a byte-for-byte rollback.

- P1: none.
- P2 and P3: none expected. If the installer needs a Claude-side registration, it is listed in that phase's evidence file.
- P4: raising CCR COMPAT to include Claude Code 2.1.330 is a CCR release action (tools/ccr_release.py writes under ~/.claude) that the Owner performs, if wanted.
- P7: the Owner reads the final verdict and the open questions in the evidence files.

## Run budget

Real `codex exec` runs, counted in .planning/workstreams/host-interop/codex-run-ledger.jsonl and capped at 30 for the whole mission. The table sums to the cap and Phase 7 spends none. The phase-local mock-provider execs of Phase 1 ran against a loopback server, cost nothing, and are not counted here, pending the Owner question recorded in 01-EVIDENCE.md.

| phase | runs | note |
|---|---|---|
| P1 | 0 | probes ran with zero real codex runs |
| P2 | 2 | one skill-use run and one AGENTS.md run |
| P3 | 3 | the blocked secret write, the clean control, one trust check |
| P4 | 5 | real-provider confirmation of the mock-plane rows and the page fault |
| P5 | 6 | the cross-host matrix cells that need a real run |
| P6 | 9 | three modes times three short tasks |
| reserve | 5 | retries and open follow-ups |
