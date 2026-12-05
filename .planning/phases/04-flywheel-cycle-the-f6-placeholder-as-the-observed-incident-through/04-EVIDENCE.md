# Phase 4 Evidence: flywheel cycle for the constant-measurement placeholder incident

Ids, shas, counts and enumerated verdicts only. The gate is `tools/test_hfpe_flywheel.py`; every figure below was observed from a run of it or of the gates named in the Regression section.

## Scope of the claim

The lesson is retrievable at the recall-module level from a fresh query over the repository ledgers. This is proven by `tools/test_hfpe_flywheel.py`, which builds the recall index under a temporary home and database from the repository ledgers and asks four fresh paraphrases through the recall module; each must return the ledger entry `T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001` as a ledger hit whose title carries that id as an exact token (4 of 4). A negative arm (2 unrelated queries, 1 near miss) must not return it. Nothing in this file states what any session loads at its prompt hook.

The incident chain: incident (constant measurement accepted by a type-only schema) to causal finding (CEPS event `ceps_a0249a304a715d91`, category `scaffold`, admission `valid`) to tracked item (UKDL entry `T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001` at the ledger tail, FD-07 candidate queued as `pending`, not promoted) to proof (the three downstream commits in the Link section, plus the gate legs).

## Gates

| Plan | Gate counter line before | Gate counter line after | Exit after |
|------|--------------------------|--------------------------|------------|
| 04-01 | FLY_PASS=3/4 FAIL=1 UNKNOWN=0 (lesson absent, then record only) | FLY_PASS=4/4 FAIL=0 UNKNOWN=0 | 0 |
| 04-02 | FLY_PASS=4/4 FAIL=0 UNKNOWN=0 | FLY_PASS=17/17 FAIL=0 UNKNOWN=0 | 0 |
| 04-03 | FLY_PASS=17/17 FAIL=0 UNKNOWN=0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 | 0 |
| 04-04 (run recorded here, downstream environment supplied) | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 | 0 |

Counters are equal in the last run (37 of 37), with no UNKNOWN leg. With the downstream worktree variable removed the same gate exits 2 with the link leg UNKNOWN and no FAIL (observed again in plan 04-04 task 3).

## Mutants and corruptions

Nine planted corruptions, each applied to a temporary copy and each observed turning a named gate red; the real files were never edited.

- S1 RED observed gate=V-FLY-CEPS-ROW (category no longer scaffold)
- S2 RED observed gate=V-FLY-CEPS-ROW (evidence path absent)
- S3 RED observed gate=V-FLY-CEPS-ADMIT (vacuous root cause rejected, no event)
- S4 RED observed gate=V-FLY-BUS (bus queried on another directory, fresh hit false)
- S5 RED observed gate=V-FLY-FD07 (destination not hard_rule, pending 0)
- S6 RED observed gate=V-FLY-FD07 (second run on a fresh directory, dup 0 deposited 1)
- M1 RED observed gate=V-FLY-RECALL-POS (entry block cut out; missed 4 of 4)
- M2 RED observed gate=V-FLY-RECALL-POS (retrieval terms scrubbed, id token kept, 26 replacements; missed 4 of 4)
- M3 RED observed gate=V-FLY-RECALL-POS (id renamed by a suffix, body kept; missed 4 of 4; a presence-only and a bare-prefix assertion both stay green on the same hits, the token-exact title assertion turns red)

## Link

Downstream fix and regression commits, cited as of the recorded head of the reference-slice branch (958926324f3bed5e2860a886c6d43031b40dcf83); the Owner may squash on merge, so the shas are stable only on that branch. CPP-side gate id: `tools/test_orcax_reference_slice.py`; Phase 3 documents naming the shas: `03-02-SUMMARY.md` (all three) and `03-03-SUMMARY.md` (the test commit); the Phase 3 evidence file is `03-EVIDENCE.md`. Controls observed: planted bad sha FAIL, sha removed from the document text FAIL, head set to base FAIL.

LINK d1c7a1ee9 type=fix ancestor_of_head=yes
LINK cd0b17ab5 type=fix ancestor_of_head=yes
LINK f3a86b168 type=test ancestor_of_head=yes

Gate leg: V-FLY-LINK (OK, 3 shas resolved, each an ancestor of the recorded head and a descendant of the recorded base, each named in the Phase 3 documents).

## Regression

Four gates baselined by plan 04-01 were rerun with the baseline command lines (temporary HOME and USERPROFILE; the orcax gate with the worktree and base variables). Exit code and final counter line were compared against the baseline files; durations ignored.

REGRESSION test_ceps_full_cycle baseline_exit=1 final_exit=1 counter_same=yes
REGRESSION test_ceps_closed_loop baseline_exit=0 final_exit=0 counter_same=yes
REGRESSION test_human_first_value baseline_exit=1 final_exit=1 counter_same=yes
REGRESSION test_orcax_reference_slice baseline_exit=0 final_exit=0 counter_same=yes
LIVENESS new_lines=0

Counters compared: CYCLE_PASS=false with the same two failing ids (V-FULL-7, V-FULL-8, both caused by the test runner package being absent on this host and present in the baseline too); CEPS_PASS=10/10; HF_PASS=70/71 (same one leg, V-HF-LIVENESS-NEW-MODULES, standing liveness debt, present in the baseline); OXRS_PASS=17/17 FAIL=0 UNKNOWN=0. The three non-green results pre-date this phase and are unchanged.
