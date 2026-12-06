# Phase 5 Evidence: distillation and reconciliation

Ids, shas, counts and enumerated verdicts only. The gate is `tools/test_hfpe_distillation.py`, run in final mode (`HFPE_DIST_FINAL=1`) over the committed phase. The machine lines below (CARRIED-*, PILOT, REGRESSION, LIVENESS, OWNER-*, NOT-DONE, DISTILLATION, DISPOSITIONS, RECOMMEND, FRESH-*) are parsed by the gate in final mode; the facts they state are compared with what the same run derives from the epic table, the candidate table and the verdicts of its own fresh legs.

## Scope of the claim

Everything here is observed at the repository level and at the recall-module and script level over committed content. Nothing in this file states what any session loads at its prompt. The independent fresh-agent run does not exist, so that half of the discoverability question is UNKNOWN and is recorded as such.

## Gates

| Plan | Gate counter line before | Gate counter line after | Exit after |
|------|--------------------------|-------------------------|------------|
| 05-01 | none (gate created) | DIST_PASS=5/6 FAIL=1 UNKNOWN=0 then DIST_PASS=16/17 FAIL=1 UNKNOWN=0 (dispositions section absent, red by design) | 1 |
| 05-02 | DIST_PASS=16/17 FAIL=1 UNKNOWN=0 | DIST_PASS=30/31 FAIL=1 UNKNOWN=0 (entries absent: 21/24 FAIL=3 before the append) | 1 |
| 05-03 | DIST_PASS=30/31 FAIL=1 UNKNOWN=0 | DIST_PASS=50/50 FAIL=0 UNKNOWN=0 | 0 |
| 05-04 | DIST_PASS=50/50 FAIL=0 UNKNOWN=0 | DIST_PASS=64/65 FAIL=0 UNKNOWN=1 | 2 |
| 05-05, normal mode, evidence absent | DIST_PASS=64/65 FAIL=0 UNKNOWN=1 | DIST_PASS=77/78 FAIL=0 UNKNOWN=1 (evidence legs read NOT-YET) | 2 |
| 05-05, final mode, evidence absent | - | DIST_PASS=72/78 FAIL=5 UNKNOWN=1 (four evidence legs and the chain leg FAIL because this file did not exist yet) | 1 |
| 05-05, final mode, this file committed | - | DIST_PASS=77/78 FAIL=0 UNKNOWN=1 | 2 |

The only non-green result at phase close is exit 2 with exactly one UNKNOWN leg, V-DIST-FRESH-INDEP.

## Mutants and corruptions

Forty planted corruptions, each applied to an in-memory or temporary copy and each observed turning the named leg red for the planted reason (a red for another reason counts as WEAK, not caught). Real files were never edited.

By plan: 05-01 seven (DF1 DF2 DF3 UK1 UK2 UK3 UK4), 05-02 six (M1 M2 M3 M4 M5 M6), 05-03 eleven (H1 H2 H3 H4 H5 H6 I1 I2 I3 I4 P1), 05-04 eight (F1 F2 F3 F4 F5 F6 F7 F8), 05-05 eight (X1 X2 X3 X4 X5 X6 X7 X8).

- X1 RED observed gate=V-DIST-DIFF-FENCE (a path under .claude)
- X2 RED observed gate=V-DIST-DIFF-FENCE (STATE.md changed by an executor commit)
- X3 RED observed gate=V-DIST-DIFF-FENCE (a path under tools other than the gate)
- X4 RED observed gate=V-DIST-EVIDENCE-REGRESSION (one counter_same=no)
- X5 RED observed gate=V-DIST-EVIDENCE-CARRIED (one deferred name dropped)
- X6 RED observed gate=V-DIST-EVIDENCE-OWNER (an owner command without an expects note)
- X7 RED observed gate=V-DIST-EVIDENCE-FACTS (a dispositions count changed)
- X8 RED observed gate=V-DIST-EVIDENCE-FACTS (the recommended item changed)

## Carried by name

The eleven DEFERRED rows of Phase 3, the rows that stay UNKNOWN, the receipt verdict and the blocked pilot, as recorded in section 6.1 of the epic file and in the Phase 3 dispositions. No row was converted. The OX-HF-10 real leg is recorded as it stands in the epic (PARTIAL, reason NO_LIVE_PRODUCER); it is listed here under its enumerated reason.

