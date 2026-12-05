---
phase: 02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob
verified: 2026-12-05T18:00:00Z
status: passed
score: 6/6 must-haves verified
covered_files:
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-01-PLAN.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-01-SUMMARY.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-02-PLAN.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-02-SUMMARY.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-03-PLAN.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-03-SUMMARY.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-04-PLAN.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-04-SUMMARY.md
  - .planning/phases/02-tower-candidate-and-inheritance-hf-11-hf-23-partial-candidate-ob/02-CONTEXT.md
  - hooks/hook-dispatcher.js
  - modules/gsd_x/cli.py
  - modules/tower/baselines.py
  - modules/tower/families.py
  - modules/tower/ratchet.py
  - modules/tower/select.py
  - tools/family_baseline.py
  - tools/family_donegate_stop.py
  - tools/test_human_first_value.py
  - tools/test_tower_hf_candidate.py
  - vault/specs/HFPE-PHASES.md
  - vault/specs/hfpe-owner-matrix.md
  - vault/tower/candidates/human_first_value.json
covered_digest: "v1:sha256:7d1054d152043a764b85774e2326adac92213835e10d29f4bb669b3057960fff"
behavior_unverified: 0
overrides_applied: 0
gaps: []
---

# Phase 2: Tower candidate and inheritance (HF-11, HF-23 partial) Verification Report

**Phase Goal (packet, vault/specs/HFPE-PHASES.md line 4):** CANDIDATE obligation in modules/tower enforced only through the existing tools/family_donegate_stop.py after promotion; a fresh-scaffold inheritance test; a weakening generation refused. Done-gate (02-CONTEXT.md): fresh scaffold inherits the candidate; a weakening generation is refused; existing tower tests stay green.
**Verified:** 2026-12-05, branch hfpe/phase2-exec, HEAD 3b7783131
**Status:** passed
**Re-verification:** No, initial verification

## Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | A candidate entry is stored in a generation and diffed, but never judged, injected or enforced | VERIFIED | `baselines.active_entries` excludes `reverted` and `candidate` (baselines.py), `select_for_injection` drops candidates (select.py). Own probe: scaffolded family has 2 candidate entries, `active_entries` = 0, `family_block` text length 0, Stop silent. Suite gates V-TCAND-INERT, INERT-CONTROL, INERT-SELECT |
| 2 | Enforcement happens only through the existing, unmodified `tools/family_donegate_stop.py`, and only after a recorded promotion | VERIFIED | sha256 of the script = `2f171c22...819f` (equal to the pinned 4597c444c blob, V-TCAND-PORT-SHA OK). `promote_candidate` requires reason, authority, rung-0 check, VERIFIED origin and writes via `write_checked` with kind PROMOTED. Own probe: after `promote_candidate` the real Stop script, run via its `__main__`, returns `{"decision": "block", ...}` for a repo with no DESIGN.md |
| 3 | A fresh scaffold of a user-facing family inherits the candidate; headless/unknown/kill-switch scaffolds inherit nothing | VERIFIED | Own probe: `scaffold_family` with a dashboard/login description inherited both `human_first_value-*` entries as `candidate` in B0; a headless library CLI description inherited `[]`. Suite gates V-TCAND-INHERIT, INHERIT-HEADLESS, INHERIT-UNKNOWN, INHERIT-KILL |
| 4 | A weakening generation is refused | VERIFIED (scope noted in Warnings) | Own probe: `write_checked` with a promoted entry's check set to `""` raises `RatchetRefusal: unrecorded change ... WEAKENED`, generations stayed `[0, 1]`. Gates V-TCAND-REFUSE-WEAKENING (14 unrecorded changes), REFUSE-ACCEPTED, REFUSE-DUPLICATE, RAW-STILL-DETECTED, E2E step `weakening-refused` |
| 5 | Applicability is gated by the Phase 1 classifier: headless prompts abstain and write `family_abstained`, never `kind: family` | VERIFIED | Own probe: headless prompt yields empty block text and silent Stop. Gates APPLIES-EN, APPLIES-ES, ABSTAINS-*, ABSTAIN-BOUNDED, UNGATED-UNCHANGED; `test_family_injection` unchanged at 26/26 |
| 6 | Existing tower suites keep their baseline results; no real family or generation added; no new liveness offender | VERIFIED | See regression table and liveness below. `git diff 8e0c11b9a..HEAD -- vault/tower/families vault/tower/baselines` is empty (V-TCAND-REAL-VAULT-UNTOUCHED OK) |

