---
phase: 04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through
verified: 2026-12-05T20:00:00Z
status: human_needed
score: 7/7 must-haves verified
covered_files:
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-01-PLAN.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-01-SUMMARY.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-02-PLAN.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-02-SUMMARY.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-03-PLAN.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-03-SUMMARY.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-04-PLAN.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-04-SUMMARY.md
  - .planning/phases/04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through/04-EVIDENCE.md
  - tools/test_hfpe_flywheel.py
  - vault/ceps/events.jsonl
  - vault/knowledge_base/session_lessons.md
  - vault/knowledge_base/ukdl-universal.md
covered_digest: "v1:sha256:3b228b3105874cf8fbc34aa73f711ec0cf4c101e9e4cd70788be933093261fd9"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "After the merge, run the three OWNER-CMD lines of 04-EVIDENCE.md in order (bus, recall, fd07) from the main checkout"
    expected: "bus: one published line then one finding read back; recall: first ledger hit title begins with T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001; fd07: one pending candidate carrying the published claim, promotion is the Owner decision"
    why_human: "The real findings bus, the shared recall index and the FD-07 queue are global stores deliberately not written by any plan (D-01, D-06). The goal says 'through the findings bus'; that leg is proven only against a temporary bus and a temporary state directory."
  - test: "Decide whether the recall block should be wired at the prompt hook of this branch (modules/gsd_x/cli.py has 0 mentions; the installed live copy has 2) and whether to register the publish hook in the home settings"
    expected: "Owner decision; until then the retrievability claim stays at recall-module level, which is how 04-EVIDENCE.md words it"
    why_human: "HF-22 'new project retrieves the pattern without the owner naming it' is shown through the recall module from a fresh query, not through an ordinary session prompt hook. Hook registration under the home settings is an Owner action (HR-001)."
---

# Phase 4: Flywheel cycle (the F6 placeholder as the observed incident) Verification Report

**Phase Goal (ROADMAP + HFPE-PHASES):** the F6 placeholder as the observed incident through CEPS, UKDL and the findings bus, then fix, regression, and retrievability from a fresh query. Requirements HF-18, HF-22, HF-25.
**Verified:** 2026-12-05, HEAD 6503a0951fd0f2a046699193f6a029e71b92a7fc
**Status:** human_needed
**Re-verification:** No, initial verification

