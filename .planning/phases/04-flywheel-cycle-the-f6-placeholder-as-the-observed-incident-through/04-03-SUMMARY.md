---
phase: 04-flywheel-cycle-the-f6-placeholder-as-the-observed-incident-through
plan: 03
subsystem: flywheel
tags: [recall, mutants, title-assertion, privacy-scan, claim-scope, link-to-fix]
requires: [04-01, 04-02]
provides:
  - tools/test_hfpe_flywheel.py extended to 37 legs (negative arm, copy control, three ledger mutants with controls, link to the fix and regression commits, privacy and claim-scope scans, summary presence, clone read-only check)
affects: [04-04]
key-files:
  created: []
  modified: [tools/test_hfpe_flywheel.py]
decisions:
  - "The recall leg title assertion is token-exact (id then whitespace or end); a bare prefix match is kept only as an evidence field of mutant M3"
  - "The mutant legs derive their baseline terms live from the real ledger run; the saved baseline file is an evidence aid written only when HFPE_FLY_BASELINE_OUT is set"
status: complete
commits: 3
plan_head_before: 78033e684256837345367ccf43fc0e8850170bde
actuals:
  tokens: 9243
  tasks: 3
  commits: 3
---

# Phase 4 Plan 03: Retrievability hardening, link to the fix, published-text scans Summary

The retrievability of the new ledger entry is now shown to depend on its title and on its retrieval terms by three planted mutants of the ledger, each observed red, and by a neighbour discrimination; the lesson is tied to three downstream commits that exist, and every text this phase publishes is scanned for privacy and for overclaiming. Retrievability is claimed at the recall-module level from a fresh query.

## Commits (task commits, in order)

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 552e19560 | test(04-03): add the recall negative arm, copy control and mutant M1 |
| 2 | 1409c75cf | test(04-03): add the scrub and rename mutants of the ledger |
| 3 | 71da6db00 | test(04-03): link the learning to its fix and regression and scan the published text |

`commits: 3` is the measured count of task commits (`git rev-list --count 78033e684..HEAD` after task 3). This summary is committed afterwards in a docs commit.

## Gate counters

| After | Counter line | Exit |
|-------|--------------|------|
| Before this plan (plan 04-02 end) | FLY_PASS=17/17 FAIL=0 UNKNOWN=0 | 0 |
| Task 1 | FLY_PASS=22/22 FAIL=0 UNKNOWN=0 | 0 |
| Task 2 | FLY_PASS=26/26 FAIL=0 UNKNOWN=0 | 0 |
| Task 3, downstream environment | FLY_PASS=37/37 FAIL=0 UNKNOWN=0 | 0 |

The verdicts of the existing recall leg on the real ledger were unchanged by the refactor: 4 of 4 paraphrases reach the entry (no ledger hit 0, other title 0) before and after.

## Negative arm and near miss

- V-FLY-RECALL-NEG OK: 2 unrelated queries, entry leaks 0, unrelated ledger hits 0. The near-miss query returned the neighbour entry T-PRODUCERLESS-FIELD-001 on the first baseline run (the query text was not edited), and did not return the entry. Control: a planted hit list carrying the entry id was flagged (1), a clean list was not (0).
- V-FLY-COPY-CONTROL OK: a byte-identical override copy of the ledger gives 4 of 4, all hits come from the copy path only, so the override mechanism alone does not turn a leg red.
- V-FLY-TITLE-CONTROL OK: the token-exact matcher accepts 2 of 2 real shapes and refuses 4 of 4 near shapes (suffixed id, prefixed id, id followed by a digit, empty).

## Mutants (all RED observed, each on a temporary copy, real ledger untouched)

| Id | Mutation | Result | Paraphrases missed | Evidence |
|----|----------|--------|--------------------|----------|
| M1 | entry block cut out (20 lines) | RED observed gate=V-FLY-RECALL-POS | 4 of 4 | no ledger hit 0, other title 4 |
| M2 | every baseline-matched term word scrubbed inside the block, id token kept (26 replacements) | RED observed gate=V-FLY-RECALL-POS | 4 of 4 | no ledger hit 0, other title 4 |
| M3 | id renamed by a suffix, body kept | RED observed gate=V-FLY-RECALL-POS | 4 of 4 | presence_only=pass, prefix_only=pass |

For M1 and M2 the ledger hit that remains is another real entry, so the red cause is the lost retrieval and nothing else. For M3 a presence-only assertion and a bare prefix assertion would both have stayed green on the same hits; only the token-exact title assertion turns red. The presence-only and prefix-only functions stay in the gate as evidence of why the title assertion exists.

Controls: V-FLY-CUT-CONTROL OK (shorter, neighbour kept, id gone, one heading fewer, refuses input without the entry). V-FLY-SCRUB-CONTROL OK (26 replacements, heading keeps the id, other entries byte-identical, 0 term words left outside the id tokens, refuses input without the entry). V-FLY-RENAME-CONTROL OK (1 changed line, only the heading, renamed id not located by the exact locator, body marker occurs once, baseline presence 4 of 4). The scrubber rule did not need widening.

