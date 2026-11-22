---
phase: 01-spec-and-host-contract-probe-p0
plan: 03
subsystem: host-interop / Codex documentation evidence
tags: [codex, docs, evidence, v-hia-docs, conflicts, rust-v0.153.4]
requires: []
provides:
  - "01-DOCS.md: nine DOC-* sections (AGENTS, SKILLS, HOOKS, MCP, SUBAGENTS, PLUGIN, CONFIG, TRUST, ROLLOUT), 61 source rows, 7 conflicts, evidence grade DOC"
  - "tools/test_host_interop_artifacts.py: V-HIA-DOCS gate (9 required sections, 12 mutants rejected, minimal valid doc accepted)"
affects: [01-05, 01-06, phase-3-skill-generation]
tech-stack:
  added: []
  patterns: ["doc evidence is graded DOC and never upgrades a contract alone", "shipped quotes verified verbatim against the file on disk by the gate", "conflicts are listed with a settled-by plan, never resolved by picking a side"]
key-files:
  created:
    - .planning/workstreams/host-interop/phases/01-spec-and-host-contract-probe-p0/01-DOCS.md
    - tools/test_host_interop_artifacts.py
  modified: []
key-decisions:
  - "Pages quoted from developers.openai.com were fetched with curl plus a stdlib html-to-text reducer because WebFetch was unavailable; excerpts are verbatim page text"
  - "Version-pinned rows use tag rust-v0.153.4 (HTTP 200); nothing was taken from main"
  - "The rollout/token_count contract is recorded as UNDOCUMENTED in the ten searched pages; only tag source rows support it"
  - "A duplicate agent role name in one layer is a startup warning plus skip at the tag, not a hard error (corrects the brief's wording)"
requirements-completed: [R5, R9]
status: complete
estimate:
  tokens: 60000
  tasks: 2
  confidence: low
actuals:
  tokens: 16000   # approximate chars/4 over the two committed files, same scale as the estimate
  tasks: 2
  commits: 2      # MEASURED: git rev-list --count ${PLAN_HEAD_BEFORE}..HEAD at SUMMARY write (task commits only; the docs commit follows)
plan_head_before: cad28e543918bff6ca0231c4b88b7ad41a81b1fe
duration: "three sessions (two executors stopped at the subagent token cap)"
completed: 2026-11-22
---

# Phase 1 Plan 03: Codex documentation evidence Summary

**01-DOCS.md holds 61 sourced rows across nine Codex contracts (shipped files, rust-v0.153.4 tag source, official pages) with 7 recorded conflicts, enforced by the V-HIA-DOCS gate; doc evidence stays grade DOC.**

## What was built

- Task 1 (efecabba): tracer. The V-HIA-DOCS gate plus the DOC-HOOKS section, built from shipped files, repo-tag files and official pages, with conflicts C-1 to C-5 (manifest hooks key, replace versus supplement, hook events missing at the tag, updatedMCPToolOutput, redirected URLs).
- Task 2 (9ddea6bd): expansion. DOC-AGENTS, DOC-SKILLS, DOC-MCP, DOC-SUBAGENTS, DOC-PLUGIN, DOC-CONFIG, DOC-TRUST and DOC-ROLLOUT, written RED first (the gate's REQUIRED_SECTIONS widened to all nine and failed on exactly those 8 sections), then GREEN. Conflicts C-6 and C-7 added.

## Findings worth carrying forward

- C-6: the skills page names $HOME/.agents/skills as the user location, while the Codex-shipped skill-creator uses $CODEX_HOME/skills (default ~/.codex/skills). Settled by 01-05.
- C-7: 01-01 probe HIP-SKILL-VALIDATE REFUTED the docs' "name and description are enough": an unquoted ": " in a description fails quick_validate.py. Skill-generating phases must quote descriptions.
- Untrusted projects, which includes any worktree without its own projects.<path>.trust_level entry, skip project .codex/ config, hooks and rules (DOC-TRUST-1, DOC-TRUST-2).
- Rollout file location and token_count events are not documented on any of the ten pages searched (DOC-ROLLOUT-3). Only the tag source defines TokenCountEvent (DOC-ROLLOUT-1, DOC-ROLLOUT-2). The protocol.rs path is inferred from the local file name.
- At the tag a duplicate agent role name in one config layer pushes a warning and skips the later entry (DOC-SUBAGENTS-5).

## Verification

`python tools/test_host_interop_artifacts.py --only V-HIA-DOCS`: PASS, 9 required sections, 61 source rows, 7 conflicts; 12 mutants rejected, minimal valid doc accepted (observed after the final edit, before commit 9ddea6bd).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] WebFetch unavailable**
- **Found during:** Task 1
- **Issue:** the WebFetch tool was not available to the executor.
- **Fix:** pages fetched with curl (redirects followed, public GETs, no credentials) and reduced to text with a stdlib script; downloads kept in a fresh temp directory and read as text only. Recorded in the 01-DOCS.md method note.
- **Files modified:** 01-DOCS.md (method note)

**2. [Process] Two earlier executors hit the subagent token cap before this run finished**
- **Impact:** Task 1 was committed by an earlier run; this run finished Task 2 and the SUMMARY from the evidence gathered earlier. No work was redone.

**3. [Accuracy] One quote not re-checked**
- DOC-SUBAGENTS-3 quotes a fragment of a page sentence from the brief; the full sentence was not re-fetched. The row says so. Official-page quotes are not machine-verified by the gate (only shipped quotes are).

## Known Stubs

None.

## Threat Flags

None. Fetched pages were treated as untrusted data: quoted, never followed or executed.

## Self-Check: PASSED

- 01-DOCS.md exists, 9 DOC sections plus Conflicts present (gate PASS).
- Commits efecabba and 9ddea6bd exist on feature/host-interop; `git rev-list --count cad28e54..HEAD` = 2.
