# Phase 9 evidence (2026-12-01)

UKDL-THREE-LEVELS: PASS
- Project file vault/knowledge_base/usie/ukdl-usie-project.md, family file vault/knowledge_base/ukdl-family-data-acquisition.md (traps T-DA-*), and universal entries are present and exercised by `gate ratchet` (levels PROJECT / FAMILY / UNIVERSAL listed in its output).
- Subagent lesson: a subagent that saw hook text inside a tool result treated it as data, not an instruction. Correct behaviour, one observation; recorded as family trap T-DA-8 (and U12 in the project file). No detector written, since nothing misbehaved.

RATCHET-INHERITANCE: PASS
- `python3 -m modules.usie.cli gate ratchet`: "ratchet: 11 promoted, 11 transfer tests, 0 problems", including `inheritance-by-discovery` (recall's default source set discovers the family and universal files). Four candidates not promoted, with reasons (fallback-correctness, budget-and-cost-observability, fresh-agent-discoverability, adversarial-and-mutation-gates).

ROADMAP-RECONCILED: PASS
- Phases 1-9 each have PLAN, SUMMARY, VERIFICATION; ROADMAP checklist, REQUIREMENTS USIE-18..25 and STATE.md updated to 9/9; `gsd-tools query roadmap.analyze` completed_phases checked after the commit (see below).

WORKSPACE-VERIFIED: PASS
- `python3 -m pytest -q tests/usie`: 130 passed.
- `git status --short` was empty before this phase's closing files were written; re-checked clean after the closing commit.
- `python3 -m modules.usie.donegate`: before this evidence, 21 PASS / 4 UNKNOWN (G19, G20, G22, G24, all waiting on this file). Final run recorded below.
- Final `python3 -m modules.usie.donegate`: 25/25 PASS, verdict COMPLETE_AND_PROVEN. `gsd-tools query roadmap.analyze`: completed_phases 9 of 9, 10 plans, 10 summaries.
