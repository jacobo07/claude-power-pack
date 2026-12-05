---
phase: 02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob
plan: 02
subsystem: tower / baselines ratchet
tags: [hfpe, hf-23, candidate, promotion, anti-downgrade, ratchet]
requires: ["02-01"]
provides:
  - "candidate entry status: stored and diffed, never judged, injected or enforced"
  - "ratchet DEMOTED / PROMOTED kinds, write_checked, promote_candidate"
  - "family_baseline promote-candidate subcommand"
  - "V-TCAND gates 16-28 (suite 28/28)"
affects: [02-03, 02-04]
key-files:
  modified:
    - modules/tower/baselines.py
    - modules/tower/select.py
    - modules/tower/ratchet.py
    - tools/family_baseline.py
    - tools/test_tower_hf_candidate.py
decisions:
  - "Raw bl.write_generation is unchanged; refusal lives in the new ratchet.write_checked, and verify_chain keeps detecting the raw path."
  - "promote_candidate writes status auto, not reviewed; review stays a separate Owner step."
  - "authority is a recorded string, not an authenticated identity."
metrics:
  duration: "about 45 minutes"
  completed: 2026-12-05
status: complete
plan_head_before: 119a1bc5e
commits: 4
actuals:
  tokens: 10000
  tasks: 3
  commits: 4
---

# Phase 2 Plan 02: Candidate tier, recorded promotion, checked writes

A `candidate` entry can now sit in a tower generation with no effect on any path. It becomes enforced only through a recorded promotion that needs an evaluable check and a verifying origin. The ported Stop script then blocks on it, and the existing `revert` rolls it back. The checked write path refuses any unrecorded weakening.

`commits: 4` is measured as `git rev-list --count 119a1bc5e..HEAD` after the last code commit and before this SUMMARY's own commit; `119a1bc5e` is the 02-01 summary commit this worktree was fast-forwarded to. `actuals.tokens` is chars/4 over `git diff 119a1bc5e HEAD` (39,954 chars), the same scale as the plan's estimate (70,000 tokens), so the plan over-estimated by about 7x.

## What was built

| Item | Where |
|---|---|
| `CANDIDATE` status; `active_entries` excludes reverted AND candidate; new `candidate_entries` | `modules/tower/baselines.py` |
| `select_for_injection` drops candidates (in no output channel: not injected, deferred or in reasons) | `modules/tower/select.py` |
| `DEMOTED` / `PROMOTED` diff kinds, `write_checked`, `promote_candidate` | `modules/tower/ratchet.py` |
| `promote-candidate <family> <id> --reason R --authority A` (REFUSED -> exit 2) | `tools/family_baseline.py` |
| 13 new gates | `tools/test_tower_hf_candidate.py` |

No new file under `modules/` (liveness rule). `ratchet._active` was deliberately left alone, so `diff` still tracks candidates and a weakened candidate is a regression.

## Verification (all observed in this worktree, `CPP_TOWER_STATE_DIR` unset)

`python3 -B tools/test_tower_hf_candidate.py`: `TCAND_PASS=28/28`, rc 0 (the 15 plan 02-01 gates unchanged plus 13 new). RED was observed twice before each implementation (`AttributeError: ... has no attribute 'candidate_entries'`, then `'promote_candidate'`).

| Gate | Evidence |
|---|---|
| V-TCAND-INERT | candidate stored (`candidate_entries` returns it); `active_entries` empty; `judge` lists no entry; `family_block` returns "" and writes no family row; the Stop script does not block, also with a hand-forced family row (ledger `verdicts {}`) |
| V-TCAND-INERT-CONTROL | same fixture with status `auto`: family row written, Stop blocks naming the entry |
| V-TCAND-INERT-SELECT | candidate in neither injected, deferred nor reasons, including under overflow where `deferred` is shown reachable |
| V-TCAND-PROMOTE-REFUSED | 8 refusals, generation list unchanged each time (empty reason, empty authority, unknown id, status auto, delegated check, prose check, empty check, origin not VERIFIED); control: the valid candidate promotes |
| V-TCAND-PROMOTE-BLOCKS | before promotion no block; after it B1 holds status `auto`, `changes[id] = {kind PROMOTED, reason, authority}`, `verify_chain` ok, family row written, Stop blocks naming the entry |
| V-TCAND-ROLLBACK | `ratchet.revert` writes B2 (kind REVERTED, chain ok); a fresh session gets no block and the Stop script (forced row) no longer blocks |
| V-TCAND-REFUSE-WEAKENING | 14 unrecorded changes across candidate, promoted and reviewed entries refused naming id and kind, nothing written |
| V-TCAND-REFUSE-ACCEPTED | WEAKENED (candidate) and DEMOTED (promoted) written when recorded; a blank authority is still refused |
| V-TCAND-REFUSE-DUPLICATE | duplicate ids refused, nothing written |
| V-TCAND-RAW-STILL-DETECTED | raw `write_generation` still writes an unrecorded demotion and promotion; `verify_chain` reports DEMOTED and PROMOTED at B1 |
| V-TCAND-CLI-PROMOTE | no `--authority`: REFUSED, rc 2, no generation; with it: rc 0, one generation |
| V-TCAND-CALLER-AUDIT | see below |
| V-TCAND-REVIEW-NO-FLIP | advisory, see below |

