---
phase: 03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre
plan: 03
subsystem: downstream-adopter-verified-value-event
tags: [hfpe, value-receipt, mutant-proof, ox-hf-02, ox-hf-09, ox-hf-10]
requires: [03-02]
provides:
  - pure receipt-to-event builder with a closed rule set that mirrors the CPP receipt rules and is stricter only
  - strict main-owned event that the renderer cannot send
  - every disableable rule proved by a planted mutant observed red
  - producer status stated as a tested fact (no live producer)
affects: [03-04]
requirements: [ORCA-HFPE-001, OX-HF-02, OX-HF-09, OX-HF-10]
status: complete
commits: 1
plan_head_before: 775d6872dcac07f3659a45137758a74f52ad300f
actuals:
  tokens: 12000
  tasks: 3
  commits: 1
---

# Phase 3 Plan 03: verified-value event (OX-HF-02 core, OX-HF-09 part 2, OX-HF-10 mutant half) Summary

A pure builder now turns a server-sourced, live, fresh, unique, host-bound receipt with two measured instants into a strict two-field value event, and refuses everything else with closed rule ids only. The event is main-owned, so the renderer path drops it. Each disableable rule has a planted mutant that turned its own case red. The receipt verdict is NO_PRODUCER, so only the builder and the refusals ship and the repository states plainly, in a test and a status document, that there is no live producer. Only ids, shas, counts and verdicts are recorded here; the detail is in the Plan 03-03 section of the private evidence file.

ORCAX_BASE: f3a86b168 (the last 03-02 commit; this plan's three commits descend from it)
ORCAX_COMMITS: b267b3eaa (task 1), 10b7e3790 (task 2), 7c02c4056 (task 3)
Downstream commits on the reference branch for this plan: 3 (measured with rev-list from the base). CPP commits for this plan: 1 (this summary, measured from the recorded plan head).
Files changed downstream: 12 (1039 insertions, 1 deletion). New files: 7 (6 source and test files, 1 status document). Check rules: 20 (13 disableable, 7 not disabled by the harness because disabling them changes control flow or result shape), plus 2 non-check outcomes (unknown without authority, builder fault).

## Tasks

| Task | Type | Result |
|------|------|--------|
| 1 | tracer | one valid receipt flows to a registered strict event; the real validator accepts it; the renderer IPC path drops it; red run observed first (missing module, missing registration); 3 test files, 86 tests passed; typecheck rc=0 |
| 2 | auto | full refusal set, shared case table (28 cases, 13 solo rule cases) and mutant harness; red run against the tracer builder observed first; 2 test files, 54 tests passed; typecheck rc=0; builder 261 lines, 0 runtime imports |
| 3 | auto | no-live-producer test with station control and two in-test mutants; status document; validator refusal cases; 4 registry and main-owned mutants observed red; 5 test files, 142 tests passed; evidence section written |

## Mutants

Rule mutants: 13 of 13 RED observed. Each one disabled a single rule by a unique-anchor text edit, then required: the mapped case red, the violating receipt accepted when its rule is disabled, and every other rule's mapped case still refused. A control run of the unmutated source through the same transpile and evaluate path passed the whole battery. The mutant test was run twice and the log lines were identical as a set. A census test pins that every mapped rule occurs once as a check call and that no check id is unaccounted for.

Registry and main-owned mutants (planted one at a time, restored by checking out the single file or removing the planted file):

S1: RED observed (removing the event from the main-owned set)
S2: RED observed (removing the strict marker from the schema)
S3: RED observed (removing the registry entry; tests and typecheck both red)
S4: RED observed (planting a file that imports the builder)

Count RED observed: 4 of 4. A mutant staying green would have blocked the commit; none did.

## Producer state

PRODUCER_STATE: NO_LIVE_PRODUCER
RECEIPT_VERDICT: NO_PRODUCER
Failing criteria carried from the 03-01 verdict: C5, C6 (C1 to C4 pass). Nothing emits the event and nothing outside four allowed files imports the builder; a walker test fails if that changes without the test and the status document changing together.

## Stricter-only differences from the CPP verifier

Count: 7. They are recorded by name in the private evidence file for plan 03-04, which relies on the downstream builder never accepting what the CPP verifier refuses.

## Gates against the 03-01 baseline

Gates no worse than baseline: 5 of 5 re-measured (plan test files PASS, typecheck PASS rc=0, oxlint on changed files PASS rc=0, max-lines ratchet PASS rc=0, ci-gate-coverage PASS rc=0). The baseline red item re-measured here, tracked-secrets, fails with the same two lines as at baseline and was not touched. Manifest and lockfile diff: empty. No file in the renderer tree mentions the event. Tracked source tree clean after the last mutant restore.

## Deviations from Plan

None to plan scope. Notes:

- The battery file is a non-test source file that imports the builder for types only. The walker treats type-only imports as allowed, so the allowed list stays at the four files the plan names.
- One battery case was first written with a snake_case event name that the lexical activity guard (underscore counts as a word character, as in the CPP guard) does not match; the case was corrected to space-separated words, the guard was left as specified. The limit is recorded in the private evidence file.
- A first typecheck rejected a module-relative URL in the mutant test; the source path is now read relative to the repository root.
- Harness notes: the file-edit tools are rejected in the downstream worktree, so edits were applied with scripted exact-match replacements and new files copied in; the pre-commit hook is not installed there, so the lint-staged equivalents were run by hand before each commit.

## Known Stubs

None.

## Threat Flags

None.

## Self-Check: PASSED

Three downstream commits and their subjects verified with `git log`; rule mutant log holds 13 RED lines and registry log holds 4; five-file suite green; downstream tree clean; CPP tree clean before this file.
