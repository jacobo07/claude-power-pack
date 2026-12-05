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

## Owner commands per global store

Three global stores were deliberately not written by any plan of this phase (D-01, D-06): the findings bus, the shared recall index and the FD-07 deposit and candidate queue. Each has exactly one Owner command below, generated from the gate's own constants by reading the literals `BUS_TOPIC`, `BUS_CLAIM`, `BUS_EVIDENCE`, `ENTRY_ID` and the first of `PARAPHRASES` out of `tools/test_hfpe_flywheel.py` with the ast module (nothing retyped), with shell quoting that survives copy and paste. The repository argument is the main checkout path, derived as the parent of the git common directory (`/home/kobii/missions/hfpe`); the bus is keyed by that string. The commands were not run against the real home. Instead each was exercised against a temporary home from the branch worktree (bus: 1 line published and read back; recall: refresh over 193 files and 2882 chunks, first ledger hit title begins with the entry id; FD-07 classification, fingerprint selection and promote against a temporary state directory: 1 deposit with destination hard_rule, a 16 character fingerprint selected, an empty listing selecting nothing, promote ok).

Flags confirmed from each command's own help output, run under a fresh temporary home (0 files written):

FLAGS-CONFIRMED pm_03_bus.py yes (--repo --publish --topic --claim --evidence --sid --query)
FLAGS-CONFIRMED recall.py yes (--refresh --query; the module parses argv by hand and prints its usage text, which lists both)
FLAGS-CONFIRMED fd_07_flywheel.py yes (takes zero flags: a Stop-hook entry reading JSON with cwd and session_id on stdin; it is inert unless PP_FRONTIER_SESSION=1)
FLAGS-CONFIRMED ukdl_queue.py yes (--repo --pending --promote --rule-id)

Run the lines in order bus, recall, fd07 after the merge to main, from the main checkout (before the merge the ledger entry exists only on the branch, so run recall from the branch checkout instead).

OWNER-CMD bus cd /home/kobii/missions/hfpe; python3 -B modules/parallel_mesh/pm_03_bus.py --repo /home/kobii/missions/hfpe --publish --topic measured-field-constant --claim 'A measured field must not be filled with one literal by every emitter: a type-only schema accepts the constant, so count distinct values per field over real rows and refuse the bare constant.' --evidence vault/knowledge_base/ukdl-universal.md --sid hfpe-phase4; python3 -B modules/parallel_mesh/pm_03_bus.py --repo /home/kobii/missions/hfpe --query --topic measured-field-constant  # writes: the findings bus file for this repository under the home state tree (parallel_mesh); expects: one published line, then the query lists one finding whose claim starts with the published text
OWNER-CMD recall cd /home/kobii/missions/hfpe; python3 -B modules/gsd_x/recall.py --refresh; python3 -B modules/gsd_x/recall.py --query 'why does my analytics column show the same value on every row even though the schema validates'  # writes: the recall index database of the checkout it is run from, under the home state tree (recall or recall-worktrees); run it after the merge, from the checkout that holds the ledger entry; expects: the refresh prints a JSON line, then the first ledger hit title begins with T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001
OWNER-CMD fd07 cd /home/kobii/missions/hfpe; printf %s '{"cwd": "/home/kobii/missions/hfpe", "session_id": "hfpe-phase4"}' | PP_FRONTIER_SESSION=1 python3 -B modules/fable_distillation/fd_07_flywheel.py; python3 -B modules/fable_distillation/ukdl_queue.py --repo /home/kobii/missions/hfpe --pending; FP=$(python3 -B modules/fable_distillation/ukdl_queue.py --repo /home/kobii/missions/hfpe --pending | python3 -c "import json,sys; c=[r['fingerprint'] for r in json.load(sys.stdin) if r.get('claim','').startswith('A measured field must not be filled with one literal by ever')]; print(c[0] if len(c)==1 else '')"); [ -n "$FP" ] && python3 -B modules/fable_distillation/ukdl_queue.py --repo /home/kobii/missions/hfpe --promote "$FP" --rule-id T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001  # writes: the fable distillation state directory under the home state tree (deposits, candidates, transitions) plus one telemetry signals file; expects: the Stop-hook summary line reports deposited deltas, the pending listing holds one candidate carrying the published claim, the last step prints a JSON object with ok true (RECOMMEND-AND-WAIT: the first three steps are optional context, the last step is the Owner decision to promote, and the ledger reconciliation belongs to Phase 5)

Note for the fd07 line: the Stop-hook entry also processes any other finding already on the bus for the same repository string, so the pending listing can hold more candidates than the one named; the fingerprint step selects exactly one by the claim prefix and selects nothing (so the promote step does not run) when the match is not unique.

## Read-only facts observed

OBSERVED worktree_gsd_x_cli_mentions_recall_block=no (0 occurrences in modules/gsd_x/cli.py of this branch)
OBSERVED installed_live_copy_gsd_x_cli_mentions_recall_block=yes (2 occurrences in the same file of the installed live copy)
OBSERVED pm03_publish_stop_occurrences_in_home_settings=0 (count only, no line printed)

Registering hooks in the home settings is the Owner's residual under HR-001; the recall-module claim of this phase does not depend on it. This branch does not wire the recall block at the prompt hook and no edit to that module is made here.

## Not done

NOT-DONE push of any branch
NOT-DONE merge to main
NOT-DONE closing or commenting on the tracking issues
NOT-DONE the real bus publish, the shared recall refresh and the real FD-07 run with promotion (the three Owner commands above)
NOT-DONE any edit to modules/gsd_x/cli.py
NOT-DONE registering the publish hook in the home settings

MERGE-NOTE tail conflicts on the universal ledger, the lessons file and the events ledger are expected at merge (other branches append at the same tails) and are mechanical: keep both sides, then rerun tools/test_hfpe_flywheel.py.
