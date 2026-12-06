---
phase: 05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog
plan: 03
subsystem: backlog-reconciliation
tags: [hfpe, backlog, dispositions, issue-drafts, mutants]
requires: [05-01, 05-02]
provides: [dispositions-HF-01-25, issue-comment-drafts, V-DIST-HF-legs]
affects: [05-04, 05-05]
key-files:
  created:
    - .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-COMMENTS.md
    - .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-26-COMMENT.md
    - .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-15-COMMENT.md
  modified:
    - vault/backlog/2026-12-04_human-first-product-experience.md
    - tools/test_hfpe_distillation.py
status: complete
commits: 4
plan_head_before: bd6e40fd9c2e81e86f0075c84a89f0ee792b92d0
actuals:
  tokens: 21000
  tasks: 3
  commits: 4
---

# Phase 5 Plan 3: Backlog Reconciliation Summary

Dispositions for HF-01..25 appended to the epic file as section 6 (append only, base bytes intact), two issue comment drafts written as Owner commands and never posted, and the V-DIST gate extended from 38 to 50 legs with eleven new mutants, all red for their planted reason.

`commits: 4` was measured with `git rev-list --count bd6e40fd9..HEAD` after the last code commit and before this summary commit, so it excludes the summary commit that follows.

## Commits

| Task | Sha | Subject |
| --- | --- | --- |
| 1 | 72abc4673 | test(05-03): add the backlog disposition and issue draft legs, red until the content exists |
| 2 | ee9cfa929 | docs(05-03): record backlog dispositions HF-01..25 in the epic |
| 2 | 2fef118a5 | docs(05-03): draft the comments for issues 26 and 15 as Owner commands |
| 3 | 66761435c | test(05-03): prove ten disposition and issue mutants red |

## Dispositions (derived row by row from the phase 1 to 4 verification evidence)

Epic status: NOT COMPLETE (ACCEPTED=2 PARTIAL=9 OPEN=12 BLOCKED=2 NOT_APPLICABLE=0 UNKNOWN=0 of 25). The epic is never declared complete.

- ACCEPTED (2): HF-01, HF-02, each with `path:` and `gate:` pointers that resolve.
- PARTIAL (9): HF-03, HF-04, HF-10, HF-11, HF-18, HF-19, HF-22, HF-23, HF-25, each with a named residual.
- BLOCKED (2): HF-20 (Owner has not named a product), HF-24 (needs two materially different successful applications; only one family exists).
- OPEN (12): HF-05, HF-06, HF-07, HF-08, HF-09, HF-12, HF-13, HF-14, HF-15, HF-16, HF-17, HF-21, each with a `reason=`. The roadmap lists phases 1 to 5 only, so no OPEN row has a scheduled owning phase and the reasons say so.
- Carried (section 6.1, kept by name, unchanged): the eleven deferred rows with their Phase 3 reasons (OX-HF-05, 06, 07, 11 to 18), the two rows that stay UNKNOWN (OX-HF-04, OX-HF-08, reason NEEDS_REAL_DEVICE), the OX-HF-10 real leg (PARTIAL, NO_LIVE_PRODUCER) and the receipt verdict NO_PRODUCER. OX-HF ids are the downstream numbering and are not mapped onto HF ids.

## Gate results

`python3 -B tools/test_hfpe_distillation.py`: `DIST_PASS=50/50 FAIL=0 UNKNOWN=0`, exit 0, 24 `RED observed` lines (13 before this plan, 11 added: H1 to H6, I1 to I4, P1). V-DIST-HF-DISPOSITIONS is green. Task 1 red log: 7 FAIL, V-DIST-HF-PREFIX OK.

New legs: V-DIST-HF-DISPOSITIONS (strengthened tracer), V-DIST-HF-EVIDENCE (47 pointers resolved), V-DIST-HF-PREFIX, V-DIST-HF-NOT-COMPLETE, V-DIST-HF-CARRIED (14 of 14), V-DIST-HF-PRIORITIZE, V-DIST-ISSUE-DRAFTS, V-DIST-HF-PUBLISHED-SCAN, V-DIST-HF-COPY-CONTROL. Every mutant is accepted only when its leg is FAIL and the evidence names the planted reason (a FAIL for another reason counts as WEAK, not caught).

Regression: `tools/test_human_first_value.py` HF_PASS=71/71 (baseline recorded 70/71); `tools/test_hfpe_flywheel.py` with the downstream worktree and base supplied FLY_PASS=37/37 FAIL=0 UNKNOWN=0, same as baseline. Without those two env vars it reports 4 UNKNOWN, as designed.

## Prioritization

`what_now` over the real dispositions recommends HF-03 (the only actionable P0 once HF-01 and HF-02 are ACCEPTED). With every row ACCEPTED it recommends nothing, and a BLOCKED row is never recommended (mutant P1 removes that and goes red).

## Issue drafts

Three files: the comments file (STATE: NOT-POSTED, one Owner command per issue, FLAGS-CONFIRMED gh no with UNVERIFIED), and one body per issue. Both bodies open with IDENTITY=UNKNOWN because the issue text and the repository slug are not available here; the commands carry an `<OWNER/REPO>` placeholder. Nothing was posted, nothing was closed, the client is not installed.

## Deviations from Plan

### Divergences from the planner's reading

1. **HF-04 residual wording.** The planner read HF-04 as met through the value filter. Per row evidence it is PARTIAL: the filter withholds done and leaves prior scores untouched (four named gates), but the design command line still exits 0 whatever the verdict, the design done-gate Stop script is absent (owner matrix row UNKNOWN), and no committed evidence extends copy authority.
2. **Names scan done by hand.** A required names leg would make the gate exit 2 without `HFPE_ORCAX_WORKTREE`, so the downstream-names scan was run once outside the gate, read only on the downstream worktree (22 changed-file basenames and 2 names, 4 texts, 0 hits, positive control flagged 1). No leg carries it.

### Auto-fixed issues

**1. [Rule 1 - Bug] Mutant plants hit the wrong table.** Found during Task 3: H1 to H3 first reported NOT caught because the row lookup took the first match, which is the section 3 table, not the dispositions. The gate itself caught it. Fixed by taking the last match and making `plant_replace` refuse a plant that leaves the text unchanged. Commit 66761435c.

### Other

- Extra leg V-DIST-HF-PUBLISHED-SCAN (paths and claim-scope phrases over the new section and drafts) added beyond the listed legs, because the plan's privacy rule is otherwise unenforced for these new texts.
- States BLOCKED, NOT_APPLICABLE and UNKNOWN get a pseudo-blocker in the prioritizer so they are never actionable.

## Known Stubs

None. The OPEN rows are recorded obligations, not code stubs.

## Threat Flags

None.

## Self-Check: PASSED

Files verified on disk: the three issue drafts, this summary, the epic section and the gate. Commits 72abc4673, ee9cfa929, 2fef118a5 and 66761435c found in `git log` on branch worktree-agent-a1c5d59e52c59d3fe.
