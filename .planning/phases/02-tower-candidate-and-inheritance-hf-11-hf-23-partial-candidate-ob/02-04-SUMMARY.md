---
phase: 02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob
plan: 04
subsystem: tower / mutation proof, phase close
tags: [hfpe, hf-11, hf-23, mutation, regression, liveness]
requires: ["02-03"]
provides:
  - "Mutation harness in tools/test_tower_hf_candidate.py (TCAND_MUTATION_CHILD) with controls and its own refusal gates"
  - "11 V-TCAND-MUTANT-* gates: one planted mutant per load-bearing decision of plans 02-01..02-03, each killed by the gate named for it"
  - "V-TCAND-STOP-LEDGER made robust against live sessions writing the real ledger"
  - "Phase 2 closing statements (below)"
affects: []
key-files:
  created: []
  modified:
    - tools/test_tower_hf_candidate.py
decisions:
  - "A harness failure (missing anchor, timeout, crash, unverifiable restore, dirty file) is reported as FAIL with UNKNOWN, never as a kill and never as OK."
  - "The Stop script is not mutated (V-TCAND-PORT-SHA would catch any edit trivially and say nothing about behaviour); its behaviour is probed through the mutants of the code around it."
metrics:
  duration: "about 45 minutes"
  completed: 2026-12-05
status: complete
plan_head_before: 312d2ab81a5eeb99146d4854f3ffcfdfc6e499ed
commits: 2
actuals:
  tokens: 6494
  tasks: 3
  commits: 2
---

# Phase 2 Plan 04: Mutation proof and phase close

Every Phase 2 gate that carries a decision has now been seen failing against a planted mutant and passing on the real code. The suite is `TCAND_PASS=61/61` (47 behaviour gates, 14 mutation-section gates), the tree is byte-identical after the proof, the 13-suite regression equals the Step 0 baseline and the liveness offender set gained no name.

`commits: 2` is `git rev-list --count 312d2ab81..HEAD` after the last code commit and before this SUMMARY's own commit. `actuals.tokens` is chars/4 over `git diff 312d2ab81 HEAD` (25,977 chars), the same scale as the plan's estimate of 60,000 tokens (over-estimated about 9x). Both numbers come from the measurement, not from narration.

## The seven statements the phase owes the Owner