The ROADMAP success criterion is the generic "the packet's acceptance holds, with evidence committed". It was made concrete from the packet line above and the backlog acceptance text for HF-18, HF-22 and HF-25 (read from `vault/backlog/2026-12-04_human-first-product-experience.md`), then merged with the plans' must_haves.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | HF-18: one observed incident becomes a deduped causal finding (CEPS) | VERIFIED | `vault/ceps/events.jsonl` +1 line only (prefix check true, 1166 bytes added); event `ceps_a0249a304a715d91`, category scaffold, admission valid, evidence path exists. Gate legs V-FLY-CEPS-ROW and V-FLY-CEPS-ADMIT re-submit the same content to the real `record_error` against a temporary store and get the same id; invalid category and vacuous root cause are rejected. `session_lessons.md` gained the matching 9-line section, append-only (prefix true). |
| 2 | HF-18: ... then an actionable tracked item (UKDL T-entry, bus and FD-07 candidate) | VERIFIED at mechanism level | `T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001` at the ledger tail, 22 lines added, original bytes an exact prefix. V-FLY-BUS (fresh hit true, lead for unanchored, wrong topic and wrong repo return nothing, one line after repeat publish) and V-FLY-FD07 (deposit as hard_rule, 1 pending, second run DUP, noise discarded) pass against temporary stores. The real stores are not written: see human verification item 1. |
| 3 | HF-18: ... then proof/closure (fix and regression linked) | VERIFIED | Independently resolved in the reference clone: d1c7a1ee9 (fix), cd0b17ab5 (fix), f3a86b168 (test) are each an ancestor of the recorded head 958926324 and a descendant of base 60dfe963b; each is named in `03-02-SUMMARY.md` or `03-03-SUMMARY.md`. V-FLY-LINK has three controls (bad sha, unnamed sha, head set to base) that FAIL. |
| 4 | HF-18: no uncapped automatic work; nothing outward done | VERIFIED | No push, merge or issue comment; `git status` clean after my gate run; V-FLY-HERMETIC and V-FLY-HOME-CLEAN (0 files outside the allowed set under the temporary home). Diff fence over 15f7f0f57~1..HEAD: 15 paths, 0 outside gate, three ledgers, events row, phase directory and the two planning state files. |
| 5 | HF-22: retrieval from a fresh query without the owner naming the lesson | VERIFIED | Gate: 4 of 4 paraphrases (free of "F6" and the entry id, with a contamination control) return the entry as the ledger hit whose title carries the id as an exact token. My own, different paraphrases under a fresh temporary HOME and database (193 files, 2882 chunks): "identical value on every row of a duration column ... validation passed", "two emitters hardcode zero ... non negative integer" and "placeholder number in analytics events that looks like real data" all return the entry at rank 1. |
| 6 | HF-22: nonmatching queries abstain; no duplicate store | VERIFIED | Gate V-FLY-RECALL-NEG (2 unrelated, 1 near miss returns the neighbour T-PRODUCERLESS-FIELD-001, not the entry). My own "css grid layout for a pricing page" and "rotate stripe webhook secret" return no entry (the first returns unrelated plan chunks, the second nothing). Knowledge went into the existing ledger and CEPS store, no new store. |
| 7 | HF-25: reachable from a fresh query by a committed hermetic test, with discriminating power | VERIFIED | `tools/test_hfpe_flywheel.py` (1180 lines). I ran `HFPE_FLY_FINAL=1 HFPE_ORCAX_BASE=60dfe963b HFPE_ORCAX_WORKTREE=/home/kobii/missions/hfpe-orcax-reference-slice python3 -B tools/test_hfpe_flywheel.py` under a temporary HOME: exit 0, `FLY_PASS=37/37 FAIL=0 UNKNOWN=0`, 4.8 s, tree unchanged. Nine planted mutants and corruptions (M1 entry removed, M2 retrieval terms scrubbed, M3 id renamed where presence-only and prefix-only assertions stay green, S1 to S6 on the CEPS, bus and FD-07 legs) each print RED observed on their named gate; each has a control for the mutator. |

**Score:** 7/7 truths verified; 0 behavior-unverified. The residuals below are not gaps in these truths but Owner actions the plans deliberately left undone.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `tools/test_hfpe_flywheel.py` | V-FLY gate with FLY_PASS | VERIFIED | 1180 lines, 37 legs, wired to `modules/gsd_x/recall.py`, `tools/ceps.py` record_error, `fd_07_flywheel.run_flywheel`, `pm_03_bus.FindingsBus`, and reuses the scan functions of `tools/test_orcax_reference_slice.py` |
| `vault/knowledge_base/ukdl-universal.md` | one T-entry appended at the tail | VERIFIED | entry at line 13529, preceded by the CEPS bullet, append-only |
| `vault/ceps/events.jsonl` | one scaffold event | VERIFIED | 80 lines, last is the incident event |
| `04-EVIDENCE.md` | chain, mutants, regression, links, one Owner command per store | VERIFIED | 3 OWNER-CMD, 4 FLAGS-CONFIRMED, 9 mutants, 4 REGRESSION, 3 LINK, 6 NOT-DONE; scope-of-claim section limits the claim to the recall module |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| gate | recall module | `refresh(build_sources(...), tmp db)` then `query` | WIRED (run by me with independent queries) |
| CEPS event | session lessons | record_error distribute | WIRED (9-line section present) |
| gate | CEPS, FD-07, bus modules | patched constants, explicit state dirs | WIRED (legs pass, S1 to S6 turn them red) |
| evidence | gate constants | Owner commands from `BUS_TOPIC` etc. | WIRED |
| gate final mode | summaries and evidence | V-FLY-SUMMARIES, 5 files present, controls FAIL | WIRED |

