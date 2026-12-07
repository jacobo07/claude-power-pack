---
phase: 05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog
plan: 04
subsystem: handoff-and-fresh-agent-discoverability
tags: [hfpe, handoff, fresh-agent, export, mutants]
requires: [05-01, 05-02, 05-03]
provides: [hfpe-handoff, fresh-agent-brief, V-DIST-HANDOFF, V-DIST-FRESH-legs]
affects: [05-05]
key-files:
  created:
    - vault/specs/hfpe-handoff.md
    - .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-FRESH-AGENT-BRIEF.md
  modified:
    - vault/specs/human-first-value-realization.md
    - tools/test_hfpe_distillation.py
status: complete
commits: 2
plan_head_before: 51d0eb1abee0f020e47d5b64ef2f2f75db5bd230
actuals:
  tokens: 26000
  tasks: 3
  commits: 2
---

# Phase 5 Plan 4: Handoff and Fresh-Agent Legs Summary

The mission handoff and the independent-run brief are written, and the V-DIST gate gained seven legs (handoff, fresh export, select, recall, backlog, chain, independent record) plus eight mutants. The gate now exits 2 with FAIL=0 and exactly one UNKNOWN, V-DIST-FRESH-INDEP, because no independent run exists. `05-FRESH-AGENT-RESULT.md` was not created.

`commits: 2` was measured with `git rev-list --count 51d0eb1ab..HEAD` after the last code commit and before this summary commit, so it excludes the summary commit that follows.

## Commits

| Task | Sha | Subject |
| --- | --- | --- |
| 1 | 79d96967e | docs(05-04): write the HFPE handoff and the fresh-agent brief |
| 2 | 77ed3eeda | test(05-04): add the handoff and fresh-agent discoverability legs with eight mutants |

## What was built

- `vault/specs/hfpe-handoff.md`: phase verdicts, Owner command index by tag (bus, recall, fd07, hr-seal, issue-26, issue-15, hook-register) pointing to evidence files and copying no command line (D-02), the eleven deferred rows and the unknown rows by name, NO_PRODUCER, the blocked second-family pilot, the gates, the lesson ids, ordered next actions, limits.
- A `## Handoff` pointer section appended to `vault/specs/human-first-value-realization.md`.
- `05-FRESH-AGENT-BRIEF.md`: the ordinary-task prompt (no mission name, no entry id), PROMPT_SHA256 `1fdf46a3...9ab9265` over the lines between the markers joined by newline with no trailing newline, and the result record format with gate semantics.
- Gate legs, each run in a child `python3 -I -B` process whose cwd is a `git archive HEAD` export, with an empty HOME and a scrubbed environment, and whose own module `__file__` must lie under the export:
  - V-DIST-HANDOFF, V-DIST-FRESH-EXPORT (an untracked planted file must not reach the export), V-DIST-FRESH-SELECT (EN, ES, changed-file and brief prompts select the `human_first_value` capability; eight negatives abstain; fixtures read from the Phase 1 test source with ast), V-DIST-FRESH-RECALL (21 of 21 fresh paraphrases reach their entry by token-exact title; 3 non-matching queries return no added id), V-DIST-FRESH-BACKLOG (child recommendation equals in-process: HF-01 with nothing done, HF-03 with the dispositions), V-DIST-FRESH-CHAIN (25 handoff pointers resolve, 9 of 9 required names present), V-DIST-FRESH-INDEP.
- Mutants F1 to F8, each on a hard-linked copy of the export with one fresh file replaced; all eight read RED for their planted reason.

## Gate state at the end of Task 2

`DIST_PASS=64/65 FAIL=0 UNKNOWN=1`, exit 2, 32 `RED observed` lines, observed twice (`t2.log`, `t2-verify.log`). The only UNKNOWN is V-DIST-FRESH-INDEP (reason NO_RESULT_RECORD). The Phase 4 flywheel gate re-run in Task 1 read 37/37.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Selection verdict compared in the wrong case**
- **Found during:** Task 2, first gate run
- **Issue:** the child reports enum values (`NOT_APPLICABLE`); the first draft compared the lowercase string, so all eight negatives read as selected.
- **Fix:** compare `NOT_APPLICABLE` as the engine spells it. The leg then returned positives 7 of 7 selected and negatives 8 of 8 abstaining.
- **Files modified:** `tools/test_hfpe_distillation.py`
- **Commit:** 77ed3eeda

**2. [Rule 3 - Blocking] Imports for the new legs**
- **Issue:** json, shutil and tempfile were not imported by the gate file.
- **Fix:** added to the import block. Commit 77ed3eeda.

### Other

- The OX-HF-10 wording in the handoff differs from the plan text: it states the real leg as PARTIAL with reason NO_LIVE_PRODUCER, as the epic section 6.1 records it.
- The chain leg reads `05-EVIDENCE.md` only when it exists. In final mode (`HFPE_DIST_FINAL=1`, owned by plan 05-05) its absence is a FAIL. Plan 05-05 must append the pointer to the handoff for hr-seal and hook-register.

## Known limits

- V-DIST-FRESH-INDEP is an attestation. It checks the structure of the record and the prompt hash; it cannot prove that the run was independent or who wrote the record.
- The scripted fresh legs are module and script level over committed content. They say nothing about what a live session loads.

## Known Stubs

None.

## Threat Flags

None.