Mutation drill (one-off script in /tmp, not shipped), each defect injected in-process, FAIL set observed: dropping DEMOTED/PROMOTED from `diff` fails REFUSE-WEAKENING and RAW-STILL-DETECTED; letting `active_entries` include candidates fails INERT and PROMOTE-BLOCKS; removing the select filter fails INERT-SELECT; neutering the rung check fails PROMOTE-REFUSED. A fifth mutation (making `write_checked` a raw write) crashed the suite with an uncaught `ValueError` at the duplicate-id gate instead of failing a gate, so it shows sensitivity but not a clean per-gate attribution.

### Caller audit (V-TCAND-CALLER-AUDIT)

Discovered by `git grep -l -w active_entries -- modules tools hooks wiki`, 17 files. The first run FAILED honestly: my own new docstring and comment in `ratchet.py` and `select.py` name the function and were reported unaudited. They were added as MENTION rows (the discovery matches names, not calls, which is conservative). Planted controls (a removed row reported unaudited, a bogus row reported stale) both fire.

| File | Class | What it does with the entries; why excluding candidates is right |
|---|---|---|
| modules/tower/baselines.py | DEFINITION | the exclusion lives here once |
| modules/gsd_x/cli.py | INJECTS | `family_block` offers entries and writes the row the Stop script judges; a candidate must not be offered |
| modules/tower/donegate.py | JUDGES | `judge` verdicts every active entry and sets `would_block`; a candidate must not block |
| tools/founder_round.py | INJECTS | `context_for` hands the business_round baseline to `compile_context`; a candidate is not a governing rule yet |
| tools/o0_measure.py | MEASURES | `coverage_check` demands one probe per B0 id; a candidate is not enforced, so no probe is owed |
| wiki/tools/cbr_probe.py | MEASURES | read-only report of what is in force |
| modules/tower/ratchet.py, modules/tower/select.py | MENTION | docstring / comment only; `ratchet._active` deliberately keeps candidates |
| wiki/raw/2026-10-01-cbr-internal-inventory.md | DOC | frozen historical inventory, never rewritten |
| 8 test files (baseline_generations, family_injection, founder_os_ratchet, tower_checks, tower_donegate, tower_ratchet, tower_select, this suite) | TEST | unaffected, no candidate present |

Measured on real data (`python3 -I` over `vault/tower/baselines/*/B*.json`): 10 generation files, 152 entries (145 reviewed, 7 auto), **0 candidates**. So excluding candidates changes nothing on real data today. The count is printed as evidence in the gate, not asserted, so a future legitimate real candidate does not break the suite.

### Advisory: can `family_baseline review` flip a candidate to reviewed? No.

`review` only lists entries whose status is `auto` and then runs `verify`; it writes nothing. A grep shows the only non-test writer of status `reviewed` is `build_b0` (B0 only). `V-TCAND-REVIEW-NO-FLIP` pins it: a candidate stays one generation, status `candidate`, not listed; the same fixture as `auto` is listed (control). Consequence: there is no CLI path from `candidate` to `reviewed`; `promote-candidate` yields `auto`, and nothing in the repo turns `auto` into `reviewed` either (that Owner step has no command today). A raw write candidate to reviewed would be an unrecorded PROMOTED, which `verify_chain` reports and `write_checked` refuses (both gated).

### Regression against the plan 02-01 baseline

13 suites run one at a time, logs in `/tmp/hfpe-02-02-reg/`. Return code and the FAIL set are identical to `/tmp/hfpe-02-baseline/` for all 13: capsule 16/16, checks 23/23, donegate 10/10, select 15/15, o4 rc 0, **ratchet 21/22 rc 1 (only V-TRAT-REAL-CHAINS, web_surface TAMPERED, pre-existing)**, inheritance rc 1 (IndexError), family_injection 26/26, family_baselines rc 3, baseline_generations 15/16, founder_os_ratchet 5 failures, gsd_x 13/14, human_first_value 71/71. Several of those suites fail for pre-existing Windows-path reasons and so could not catch a regression on the paths they fail on; only "unchanged FAIL set" is claimed, not green.

