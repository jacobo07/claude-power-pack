---
phase: 02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob
plan: 01
subsystem: tower / Stop-hook enforcement
tags: [hfpe, hf-11, port, family_donegate_stop, owner-matrix]
requires: []
provides:
  - "tools/family_donegate_stop.py in-tree (PORTED, byte-identical, sha256 pinned)"
  - "repository Stop-chain stanza and a shared ledger directory (CPP_TOWER_STATE_DIR) for writer and reader"
  - "tools/test_tower_hf_candidate.py, 15 hermetic V-TCAND gates"
affects: [02-02, 02-03, 02-04]
key-files:
  created:
    - tools/family_donegate_stop.py
    - tools/test_tower_hf_candidate.py
  modified:
    - hooks/hook-dispatcher.js
    - modules/gsd_x/cli.py
    - tools/test_human_first_value.py
    - vault/specs/hfpe-owner-matrix.md
decisions:
  - "Ported at file level from 4597c444c (no merge base with HEAD); not cherry-picked."
  - "One commit for all three tasks, as the plan requires: the Phase 1 gate V-HF-MATRIX-TOWER-UNKNOWN fails the moment the script exists."
metrics:
  duration: "about 40 minutes"
  completed: 2026-12-05
status: complete
plan_head_before: 8e0c11b9ac65085eba8a898c2a65335628fdcb50
commits: 1
actuals:
  tokens: 10400
  tasks: 3
  commits: 1
---

# Phase 2 Plan 01: Port the family done-gate Stop script, wire it, re-measure the matrix

The existing family done-gate Stop script now exists in this tree as a byte-identical, sha-pinned port. The repository Stop chain calls it, its writer and reader share one state directory, and 15 hermetic gates pin when it blocks and when it does not.

`commits: 1` is measured as `git rev-list --count 8e0c11b9a..HEAD` taken after the code commit and before this SUMMARY's own commit.

## PORTED vs NEW

| Item | Status | Source / evidence |
|---|---|---|
| `tools/family_donegate_stop.py` | **PORTED**, byte-identical | `git show 4597c444c:tools/family_donegate_stop.py`, sha256 `2f171c22f07fb33616c7d182208b21be7c4fa13fa3534304342824f69598819f`; 169 lines |
| `hooks/hook-dispatcher.js` Stop-chain stanza | **PORTED**, one comment line changed | `4597c444c:hooks/hook-dispatcher.js:297-302`. The line "Gate: tools/test_taste_absorption.py (V-TASTE-STOP-*)" names a file absent at HEAD, so it names `tools/test_tower_hf_candidate.py (V-TCAND-STOP-*)`. This is the single recorded deviation in ported text. |
| `modules/gsd_x/cli.py` `_tower_dir` env honouring | **PORTED** | `4597c444c:modules/gsd_x/cli.py` lines 41-48, incl. the two-line review comment |
| `tools/test_tower_hf_candidate.py` | **NEW** | behaviours derived from `V-TASTE-STOP-*`, rewritten against a fixture family; stdlib only |
| Owner matrix rows 32-33, facts 1/3/4 and new fact 6 | **NEW measurement** | rows 32 and 33 LIVE; row 34 (`design_donegate_stop`) stays UNKNOWN |
| `tools/test_human_first_value.py` matrix gates | **NEW** edit | gate renamed to `V-HF-MATRIX-TOWER-STATUS`; CONTROL re-anchored |
| `tools/design_donegate_stop.py`, `taste:` check kind, `skills`, `knowledge_unmet` | NOT ported | out of scope; row 34 UNKNOWN |

## What was observed

Instruments run in this worktree (`/home/kobii/missions/hfpe/.claude/worktrees/agent-a52d31579c36e027c`), `CPP_TOWER_STATE_DIR` unset.

- `sha256sum tools/family_donegate_stop.py` = `2f171c22...819f`, equal to the 4597c444c blob. Also asserted by `V-TCAND-PORT-SHA` on every run.
- `node --check hooks/hook-dispatcher.js`: rc 0. `node hooks/_tests/test-stop-schema.js`: 15 pass, 0 fail (run after the edit; not run before, so it is not a before/after diff).
- `python3 -B tools/test_tower_hf_candidate.py`: `TCAND_PASS=15/15`, rc 0 (12 `V-TCAND-STOP-*`, plus PORT-SHA, PORT-STATE-DIR, PORT-WIRED). The red phase was observed: with the suite written and the stanza not yet inserted, the run read `TCAND_PASS=14/15` with `V-TCAND-PORT-WIRED` the only FAIL; the stanza edit made it green.
- `python3 -B tools/test_human_first_value.py`: `HF_PASS=71/71`, rc 0, with `V-HF-MATRIX-TOWER-STATUS`, `V-HF-MATRIX-CONTROL`, `V-HF-MATRIX-PREMISES` and `V-HF-MUT-ALL-CAUGHT` OK. Before the port (script moved away) the same suite read 71/71; with the script present and the matrix unedited it read 68/71, the three FAILs being exactly TOWER-UNKNOWN, CONTROL and PREMISES, which is the coupling the plan names. A negative check of the new gate: appending three bytes to the script made `V-HF-MATRIX-TOWER-STATUS` FAIL on the sha mismatch; the file was restored and re-hashed.
- `modules/liveness/reachability.py` baseline: 550 modules, 337 REACHABLE, 213 ORPHAN, 59 gate offenders, exit 1 (matches planning). Not re-run after this plan: only `modules/gsd_x/cli.py` changed under `modules/`, and no module was added.

### Regression against the Step 0 baseline