CARRIED-DEFERRED OX-HF-05 reason=NEEDS_RESULT_SURFACE_UI
CARRIED-DEFERRED OX-HF-06 reason=PREEMPTION_RULE
CARRIED-DEFERRED OX-HF-07 reason=NEEDS_LIVE_PRODUCER
CARRIED-DEFERRED OX-HF-11 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-12 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-13 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-14 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-15 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-16 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-17 reason=PRIORITY_P1_P2
CARRIED-DEFERRED OX-HF-18 reason=PRIORITY_P1_P2
CARRIED-UNKNOWN OX-HF-04 reason=NEEDS_REAL_DEVICE
CARRIED-UNKNOWN OX-HF-08 reason=NEEDS_REAL_DEVICE
CARRIED-UNKNOWN OX-HF-10-real-leg reason=NO_LIVE_PRODUCER
CARRIED-VERDICT NO_PRODUCER
PILOT P5 HF-20 BLOCKED reason=Owner has not named a product

## Distillation

Ten entries were appended once to the universal ledger after a recorded duplicate probe of twelve candidates (record: `05-DISTILLATION.md`). ADDED by class: HR HR-ACTIVITY-IS-NOT-VALUE-001; PR PR-APPLICABILITY-BY-ACTUAL-SURFACE-001, PR-CANDIDATE-OBLIGATION-INERT-UNTIL-PROMOTION-001, PR-RUN-ALL-PHASE-GATES-TOGETHER-AT-CLOSE-001, PR-VERIFY-COMMANDS-STAY-INSIDE-THE-WORKTREE-001, PR-PUBLIC-REPO-DOWNSTREAM-EVIDENCE-IDS-ONLY-001; T T-REFUSAL-AT-ONE-WRITE-PATH-IS-ADVISORY-001, T-SURVIVING-MUTANT-IS-A-GATE-GAP-001, T-GATE-ON-A-SHARED-FILE-STAT-IS-FLAKY-001, T-ONE-LINE-BULLET-IS-NOT-A-RETRIEVABLE-LESSON-001.

NOT_PROMOTED (2): C05 PR-PROBE-FOR-A-LIVE-PRODUCER-BEFORE-A-CONSUMER-001 duplicate_of=T-PRODUCERLESS-FIELD-001; C12 HR-UNOBSERVABLE-IS-UNKNOWN-NOT-PASS-001 duplicate_of=P-DONE-GATE-FIVE-STATES-001.

DISTILLATION added=10 HR=1 PR=5 T=4 not_promoted=2

## Dispositions

Epic status is NOT COMPLETE. Counts are derived row by row from section 6 of the epic file (HF-01 and HF-02 ACCEPTED; HF-03, HF-04, HF-10, HF-11, HF-18, HF-19, HF-22, HF-23, HF-25 PARTIAL; HF-20 and HF-24 BLOCKED; twelve OPEN rows each with a reason). The Backlog Autopilot prioritizer, run over those dispositions, recommends HF-03 (the one actionable P0).

DISPOSITIONS ACCEPTED=2 PARTIAL=9 OPEN=12 BLOCKED=2 NOT_APPLICABLE=0 UNKNOWN=0
RECOMMEND HF-03

## Fresh-agent discoverability test

Scripted half (legs run in a child process whose working directory is an export of committed content, with an empty home): V-DIST-HANDOFF, V-DIST-FRESH-EXPORT, V-DIST-FRESH-SELECT (7 of 7 positives selected, 8 of 8 negatives abstain), V-DIST-FRESH-RECALL (21 of 21 paraphrases reach their entry by token-exact title, 3 non-matching queries return no added id), V-DIST-FRESH-BACKLOG (child recommendation HF-01 with nothing done and HF-03 with the dispositions, equal to the in-process result), V-DIST-FRESH-CHAIN (pointer chain resolves, including this file in final mode). All six read OK in the final-mode run.

Independent half: no independent run is recorded and no result file was created by this plan. The leg stays UNKNOWN (reason NO_RESULT_RECORD) and never turns a missing run into a pass. Owner step to supply one: have an independent agent or the Owner run the prompt in `05-FRESH-AGENT-BRIEF.md` in a fresh session, record the result in `05-FRESH-AGENT-RESULT.md` in this directory in the format the brief defines, then rerun the gate in final mode; the leg checks structure and the prompt hash only and cannot prove independence.

FRESH-SCRIPTED OK legs=6
FRESH-INDEP UNKNOWN reason=no independent run recorded

## Regression

Six gates and the liveness scan were rerun at the end of the phase with the baseline command lines (fresh temporary HOME and USERPROFILE per gate; the last two gates with the downstream worktree and base variables) and compared with the baselines by exit code and final counter line; durations ignored. The baseline files of plan 05-01 were not present in the job scratch area when this plan ran, so the baselines were rebuilt on this host by running the same command lines at the recorded phase base commit in a throwaway local clone checked out there (the rebuilt exit codes and counter lines equal the ones recorded in `05-01-SUMMARY.md` line by line, and the liveness summary line equals the recorded one: 550 modules, 328 reachable, 222 orphan, 0 unknown, 68 gate offenders).