1. **PORTED vs NEW.** PORTED: `tools/family_donegate_stop.py` (byte-identical to `4597c444c`, sha256 `2f171c22f07fb33616c7d182208b21be7c4fa13fa3534304342824f69598819f`, pinned by `V-TCAND-PORT-SHA`); the `hooks/hook-dispatcher.js` Stop-chain stanza (one comment line changed, the Gate: line, because the original names a file absent from this tree); `modules/gsd_x/cli.py:_tower_dir` honouring `CPP_TOWER_STATE_DIR`. NEW: the `candidate` status and `candidate_entries`, the checked writer `ratchet.write_checked`, `promote_candidate` and `family_baseline promote-candidate`, the DEMOTED/PROMOTED diff kinds, `Family.surface_gate` and `families.surface_of`, the `family_abstained` ledger kind, `scaffold_family` and `family_baseline scaffold`, the registry `vault/tower/candidates/human_first_value.json`, the whole `tools/test_tower_hf_candidate.py` suite and the mutation harness in it.
2. **No existing family enforces anything on real data today.** Every stored B0 check at HEAD is prose or empty: the `test_tower_checks` real-population line reads `UNRUNNABLE_PROSE 41, EMPTY 29, evaluated 0` (population 70, re-read in this plan's regression log); counting the active entries of the newest generation of each of the five real families gives 76 entries, 42 prose, 34 empty, 0 evaluable, 0 delegated. The ported Stop script blocks only on a VIOLATED verdict, so it has never blocked on real data. The only blocks ever observed in Phase 2 are on fixture families built in temp directories.
3. **The repository Stop stanza is inert until the Owner activates it.** The stanza lives in this repository's `hooks/hook-dispatcher.js`. The live install on this host does not have it: `grep -c family_donegate_stop ~/.claude/hooks/hook-dispatcher.js` returns 0 and `~/.claude/skills/claude-power-pack/tools/family_donegate_stop.py` does not exist (read-only observations at close). Owner steps: copy `hooks/hook-dispatcher.js` to `~/.claude/hooks/` and make the live skill install contain `tools/family_donegate_stop.py` (the stanza points at `../skills/claude-power-pack/tools/family_donegate_stop.py`). Live registration is UNJUDGED on this host: nothing here observed the live dispatcher firing the script. This plan wrote nothing under `~/.claude`.
4. **No real family carries the human-first candidate.** Landing one needs an Owner predeclaration document and a V-FINJ population update. Measured while planning (02-03): adding a real family takes `test_family_injection` from 26/26 to 25/26 (`V-FINJ-POPULATION`) and makes `test_family_baselines` INVALID at once. `V-TCAND-REAL-VAULT-UNTOUCHED` proves this phase added nothing to `vault/tower/families` or `vault/tower/baselines`. The candidate path is exercised end to end (`V-TCAND-E2E`) only on a scaffolded fixture family.
5. **Applicability is family-level per session.** The byte-identical Stop script judges any session that received a `kind: family` row for a family. `family_block` writes that row only for a prompt the classifier calls applicable, and writes `family_abstained` otherwise, so one applicable prompt enforces the family for the whole session even if later prompts are headless (`V-TCAND-E2E` step `session-persists`). It is not prompt-level.
6. **Authority is recorded, not authenticated; HF-23 is partial.** `promote_candidate`, `revert` and `write_checked` store the authority string given; nothing verifies who typed it. HF-23's independent cross-family evidence (a second family, a second author, a measured value outcome) is outside this partial and is not claimed.
7. **Mutation table.** See below. All 11 killed on the first run, by the gate named before the run.

## Mutation table

Expected gates were taken from the plan before any mutant ran; no mutant survived and none was weakened or re-aimed. "Also failing" are other gates the same mutant broke (not required).

| Gate | Mutant (file) | Expected gate (killed by it) | Also failing | Restore sha |
|---|---|---|---|---|
| V-TCAND-MUTANT-ACTIVE | `active_entries` excludes only `reverted` (`modules/tower/baselines.py`) | V-TCAND-INERT | PROMOTE-BLOCKS, INHERIT, E2E | match |
| V-TCAND-MUTANT-SELECT | `select_for_injection` no longer drops candidates (`modules/tower/select.py`) | V-TCAND-INERT-SELECT | none | match |
| V-TCAND-MUTANT-DEMOTED | `ratchet.diff` stops emitting DEMOTED (`modules/tower/ratchet.py`) | V-TCAND-REFUSE-WEAKENING | RAW-STILL-DETECTED | match |
| V-TCAND-MUTANT-CHECKED | `write_checked` skips its refusal (`modules/tower/ratchet.py`) | V-TCAND-REFUSE-WEAKENING | REFUSE-ACCEPTED, E2E | match |
| V-TCAND-MUTANT-RUNG | `promote_candidate` drops the rung-0 requirement (`modules/tower/ratchet.py`) | V-TCAND-PROMOTE-REFUSED | none | match |
| V-TCAND-MUTANT-ORIGIN | `promote_candidate` drops the VERIFIED-origin requirement (`modules/tower/ratchet.py`) | V-TCAND-PROMOTE-REFUSED | none | match |
| V-TCAND-MUTANT-SURFACE | `family_block` treats every gated family as applicable (`modules/gsd_x/cli.py`) | V-TCAND-ABSTAINS-HEADLESS | ABSTAINS-UNKNOWN, -KILL, -REFUSED-PATH, ABSTAIN-BOUNDED, E2E | match |
| V-TCAND-MUTANT-INHERIT | `scaffold_family` inherits regardless of surface (`modules/tower/families.py`) | V-TCAND-INHERIT-HEADLESS | INHERIT-UNKNOWN, INHERIT-KILL | match |
| V-TCAND-MUTANT-STATE-DIR | `_tower_dir` ignores `CPP_TOWER_STATE_DIR` (`modules/gsd_x/cli.py`; child HOME is a temp dir) | V-TCAND-PORT-STATE-DIR | the 12 Stop gates, INERT-CONTROL and more | match |
| V-TCAND-MUTANT-STANZA | Stop-chain line for `family_donegate_stop.py` removed (`hooks/hook-dispatcher.js`) | V-TCAND-PORT-WIRED | none | match |
| V-TCAND-MUTANT-REGISTRY | registry check `file:DESIGN.md` becomes prose (`vault/tower/candidates/human_first_value.json`) | V-TCAND-REGISTRY-EVALUABLE | none | match |

Controls (`V-TCAND-MUTATION-CONTROL`): the unmutated child exits 0 with `TCAND_PASS=47/47`; an inert mutant (a comment appended in `active_entries`) also passes clean; a fake child's FAIL line and counts are parsed; a fake rc-0 child that reports 1/2 is not clean. Harness refusals (`V-TCAND-MUTATION-HARNESS`, on throwaway files): missing and repeated anchors edit nothing, a dirty file is not mutated and the child is not run, a concurrent writer's bytes are left untouched, a crash with no FAIL line is not a kill, a timeout and a surviving mutant are reported as such, a wrong failing gate is reported as WRONG_GATE. `V-TCAND-MUTATION-RESTORED`: 7 mutated files byte-identical (sha256), `git diff --quiet` rc 0 over them, working-tree dirty set unchanged.

## Verification (real outputs, in the worktree, `CPP_TOWER_STATE_DIR` unset)

| Check | Result |
|---|---|
| `python3 -B tools/test_tower_hf_candidate.py` | exit 0, `TCAND_PASS=61/61`, no FAIL line, about 42 s |
| Eleven `^  OK   V-TCAND-MUTANT-` lines | 11 |
| `git diff --quiet -- modules/tower modules/gsd_x/cli.py hooks/hook-dispatcher.js vault/tower/candidates` | rc 0 |
| 13 suites vs `/tmp/hfpe-02-baseline/` | return code and the set of FAIL lines identical for all 13 (baseline_generations 1, family_baselines 3, family_injection 0, founder_os_ratchet 1, gsd_x 1, human_first_value 0 with `HF_PASS=71/71`, tower_capsule 0, tower_checks 0, tower_donegate 0, tower_inheritance 1, tower_o4 0, tower_ratchet 1, tower_select 0). The non-zero ones are pre-existing and unchanged. Logs in `/tmp/hfpe-02-04-reg/` |
| `python3 -B modules/liveness/reachability.py` | exit 1 as at baseline. Baseline 337 REACHABLE, 213 ORPHAN, 59 gate offenders; now 339, 211, 57. Offender name set: no name added. Two names left the set, `tower/donegate` and `tower/ratchet`, because the wired Stop script now reaches them. `--baseline` was not run |
| `git status` after everything | clean |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] V-TCAND-STOP-LEDGER flaked under live sessions**
- **Found during:** Task 1 (first full run with the harness; the control child failed 1 run in 6 with only `V-TCAND-STOP-LEDGER` failing, reproduced by a loop of full runs)
- **Issue:** the gate compared the real `~/.claude/state/tower/consumption.jsonl` stat before and after the run. Live Claude sessions on this host append to that file continuously (observed mtime seconds before the run), so the gate failed whenever one wrote inside the window. The mutation harness multiplies the exposure by about 14 child runs, and a flaky control would make every mutant UNKNOWN.
- **Fix:** the gate now fails only if a row whose `sid` starts with `tcand` was appended to the real ledger during the run. A planted control proves the detector says yes (a planted tcand row after a foreign row is reported; the foreign row and an older tcand row are not). Eight consecutive full runs afterwards were green.
- **Files modified:** `tools/test_tower_hf_candidate.py`
- **Commit:** 6aedc178b