**Score:** 6/6 truths verified, 0 behavior-unverified. Each behavior-dependent truth (inertness, promotion, abstention, refusal) is exercised by a passing test and by my own out-of-repo probe.

## Roadmap Success Criterion

"The packet's acceptance for this phase holds, with evidence committed": holds. Evidence is committed as `tools/test_tower_hf_candidate.py` (61 gates) and the four SUMMARYs; the packet acceptance clauses map to truths 2, 3 and 4.

## Behavioral Spot-Checks and Gates Run

| Gate | Command | Result | Status |
|------|---------|--------|--------|
| Phase suite | `python3 -B tools/test_tower_hf_candidate.py` | `TCAND_PASS=61/61`, rc 0 (47 behaviour gates, 14 mutation-section gates, 11 planted mutants each killed by the gate named for it, files restored byte-identical, working tree clean after) | PASS |
| Phase 1 suite | `tools/test_human_first_value.py` | rc 0, same FAIL lines as baseline (the baseline log has the same 2 FAIL-substring lines, a pre-existing mutant-harness text) | PASS |
| Hook syntax | `node --check hooks/hook-dispatcher.js`; `node hooks/_tests/test-stop-schema.js` | ok; 15 pass, 0 fail | PASS |
| Independent E2E probe | `/tmp/v2/probe2.py` (scaffold, inert, promote, Stop block, weaken refused, headless abstain) | all steps as expected | PASS |

### Regression against `/tmp/hfpe-02-baseline/` (return code and FAIL-line set, 13 suites re-run)

| Suite | Now rc | Baseline rc | FAIL lines |
|-------|--------|-------------|------------|
| test_tower_capsule | 0 | 0 | identical |
| test_tower_checks | 0 | 0 | identical |
| test_tower_donegate | 0 | 0 | identical |
| test_tower_select | 0 | 0 | identical |
| test_tower_o4 | 0 | 0 | identical |
| test_tower_ratchet | 1 | 1 | identical (known V-TRAT-REAL-CHAINS, Windows paths) |
| test_tower_inheritance | 1 | 1 | identical (known IndexError) |
| test_family_injection | 0 | 0 | identical |
| test_family_baselines | 3 | 3 | identical (known INVALID) |
| test_baseline_generations | 1 | 1 | identical |
| test_founder_os_ratchet | 1 | 1 | identical |
| test_gsd_x | 1 | 1 | identical |
| test_human_first_value | 0 | 0 | identical |

The baseline log was measured by the executor on the pre-phase commit, not re-measured here on the parent; the SUMMARY states the method and the logs are present. test_cdio_mobile 5/6 is the known pre-existing drift and was not touched by this phase.

### Probe Execution / Liveness

`python3 -B modules/liveness/reachability.py`: rc 1, same as baseline (standing debt). Modules 550, REACHABLE 339 (baseline 337), ORPHAN 211 (baseline 213), gate offenders 57 (baseline 59). `tower/donegate` and `tower/ratchet` left the offender list because the Stop script now reaches them. No new offender.

## Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `tools/family_donegate_stop.py` | VERIFIED | 169 lines, byte-identical to pinned sha, wired in dispatcher Stop chain, imports `modules.tower.donegate` and `families` |
| `hooks/hook-dispatcher.js` stanza | VERIFIED | One stanza after `output_contract_stop.js`, node --check ok |
| `modules/tower/{baselines,select,ratchet,families}.py` | VERIFIED | Substantive changes, no stub, no TBD/FIXME/XXX/TODO in the diff |
| `modules/gsd_x/cli.py` (`family_block`, `_tower_dir`) | VERIFIED | Writes `kind: family` or `family_abstained`; honours `CPP_TOWER_STATE_DIR` so writer and reader agree |
| `tools/family_baseline.py` | VERIFIED | `promote-candidate` and `scaffold` subcommands call `ratchet.promote_candidate` and `families.scaffold_family` |
| `vault/tower/candidates/human_first_value.json` | VERIFIED | Two entries, rung-0 checks (`file:DESIGN.md`, `regex:DESIGN.md::(?m)^value:`), origins verified by the promotion path in my probe |
| `tools/test_tower_hf_candidate.py` | VERIFIED | 1751 lines, 61 gates, mutation harness with controls |

## Key Link Verification

| From | To | Status |
|------|----|--------|
| dispatcher Stop chain | `family_donegate_stop.py` | WIRED (V-TCAND-PORT-WIRED; planted mutant removing the line is killed) |
| `cli.family_block` | `capability_runtime.human_first:classify` via `families.surface_of` | WIRED (probe: user-facing writes block, headless abstains) |
| `promote_candidate` | `write_checked` | WIRED (PROMOTED recorded in `changes`, chain ok) |
| `scaffold_family` | candidate registry | WIRED (probe: B0 inherits both entries) |

## Requirements Coverage

The roadmap requirement field points at the packet file `vault/specs/HFPE-PHASES.md` (a Windows path from the planner, unreadable on this host as a path but present in-tree). Packet acceptance for Phase 2 satisfied as shown in truths 1 to 4. HF-23 is explicitly partial: no independent cross-family evidence, no second family; this is the packet's own scoping, not a gap.

## Anti-Patterns Found

None in the phase diff (no TBD/FIXME/XXX/TODO/HACK added). No stubs on the verified paths.

## Warnings (disclosed limitations; none blocks the phase goal)

1. **Weakening refusal is opt-in at the write API.** `ratchet.write_checked` refuses unrecorded changes, but `baselines.write_generation` stays raw by design (02-02 plan truth 5). A raw unrecorded weakening is only detected by `verify_chain`, surfaced as report-only `chain_ok` in `donegate.judge`; the Stop script does not read it. Matches the plan's own truth and the packet wording ("refused"), but a caller that bypasses `write_checked` is not stopped at write time.
2. **Live activation is Owner-side.** The repository dispatcher is not the one Claude Code runs; `~/.claude/hooks/hook-dispatcher.js` and `~/.claude/skills/claude-power-pack/tools/family_donegate_stop.py` need the Owner copy steps named in the 02-01 and 02-04 SUMMARYs. Matrix facts 3 states this.
3. **No real family carries the candidate and no existing family enforces on real data** (all stored B0 checks are prose or empty, 41/29/0 evaluated). The phase proves the mechanism on fixture families only, and says so (02-04 statement 2 and 4).
4. **Authority is a recorded string, not an authenticated identity**; enforcement is per session, not per prompt (a later headless prompt in a session that already had an applicable one stays enforced). Both disclosed in 02-04.
5. Regression baseline logs are the executor's, not independently re-measured on the parent commit here; the 13 suites' return codes and FAIL sets equal them.

## Human Verification Required

None for the phase goal. Owner activation steps (warning 2) are a deployment decision, not a verification gap.

## Gaps Summary

No gaps. Goal achieved: a candidate obligation exists in `modules/tower`, is inert until a recorded promotion, is enforced only through the byte-identical existing Stop script afterwards, is inherited by fresh user-facing scaffolds and not by headless ones, and an unrecorded weakening through the checked write path is refused. Existing tower suites hold their baseline.

---

_Verified: 2026-12-05_
_Verifier: Claude (gsd-verifier)_