REGRESSION test_ceps_full_cycle baseline_exit=1 final_exit=1 counter_same=yes
REGRESSION test_ceps_closed_loop baseline_exit=0 final_exit=0 counter_same=yes
REGRESSION test_human_first_value baseline_exit=1 final_exit=1 counter_same=yes
REGRESSION test_tower_hf_candidate baseline_exit=0 final_exit=0 counter_same=yes
REGRESSION test_orcax_reference_slice baseline_exit=0 final_exit=0 counter_same=yes
REGRESSION test_hfpe_flywheel baseline_exit=0 final_exit=0 counter_same=yes
LIVENESS new_lines=0

Counters compared: CYCLE_PASS=false with the same two failing ids (V-FULL-7, V-FULL-8); CEPS_PASS=10/10; HF_PASS=70/71 (the same one leg, V-HF-LIVENESS-NEW-MODULES, standing liveness debt: 68 gate offenders against a limit of 59); TCAND_PASS=61/61; OXRS_PASS=17/17 FAIL=0 UNKNOWN=0; FLY_PASS=37/37 FAIL=0 UNKNOWN=0. The liveness scan exits 1 as it did at the base, with an output identical line by line. The non-green results (the cycle gate, the 70 of 71 gate and the liveness scan) pre-date the phase, are unchanged and were not repaired here. A note on the cycle gate: its two failing legs report that the test runner package cannot be imported by the interpreter it starts; observed here, the package imports under the real home and not under the temporary home that the hermetic baseline uses, so the cause is the temporary home, not an absent package; the result is the same in the baseline and at the end.

## Diff fence

The gate compares each commit from the phase base (`PHASE5_BASE` line of `05-01-SUMMARY.md`) to HEAD with the allowed set: the gate file, the universal ledger, the epic file, the handoff, the spec, and files under this phase directory. Nothing under .claude and no project instructions file changed. STATE.md and ROADMAP.md changed only in three orchestrator bookkeeping commits (subjects beginning `docs(05): `), none by an executor commit; a commit that is not an orchestrator bookkeeping commit and touches either file is FAIL (mutant X2). The leg is OK in the final-mode run.

## Owner commands