The three lines are logged in `/tmp/hfpe-04-mutants/04-03.log` (copy under the job temp directory); the baseline matched-term file is `/tmp/hfpe-04-mutants/baseline-matched.json` (ids and term words only, not committed).

## Link to the fix and regression

V-FLY-LINK OK: 3 shas resolved in the read-only clone, each an ancestor of the recorded head and a strict descendant of the recorded base, each named in the Phase 3 documents. Type words only: d1c7a1ee9=fix, cd0b17ab5=fix, f3a86b168=test. The Phase 3 documents name the same shas as the plan, so no constant was corrected. Controls: planted bad sha FAIL, sha removed from the document text FAIL, head set to base FAIL. V-FLY-CLONE-READONLY OK: clone head and status unchanged across the run.

## Published-text scans

Texts scanned: the ledger entry, the CEPS row cause and rule, the 04-0N summaries present, the evidence file when present (4 texts at the time of the run; the verbatim scan also covers the gate source, 5 texts).

| Gate | Result |
|------|--------|
| V-FLY-NOPRIVATE-PATHS | OK, none carries a downstream path pattern |
| V-FLY-NOPRIVATE-NAMES | OK, 2 real names and 22 changed-file names scanned, none found; 3 names already public in the spec are allowed by a rule derived from the spec text at run time |
| V-FLY-NOVERBATIM | OK, 451 qualifying added lines, no overlap |
| V-FLY-CLAIM-SCOPE | OK, 5 phrases, none found |
| V-FLY-SUMMARIES | OK in default mode (04-01 and 04-02 summaries present) |

Each has a planted-positive control and a clean control (V-FLY-NOPRIVATE-CONTROL-PATHS, V-FLY-NOPRIVATE-CONTROL-NAMES, V-FLY-NOVERBATIM-CONTROL, V-FLY-CLAIM-SCOPE-CONTROL, and the in-leg controls of V-FLY-SUMMARIES). The scan functions scan_private, scan_verbatim, the downstream git helper, downstream_names, qualifying_lines and phase_dir were imported from tools/test_orcax_reference_slice.py as a module (guarded by a main check, no import-time side effect beyond its own imports); nothing was copied.

## Runs of Task 3

| Run | Exit | UNKNOWN ids | FAIL ids | Counter |
|-----|------|-------------|----------|---------|
| downstream environment (worktree and base supplied) | 0 | none | none | 37/37 |
| worktree variable removed | 2 | V-FLY-LINK, V-FLY-NOPRIVATE-NAMES, V-FLY-NOVERBATIM, V-FLY-CLONE-READONLY | none | 33/37 UNKNOWN=4 |
| HFPE_FLY_FINAL=1 with the environment | 1 | none | V-FLY-SUMMARIES (requires the 04-03 summary, the 04-04 summary and the evidence file, not yet written) | 36/37 FAIL=1 |

UNKNOWN is observed reachable with exit 2, and the final-mode summary leg is observed red; plan 04-04 turns it green.

## Baseline comparison (temporary HOME)

The recall, scan and mutant legs run under the tripwire home. V-FLY-HOME-CLEAN OK (0 files outside the allowed set) and V-FLY-HERMETIC OK (git status lines before 1 after 1, changed 0, the one line being the gate file under edit) in every run.

## Deviations from Plan

- [Process] The recall leg title assertion was made token-exact (the id followed by whitespace or the end) at the owner's instruction, so a suffix rename cannot pass a substring or prefix match. The leg's verdicts on the real ledger are unchanged. `build_sources` now raises when an override replaces other than exactly one source, so a mutant can never run against the real bytes.
- [Process] The mutant legs derive their baseline terms by a live run over the real ledger instead of reading the saved file, so the committed gate has no hidden dependency on a temporary file; the saved file is written only when HFPE_FLY_BASELINE_OUT is set (it was, for Task 1). The scrubber leg is UNKNOWN when the live baseline is not derivable.
- [Process] Temporary files (commit messages, logs) are under the job temp directory; the mutant log and the baseline file are also under `/tmp/hfpe-04-mutants/` as the plan names.
- [Process] The git-directory ledger for the plan head could not be written through the file tool, so `plan_head_before` is the head recorded after the fast-forward merge (78033e684); `commits` is measured from it.
- [Process] The gate and the summary are committed separately (the summary in a docs commit after the Task 3 commit, as in plans 04-01 and 04-02); the Task 3 subject check therefore applies to the commit before the docs commit.
- No Rule 1-4 deviations. No auth gates. No checkpoints. No open UNKNOWN in the environment run.

## Known Stubs

None.

## Threat Flags

None.