**2. [Plan wording] Verify commands run in the worktree, commits per task**
- The plan's verify commands use the shared checkout path; they were run in the isolated worktree as instructed. Task 1 and Task 2 are separate commits (the plan's "one commit" is two here, per the per-task commit rule); the second carries the subject the Task 3 verify checks.

Auth gates: none.

## Known Stubs

None. The mutation section contains no placeholder; every mutant row is run against the real file.

## Commits

- 6aedc178b `test(02-04): tracer - mutation harness with controls kills the active_entries mutant`
- dab080c86 `test(02-04): mutation proof for tower candidate, promotion, applicability and port`

## Owner-side steps (nothing here was done on the live install)

1. Copy `hooks/hook-dispatcher.js` to `~/.claude/hooks/` and make `~/.claude/skills/claude-power-pack/tools/family_donegate_stop.py` exist (copy `tools/family_donegate_stop.py`). Until both, the Stop stanza never runs on this host.
2. To land a real human-first family: write the Owner predeclaration, scaffold it with `family_baseline scaffold` into `vault/tower/`, update the V-FINJ population expectation in `tools/test_family_injection.py` and the family count in `tools/test_family_baselines.py`, then promote entries with `promote-candidate` (recorded reason and authority).
3. Decide whether the recorded-not-authenticated authority string is acceptable for HF-23, and what independent cross-family evidence HF-23 will require.

## Threat Flags

None. The only new surface is test-time: mutants are written into tracked source files in the working tree for the duration of a child run (T-02-17..T-02-21 mitigations are implemented and gated: sha256 restore in `finally`, refusal on a dirty or concurrently changed file, controls, and a temp HOME for the state-dir mutant).

## Self-Check: PASSED

- `tools/test_tower_hf_candidate.py` present, commits 6aedc178b and dab080c86 present on the branch, SUMMARY present.
- Final run `TCAND_PASS=61/61`; `git status` clean before this SUMMARY was added.