### Behavioral Spot-Checks and Regression

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| flywheel gate, final mode, downstream env | see truth 7 | 37/37, exit 0 | PASS |
| `test_ceps_full_cycle` | temp HOME | exit 1, `CYCLE_PASS=false failed: V-FULL-7, V-FULL-8`, cause `No module named pytest` | Same as baseline, pre-existing, environment |
| `test_ceps_closed_loop` | temp HOME | exit 0, CEPS_PASS=10/10 | PASS |
| `test_human_first_value` | temp HOME | exit 1, HF_PASS=70/71, only V-HF-LIVENESS-NEW-MODULES (68 offenders > 59) | Same as baseline, standing liveness debt |
| `test_orcax_reference_slice` | worktree and base env | OXRS_PASS=17/17 | PASS |
| `modules/liveness/reachability.py` | temp HOME | exit 1 (standing orphans), no line mentions the flywheel gate | No new line observed |

I did not diff the baseline logs byte for byte, only the exit code and counter line, which match the evidence file. The pre-existing cause for `test_ceps_full_cycle` is visible in its own output.

### Requirements Coverage

| Requirement | Description (backlog acceptance) | Status | Evidence |
|-------------|----------------------------------|--------|----------|
| HF-18 | one observed incident to deduped causal finding to tracked item to proof/closure; no uncapped automatic work | SATISFIED at mechanism level, real global stores pending Owner | truths 1 to 4 |
| HF-22 | new project retrieves proven pattern without owner naming it; nonmatching abstains; no duplicate store | SATISFIED at recall-module level (as claimed) | truths 5, 6 |
| HF-25 | each obligation stable id, linked receipt, actual retrieval demonstrated, future regression traced to existing authority | SATISFIED for this slice (id, CEPS id, links, retrieval, regression gates); full backlog reconciliation is Phase 5 | truths 3, 7 |

No orphaned requirements: all three mapped IDs are claimed by the plans.

### Anti-Patterns Found

None blocking. No TBD, FIXME or XXX in `tools/test_hfpe_flywheel.py` or the appended ledger text. No placeholder returns; every leg has a positive and a negative control.

### Deferred Items

None. Phase 5 owns the ledger reconciliation and backlog dispositions; that is out of this phase's goal.

## Human Verification Required

### 1. Run the three Owner commands against the real global stores
**Test:** after the merge, run the `bus`, `recall` and `fd07` OWNER-CMD lines from `04-EVIDENCE.md`, from the main checkout (recall from the branch checkout before the merge).
**Expected:** one bus line published and read back; first recall ledger hit titled `T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001`; one pending FD-07 candidate (promotion is the Owner's call).
**Why human:** the plans deliberately never write the real bus, shared recall index or FD-07 queue, so "through the findings bus" is shown only against temporary stores.

### 2. Decide the prompt-hook wiring
**Test:** decide whether to wire the recall block in `modules/gsd_x/cli.py` of this branch and whether to register the publish hook in the home settings.
**Expected:** Owner decision. Until then the claim stays at recall-module level.
**Why human:** ordinary-session reach is not shown by this phase and is not claimed.

## Warnings (not blocking)

- `.planning/ROADMAP.md` still shows plans 04-02, 04-03 and 04-04 unchecked and Phase 4 as "0/0 Not started"; `.planning/STATE.md` has no entries for 04-02 to 04-04. The orchestrator should tick both once this verification is accepted.
- The link leg depends on the Orca X reference worktree: without `HFPE_ORCAX_WORKTREE` the gate exits 2 with 4 UNKNOWN legs and no FAIL (stated honestly in the evidence). The shas are stable only on the reference branch; the Owner may squash on merge.
- Merge tail conflicts on the three appended files are expected with other branches (MERGE-NOTE); keep both sides and rerun the gate.

## Gaps Summary

No gaps. Every must-have resolves to VERIFIED. The status is `human_needed` only because two Owner actions are outstanding by design: running the three global-store commands and deciding the hook wiring.

---

_Verified: 2026-12-05_
_Verifier: Claude (gsd-verifier)_