Liveness (`modules/liveness/reachability.py`, rc 1 both times): baseline read 337 REACHABLE / 213 ORPHAN / 59 offenders; now 339 / 211 / 57. The two modules that became reachable are `tower/donegate` and `tower/ratchet`, which left the orphan list because the Stop script ported in 02-01 imports them (the baseline was measured before that port). This plan added no module.

## Deviations from Plan

1. **[Plan shape] Four commits, not one.** The caller asked for atomic per-task commits, while the plan's Task 3 asks for one pathspec commit. I committed per task (`8d6207eb8`, `96b617946`, `13549f668`) plus one for the advisory gate (`c7fd89e77`). Task 3's subject check (`^feat(02-02): candidate tier`) was satisfied at the time of the third commit.
2. **[Plan vs reality] Plan verify commands start with `cd /home/kobii/missions/hfpe`.** All were run from this worktree instead, so the shared checkout was never touched.
3. **[Plan vs reality] The persisted commit ledger (protocol 0c) was not written.** The sandbox refused the compound git-dir command; `plan_head_before` is the known base `119a1bc5e` and `commits` was measured with `git rev-list --count`.
4. **[Rule 1 - own change tripped the audit] V-TCAND-CALLER-AUDIT initially failed** on my own docstring/comment mentions in ratchet.py and select.py; fixed by two MENTION rows, not by loosening discovery.
5. **[Plan gap] REFUSE-WEAKENING "14 sub-cases = 7 kinds x 2 entry states" is not literally constructible** (a candidate cannot be DEMOTED, a promoted entry cannot be PROMOTED). The 14 are: candidate x {WITHDRAWN, REVERTED, WEAKENED, CHECK_CHANGED, REWORDED, PROMOTED to auto, PROMOTED to reviewed}, promoted x {WITHDRAWN, REVERTED, WEAKENED, CHECK_CHANGED, REWORDED, DEMOTED}, reviewed x {DEMOTED}.
6. **[Plan shape] V-TCAND-CLI-PROMOTE runs the refusal case first**, on a candidate that would otherwise promote, so the refusal is attributable to the missing `--authority` alone.
7. **[Addition] V-TCAND-REVIEW-NO-FLIP** (not in the plan) answers the caller's advisory.
8. Extra key `written_by` (the authority) is added to generations written by `write_checked`; it does not collide with `_CORE`. `promote` still writes `promoted_by`.

## Threat model dispositions

T-02-07 mitigated and gated (RAW-STILL-DETECTED; hash anchoring untouched). T-02-09 mitigated (PROMOTE-REFUSED: rung 0 and VERIFIED origin required; unrecorded flip is a PROMOTED regression). T-02-10 mitigated (DEMOTED kind; REFUSE-WEAKENING). T-02-11 mitigated (INERT-SELECT).

**T-02-08 accepted, restated: the `authority` argument is recorded, not authenticated.** Anyone who can call `promote_candidate` or edit a generation file can write any authority string. HF-23's independent cross-family evidence for promotion is outside this partial; `promote_candidate` checks an evaluable check and a verifying origin, not who or what judged the candidate good.

## Known limits

- `promote_candidate` resolves a relative `origin.file` against the current working directory (inherited from `verify_origin`); the CLI must be run from the repository root.
- Nothing in the repository sets `reviewed` after B0, so promoted entries stay `auto` until an Owner review step that has no command.
- The existing `ratchet.revert` can revert a candidate entry too (it is in `_active`); that is treated as a recorded REVERTED change, as for any entry.

## Threat Flags

None. No new network, auth or trust-boundary surface; nothing under `~/.claude` or the real `vault/` was written (tests use temp roots; the real tower ledger is stat-compared in V-TCAND-STOP-LEDGER).

## Known Stubs

None.

## Commits

- `8d6207eb8` feat(02-02): candidate status is stored but inert in baselines and select
- `96b617946` feat(02-02): recorded candidate promotion and checked writes that refuse weakening
- `13549f668` feat(02-02): candidate tier caller audit, discovered by git grep, with planted controls
- `c7fd89e77` test(02-02): pin that family_baseline review cannot flip a candidate to reviewed

## Self-Check: PASSED

- FOUND: modules/tower/ratchet.py defines `write_checked` and `promote_candidate`; modules/tower/baselines.py defines `candidate_entries`; tools/family_baseline.py handles `promote-candidate`; no new file under modules/
- FOUND: commits 8d6207eb8, 96b617946, 13549f668, c7fd89e77 in `git log 119a1bc5e..HEAD`, subjects checked with `git log`
- Final run `TCAND_PASS=28/28`, rc 0