Baseline re-measured at the starting HEAD (8e0c11b9a, with the script absent for the HF suite) into `/tmp/hfpe-02-baseline/`; after-state in `/tmp/hfpe-02-01-reg/`. Return code and the set of FAIL lines are identical for all 12 suites outside the HF suite, which went 71/71 to 71/71.

| Suite | Research table | Re-measured baseline | After this plan |
|---|---|---|---|
| test_tower_capsule | 16/16 rc 0 | 16/16 rc 0 | same |
| test_tower_checks | 23/23 rc 0 | 23/23 rc 0 | same |
| test_tower_donegate | 10/10 rc 0 | 10/10 rc 0 | same |
| test_tower_select | 15/15 rc 0 | 15/15 rc 0 | same |
| test_tower_o4 | rc 0 | rc 0 | same |
| test_tower_ratchet | 21/22 rc 1 (V-TRAT-REAL-CHAINS) | 21/22 rc 1 | same |
| test_tower_inheritance | rc 1 IndexError :264 | rc 1 IndexError | same |
| test_family_injection | 26/26 rc 0 | 26/26 rc 0 | same |
| test_family_baselines | rc 3 INVALID | rc 3 INVALID | same |
| test_baseline_generations | 15/16 rc 1 | 15/16 rc 1 | same |
| test_founder_os_ratchet | 5 failures | 5 failures | same |
| test_gsd_x | (not tabulated) | 13/14 rc 1 (V-GSDX-HOOK: node expected at a Windows path) | same |
| test_human_first_value | n/a | 71/71 rc 0 | 71/71 rc 0 |

No research row differed from the re-measure. The failures in the nine non-green rows are pre-existing and host-related (Windows paths, `drive[0]` on a POSIX path, node expected at `C:\Program Files\nodejs`); none was touched. Several of those suites therefore could not have caught a regression on the paths they fail on, which is why only the unchanged FAIL set, not green, is claimed.

## Owner-side activation (nothing under ~/.claude was written)

1. Copy `hooks/hook-dispatcher.js` to `~/.claude/hooks/hook-dispatcher.js` (T-HOOK-DISPATCHER-DRIFT-001: the dispatcher Claude Code runs is the live copy).
2. Copy `tools/family_donegate_stop.py` into the live skill install, `~/.claude/skills/claude-power-pack/tools/family_donegate_stop.py`, because the stanza resolves `../skills/claude-power-pack/tools/family_donegate_stop.py` relative to the dispatcher.

Until both happen, the live hook registration stays UNJUDGED on this host: every claim above is about the repository dispatcher and the script run through a subprocess wrapper, not about Claude Code's Stop event firing it.

## What this does and does not establish

No existing family enforces anything on real data today. At HEAD every stored B0 check is prose or empty (`tools/test_tower_checks.py` real-population line: UNRUNNABLE_PROSE 41, EMPTY 29, evaluated 0; also recorded as owner-matrix fact 6), and the Stop script blocks only on VIOLATED. The only block observed anywhere in this plan is on a fixture family (`tcand_fixture`, check `file:README.md`).

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Plan vs reality] Worktree started at an older commit than the stated base.**
- **Found during:** startup. HEAD was 17a761a47 and `.planning/phases/` did not exist.
- **Fix:** `git merge --ff-only 8e0c11b9a` (HEAD was an ancestor of the base; nothing discarded).

**2. [Plan vs reality] Plan verify commands begin `cd /home/kobii/missions/hfpe`** (the shared checkout). All instruments here were run from the isolated worktree instead, so the shared checkout and its live writer were not touched.

**3. [Plan vs reality] The plan's persisted commit ledger (protocol 0c) could not be written** under the main repository's `.git/worktrees/...` directory (the sandbox refuses git-plumbing paths outside the worktree). The base is recorded as `plan_head_before` from the known commit and `commits` was measured with `git rev-list --count` against it.

**4. [Rule 1 - plan claim not true] The ledger does not record the NO APLICA reason.** The plan (and threat T-02-02) say each NA is "ledgered with its reason". The ported script writes `"na": sorted(na)`, which is only the ids, plus the verdict `NOT_APPLICABLE`; the reason text is not ledgered. `V-TCAND-STOP-NA` therefore asserts the ledger holds the entry id and `NOT_APPLICABLE`, and separately asserts the reason is parsed from the transcript by the script's own `not_applicable()`. The script was not changed (byte-pinned). T-02-02's mitigation is weaker than stated: the reason is visible only in the transcript.

**5. [Plan shape] Task 1 and Task 2 are not separately committed.** The plan says no commit until Task 3 because `V-HF-MATRIX-TOWER-UNKNOWN` would fail between them; one commit, `678a64e18`, holds all six paths. The instruction to commit per task is met at the plan's own granularity.

**6. [Gate mechanics] `git add` of the two new files was needed before running the Phase 1 matrix gate**, because its symbol check uses `git grep`, which skips untracked files. They were staged by explicit path and then committed by pathspec.

No Rule 2/3 additions. No package installs.

## Threat surface

No new surface beyond the plan's threat model. `V-TCAND-STOP-LEDGER` confirmed the real `~/.claude/state/tower/{donegate_stop,consumption}.jsonl` stat was unchanged across the whole run and no temp HOME gained a `.claude`.

## Known Stubs

None.

## Commits

- `678a64e18` feat(02-01): port family_donegate_stop from 4597c444c, wire Stop chain, re-measure matrix

## Self-Check: PASSED

- FOUND: tools/family_donegate_stop.py (sha256 `2f171c22...819f`), tools/test_tower_hf_candidate.py, this SUMMARY
- FOUND: commit 678a64e18, subject verified with `git log -1 --format=%s`, 0 deleted files in it
- `git status` clean before this SUMMARY was written