Each global store is an Owner decision and none was written by any plan of this phase (D-01, D-02, D-06). One line per Owner action, each with a writes and an expects note. The Phase 4 bus, recall and fd07 lines stay in `04-EVIDENCE.md` and are referenced by tag, not copied. The two issue commands are copied from `05-ISSUE-COMMENTS.md` without alteration (the gate compares them). The recall line carries one query per ADDED entry (the first recorded paraphrase of each, shell-quoted by the gate's own builder from the candidate table) after one refresh; a refresh covers the whole ledger.

Flags confirmed from each command's own usage or help output, run under a fresh temporary home (0 files written in each run):

FLAGS-CONFIRMED recall.py yes (--refresh --query --stats; the module prints its usage text when given no arguments)
FLAGS-CONFIRMED bug_to_hardrule.py yes (--scan --propose --retroactive --install PROPOSED-ID --list; the install step reads the newest proposals file written by the propose step, so the PROPOSED id is known only after that step; the install step regenerates the inline hard-rule block of the project instructions and is an Owner action under HR-001, not run here)
FLAGS-CONFIRMED gh no (UNVERIFIED: the client is not installed on this host; the flags are taken from the comments file as recorded by plan 05-03)

OWNER-CMD recall cd /home/kobii/missions/hfpe; python3 -B modules/gsd_x/recall.py --refresh; python3 -B modules/gsd_x/recall.py --query 'the dashboard counts button clicks and installs as proof users got what they came for, how do we know a person really received the result'; python3 -B modules/gsd_x/recall.py --query 'should this guideline apply to a command line tool or a background worker that has no screen a person looks at'; python3 -B modules/gsd_x/recall.py --query 'a proposed rule was stored in the baseline but nothing should block on it until someone records approving it'; python3 -B modules/gsd_x/recall.py --query 'the checked save function refuses to weaken the entry, but another function writes the same file directly so the protection is only a warning'; python3 -B modules/gsd_x/recall.py --query 'a deliberately planted defect did not turn the test suite red, should we delete that defect from the drill'; python3 -B modules/gsd_x/recall.py --query 'a test compares the size and modification time of a log file before and after and fails randomly when other sessions append to it'; python3 -B modules/gsd_x/recall.py --query 'I appended a single bullet under the neighbouring section and the search never returns it for the lesson'; python3 -B modules/gsd_x/recall.py --query 'at the end of the milestone run every earlier test suite again and compare exit codes and the final counter line with what we saved at the start'; python3 -B modules/gsd_x/recall.py --query 'the plan'"'"'s verification commands change directory into the shared checkout so they test the wrong tree instead of the isolated copy'; python3 -B modules/gsd_x/recall.py --query 'this repository is public and the downstream product is private, what may we record about the private work in our evidence file'  # writes: the recall index database of the checkout it is run from, under the home state tree; expects: the refresh prints a JSON line, then each query lists a ledger hit whose title begins with the id of the entry it describes
OWNER-CMD hr-seal cd /home/kobii/missions/hfpe; python3 -B tools/bug_to_hardrule.py --propose; ls -t vault/hard_rules/proposals_*.md | head -1  # writes: one proposals file under vault/hard_rules of the checkout it is run from; the install step the Owner runs afterwards regenerates the inline hard-rule block of the project instructions and the archive; expects: a proposals file path is printed; the Owner reads it, picks the block for the added hard-rule entry if present, then runs the install step with that block id (known only after the propose step)
OWNER-CMD issue-26 gh issue comment 26 --repo <OWNER/REPO> --body-file .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-26-COMMENT.md  # writes: one new comment on issue 26 of the named repository on the hosting service; expects: the command prints the address of the new comment and the issue stays in the state it was in
OWNER-CMD issue-15 gh issue comment 15 --repo <OWNER/REPO> --body-file .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-15-COMMENT.md  # writes: one new comment on issue 15 of the named repository on the hosting service; expects: the command prints the address of the new comment and the issue stays in the state it was in
OWNER-ACTION hook-register register the recall prompt hook and the publish hook in the hooks section of the home settings file, the same two registrations that the Phase 4 evidence leaves open  # writes: the hooks section of the home settings file (Owner only, under HR-001); expects: the prompt hook runs the recall block and the stop hook runs the publish step on the next session

## Read-only facts observed

OBSERVED recall_usage_lists_refresh_query_stats=yes
OBSERVED bug_to_hardrule_help_lists_propose_and_install=yes
OBSERVED gh_client_on_path=no
OBSERVED test_runner_importable_under_real_home=yes
OBSERVED test_runner_importable_under_temporary_home=no
OBSERVED files_written_by_help_runs=0
OBSERVED fast_forward_from_phase2_exec_head=yes
OBSERVED tree_clean_after_regression_run=yes

## Not done

NOT-DONE key=push no branch was pushed
NOT-DONE key=merge no merge to main was made
NOT-DONE key=issue-post no comment was posted on issue 26 or issue 15
NOT-DONE key=issue-close no issue was closed, edited or labelled, and none may be closed on this evidence
NOT-DONE key=bus the Phase 4 bus publish was not run (Owner command in `04-EVIDENCE.md`)
NOT-DONE key=recall the shared recall refresh and the queries were not run (Owner command above)
NOT-DONE key=fd07 the Phase 4 FD-07 run and promotion were not run (Owner command in `04-EVIDENCE.md`)
NOT-DONE key=hr-seal the hard-rule seal for the added HR entry was not run and CLAUDE.md was not regenerated (Owner command above)
NOT-DONE key=issue-26 the issue 26 comment command was not run (Owner command above)
NOT-DONE key=issue-15 the issue 15 comment command was not run (Owner command above; confirm what issue 15 asks for first)
NOT-DONE key=hook-register the recall prompt hook and the publish hook were not registered in the home settings (Owner action above)
NOT-DONE key=device-run no real-device run was made for OX-HF-04 and OX-HF-08, which stay UNKNOWN
NOT-DONE key=producer no live producer was added, so the receipt verdict stays NO_PRODUCER
NOT-DONE key=fresh-agent no independent fresh-agent run was made or recorded, so V-DIST-FRESH-INDEP stays UNKNOWN
NOT-DONE key=pilot the second-family pilot HF-20 was not started; P5 stays BLOCKED until the Owner names a product
NOT-DONE key=claude-home-edit nothing was written under the home state tree except scratch files outside the repository

MERGE-NOTE tail conflicts on the universal ledger and on the epic file are expected at merge (other branches append at the same tails) and are mechanical: keep both sides, then rerun `tools/test_hfpe_distillation.py` and `tools/test_hfpe_flywheel.py`.
