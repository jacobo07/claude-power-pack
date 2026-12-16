---
phase: 09-w8-institutional-promotion-ukdl-tower-constitutive-baseline
verified: 2026-12-11T22:10:00Z
status: human_needed
score: 24/24 must-haves verified
reverified: 2026-12-11 -- cpp-gsd-long.md deployed per supervisor runtime decision (RESOLVE_BY_DEFAULT, backup kept); python tools/uaef_donegate.py exit 0, MANDATORY 27/27 PASS, FAIL=0, banner COMPLETE EXCEPT BLOCKED live API certification; gap 2 closed by faa68367f; five Owner decisions remain, none a code defect
covered_files:
  - .planning/UAEF-RESUMPTION.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-01-PLAN.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-01-SUMMARY.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-02-PLAN.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-02-SUMMARY.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-03-PLAN.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-03-SUMMARY.md
  - .planning/phases/09-w8-institutional-promotion-ukdl-tower-constitutive-baseline/09-CONTEXT.md
  - CLAUDE.md
  - modules/durable_job/store.py
  - tools/test_durable_job_adv.py
  - tools/test_uaef_donegate.py
  - tools/test_uaef_w8.py
  - tools/uaef_detector_fixtures.py
  - tools/uaef_donegate.py
  - tools/uaef_state_detector.py
  - tools/uaef_tower_promote.py
  - vault/knowledge_base/ukdl-universal.md
  - vault/plans/uaef-campaign-20261210.md
  - vault/plans/uaef-launch-findings-20261210.md
  - vault/programs/uaef/donegate-final.json
  - vault/programs/uaef/donegate-final.md
  - vault/programs/uaef/inheritance-fresh-agent.md
  - vault/tower/baselines/persistent_state/B2.json
covered_digest: "v1:sha256:88d473219faf73dc7001943d2b8677ffda1f5a521a80dc94e1b404ffea75f19c"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Packet W8 acceptance (ROADMAP SC 1, campaign plan line 126, CONTEXT done-gate, 09-03 final-gate truth): `python tools/uaef_donegate.py` exits 0 with the per-row table committed, banner `COMPLETE EXCEPT BLOCKED: live API certification`; a second plain run on the committed tree also exits 0"
    status: failed
    reason: "The gate exits 1 on this HEAD (observed by the verifier, and in both committed runs). 26 of 27 mandatory rows PASS; one mandatory row FAILS: cpp_gsd_long_routing (8/9, gate V-ROUTE-LIVE-COMMAND-IS-REPO-COMMAND). Cause is host state outside the repository: the deployed ~/.claude/commands/cpp-gsd-long.md (14.1 KB) lacks the 11-line 05-03 section 'Long commands inside a worker' that the repo copy (14.7 KB) has (verifier diffed both: exactly 11 added lines). The table is committed as it ran and the SUMMARY reports INCOMPLETE; nothing was massaged. The plan's own contingency (a non-PASS mandatory row => commit the table as it is and report INCOMPLETE) is honoured, but the plan's exit-0 bar is not met."
    artifacts:
      - path: "vault/programs/uaef/donegate-final.md"
        issue: "banner reads INCOMPLETE: mandatory rows not PASS: cpp_gsd_long_routing; exit code 1"
    missing:
      - "OWNER ACTION, not a code change (OWNER_QUEUE (e) in .planning/UAEF-RESUMPTION.md): from the repo root, Copy-Item commands/cpp-gsd-long.md \"$HOME/.claude/commands/cpp-gsd-long.md\". No plan authorizes writing ~/.claude/commands, so the verifier did not do it and a gap-closure plan must not do it either."
      - "After the deploy, re-run `python tools/uaef_donegate.py` from native PowerShell (C:\\Program Files\\Git\\cmd first on PATH, HOME/USERPROFILE set). Expected: exit 0 with the banner COMPLETE EXCEPT BLOCKED: live API certification and NOT PROVEN (UNVERIFIED) for five optional rows. Then re-verify; with the five human items below still open the status would be human_needed, not passed."
      - "Alternative the Owner may choose: accept the deviation by adding an `overrides:` entry (accepted_by must be the Owner; the verifier cannot self-accept)."
  - truth: "D0 (07 W1): a row that needs HOME/USERPROFILE is not run when both are missing or point at no directory; the row says so"
    status: partial
    reason: "Verified for the 'point at no directory' case (V-DG-10-HOME-REFUSAL-NO-PROCESS sets both to a nonexistent path). With both variables entirely UNSET (the exact condition of a background Git Bash shell that bit 09-03 and the verifier's first launch), `python tools/uaef_donegate.py --only dj_contract` dies with a traceback: scrub() calls Path.home(), which raises RuntimeError('Could not determine home directory'), so the row's refusal text is never printed. It fails closed (exit 1, no false green, no suite started) but it does not 'say so'. The unset case is not covered by any V-DG gate."
    artifacts:
      - path: "tools/uaef_donegate.py"
        issue: "scrub() line ~735 `Path.home()` unguarded; run_rows -> emit_row -> format_row -> scrub raises when HOME and USERPROFILE (and HOMEDRIVE/HOMEPATH) are all unset"
    missing:
      - "wrap Path.home() in try/except RuntimeError inside scrub() (and the same in write_table if it calls it) so the UNVERIFIED refusal row prints; add a V-DG gate that runs the engine with USERPROFILE/HOME/HOMEDRIVE/HOMEPATH removed from the child environment and asserts the row text and exit 1. Non-blocking for the campaign: it fails closed."
---

# Phase 9: W8 Institutional promotion UKDL, tower constitutive baseline with detector -- Verification Report

**Phase goal (CONTEXT / campaign plan line 126):** turn what W0-W7 proved into institutional memory (UKDL entries for F1-F3
and every new finding), write a tower constitutive baseline B<n+1> with a detector that fails a deliberately deficient
project, show a fresh agent can inherit the fabric, and close the campaign with one executable gate
`python tools/uaef_donegate.py` that exits 0 only when every mandatory row is PASS, with the per-row table committed,
plus meta-analysis and handoff.
**Verified:** 2026-12-11, HEAD `e7eb0d9fa` (uaef/v1), independent read-only verifier.
**Status:** gaps_found (one failed truth owned by the host, one partial robustness gap; everything else verified)
**Re-verification:** No (initial).

## Verdict in one paragraph

The deliverables exist, are substantive and are wired: the donegate engine (31/31 self-test), 21 UKDL entries, the
AST-based state-layer detector with both poles, B2 for persistent_state with measured evidence and a ratchet negative
control, the fresh-agent record, the ADV hardening, the handoff and a committed final table. Every number the SUMMARYs claim
was reproduced by the verifier. What the phase does NOT deliver is its own acceptance bar: the donegate exits 1, because one
mandatory row (`cpp_gsd_long_routing`) is red for a host reason (stale deployed command file). The phase reported this
honestly (outcome INCOMPLETE). It is classed `gaps_found` rather than `human_needed` because the observable acceptance
criterion is unmet; the closure is a one-command Owner action, not a plan. The campaign is "INCOMPLETE" until then, and in any
case never "fully proven": two live-provider rows are BLOCKED and five optional rows are UNVERIFIED.

## Commands run (verifier, worktree root, native git first on PATH, USERPROFILE/HOME set)

| Command | Result | Exit |
|---|---|---|
| `python tools/test_uaef_donegate.py` | 31/31 V-DG gates (25 gates, 6 mutation drills red under their mutants) | 0 |
| `python tools/test_uaef_w8.py --group ukdl` | 23/23 V-W8 | 0 |
| `python tools/test_uaef_w8.py --group detector` | 12/12 V-W8 | 0 |
| `python tools/test_uaef_w8.py --group inheritance` | 11/11 V-W8 | 0 |
| `python tools/test_uaef_w8.py --group ratchet` | 7/7 V-W8 | 0 |
| `python tools/test_durable_job_adv.py` | 45/45 V-DJ-ADV, LIVE-STORE gate: stat only, unchanged | 0 |
| `python tools/family_baseline.py verify persistent_state` | `chain: OK (generations [0, 1, 2])` | 0 |
| `python tools/uaef_donegate.py` (plain, no --out, HEAD e7eb0d9fa) | PASS=26 BLOCKED=2 UNVERIFIED=5 FAIL=1; MANDATORY 26/27; `INCOMPLETE: mandatory rows not PASS: cpp_gsd_long_routing`; only FAIL row cpp_gsd_long_routing `ROUTE_PASS=8/9` | **1** |
| `python tools/test_tower_ratchet.py` | 21/22 (`V-TRAT-REAL-CHAINS`: web_surface chain only; persistent_state not in the bad set; `git diff 5b136558b HEAD -- modules/tower` empty) | 1 |
| verifier detector run on a fresh deficient fixture (unguarded UPDATE, open(...,'w') with no fsync, os.kill(pid,0), mtime staleness, fence/fsync words only in a comment) | all four ABSENT, verdict FAIL | 1 |
| same detector on `modules/durable_job` | all four PRESENT, verdict PASS | 0 |
| same detector on a missing `--state` path | UNJUDGED | 2 |
| `git diff 5b136558b HEAD -- B0.json B1.json` (persistent_state) | empty; only B2.json is new under vault/tower/baselines | - |
| `git log --merges 5b136558b..HEAD`; `git branch -a --contains HEAD`; `git status --porcelain` | no merge commit; only `uaef/v1` holds HEAD (no remote-tracking ref); the four unrelated dirty paths only, index empty | - |
| `git cat-file -t` / `merge-base --is-ancestor` on 014283a9e, a68836237, 7d1603178, 20ff285e4 | first three: commits, NOT ancestors; 20ff285e4: ancestor | - |
| `git diff --name-status 5f1b42fa3 HEAD` excluding .planning | product code touched: only `modules/durable_job/store.py` (962035fc1, one token); everything else is tools/, vault/, CLAUDE.md | - |
| stat `~/.claude/settings.json` | 49,103 bytes, 2026-12-11 11:25:35, equal to the SUMMARY's before/after | - |
| `python tools/uaef_donegate.py --only dj_contract` with USERPROFILE/HOME/HOMEDRIVE/HOMEPATH unset | traceback in `scrub()` (Path.home), exit 1 | 1 |

The full donegate run took about 15 minutes on a host with about 3.8 GB free; the one red row is not RAM-sensitive.

## Observable truths

| # | Truth | Status | Evidence |
|---|---|---|---|
| R1 | Packet acceptance: donegate exit 0 with committed per-row table; second plain run on committed tree also 0 (ROADMAP SC, plan line 126, 09-03 final-gate truth) | FAILED (host-owned; see gaps) | Verifier run exit 1; table committed in `vault/programs/uaef/donegate-final.md` (git_head 64cfee89f, committed deaea2bd4) shows the same single FAIL row. Repo vs deployed command file: 11 added lines (the 05-03 section). SUMMARY reports INCOMPLETE and says the exit-0 bar was not met, which matches reality. |
| 1 | 09-01 tracer: one real suite through the engine prints a PASS row; a fixture printing `3/4 V-FX gates` exits 1 FAIL; a missing suite is FAIL; exit 0 with nothing parseable is FAIL | VERIFIED | V-DG gates 31/31; observed real rows (dj_contract 14/14 via `--only`) |
| 2 | Four statuses, mandatory flag, exit 0 only when every mandatory row PASS and at least one was judged; BLOCKED/UNVERIFIED never PASS; `--only` never prints COMPLETE | VERIFIED | `tools/uaef_donegate.py` exit rule; observed exit 1 with BLOCKED/UNVERIFIED rows listed and counted outside PASS; V-DG-MUT-ZERO-MANDATORY, V-DG-MUT-BLOCKED-AS-PASS red |
| 3 | Parsers for the three printed shapes; PASS needs exit 0 AND passed == total > 0 AND total >= floor | VERIFIED | `default_rows()` floors (dj_core 23 ... dj_adv 45, gsd_epoch 111, w8 23/12/7/11); every suite row in the verifier's run is at or above its floor; V-DG-MUT-NO-FLOOR, -IGNORE-EXIT, -ACCEPT-UNPARSED red |
| 4 | D0 07 W1: HOME/USERPROFILE missing or pointing nowhere => row not run, row says so | PARTIAL (gap 2) | Verified for a nonexistent directory (V-DG-10-HOME-REFUSAL-NO-PROCESS, marker file never written). Unset variables: the engine crashes in `scrub()` with a traceback, exit 1 (fails closed, never green). |
| 5 | Live-provider rows BLOCKED and non-mandatory with no credential (adapters' own detection, presence only); credential present makes them mandatory UNVERIFIED so the gate exits 1; banner rule | VERIFIED | observed rows `live_messages_async`, `live_managed_agents` BLOCKED (no ANTHROPIC_API_KEY/auth token/ant CLI on host); the credential-present branch is exercised only by the V-DG credential-pole gate, not by a real credential (none exists) |
| 6 | Optional rows never PASS: priors_live_recheck (store never opened), remote_live_gex44 (quotes record, UNVERIFIED), posix_hard_timeout, wall_guard_wired (computed from `merge-base --is-ancestor 7d1603178 HEAD`), adv_flake_41_42 | VERIFIED | observed five UNVERIFIED rows with reasons; live store only stat-ed (ADV LIVE-STORE gate PASS, size 495,616 vs 487,424 in phase 8: grown by the router hook's advice rows between runs, W12, not by a campaign process; the gate compares before/after within a run) |
| 7 | Non-suite rows: reachability (0 offenders, 571 modules, 412 reachable), instruction_lint (4 sources, 0 findings, zero sources is FAIL), reconciliation (uaef/v1, 20ff285e4 ancestor, three fixed-elsewhere present and not ancestors, no remote ref holds HEAD, no merge since fork, index empty, unrelated dirty listed not staged) | VERIFIED | observed PASS rows; the verifier independently repeated each git check (table above) |
| 8 | Every engine rule has a drill; donegate never imports the store or opens a DB (AST gate); committed table scrubbed of home paths | VERIFIED | V-DG 31/31 incl. MUT-IGNORE-EXIT, ACCEPT-UNPARSED, NO-FLOOR, BLOCKED-AS-PASS, ZERO-MANDATORY, SCRUB-OFF; the committed table shows `<home>` scrubbing and no `C:\Users` path |
| 9 | Real table on this HEAD: every existing-suite row PASS at/above floor; W8 rows turned green by 09-02/09-03 | VERIFIED (with R1 caveat) | 26 of 27 mandatory PASS, including w8_ukdl/detector/ratchet/inheritance, instruction_lint, fresh_agent_record (now requires `Scenario verdict: CORRECT`), handoff_present |
| 10 | 09-02 D1: 21 UKDL entries, one per finding (F1 fence, F2 fsync, F3 discarded, green-but-dead, identity gap, unacknowledged rollover, lost children, wrong terminal, armed-never-started, wall guard, scaffolder over-match, torn result, superseded child, global deferral, link failure, dash-led, `\Z`, mtime-only, blind instrument, 19.6-minute drain, advice-pattern) each citing an incident or measurement and an existing gate | VERIFIED | verifier read all 21 entries (`ukdl-universal.md:844-980`); V-W8-UKDL-01 (ids unique, TRIGGER/ACCION/ORIGEN/GATE present), -02 (43 gate refs, each V-ID literally in its named file), -03 (8 commits resolve), -04 (17 paths exist), -15 (coverage equals the 21-finding map) |
| 11 | D1 fixed-elsewhere: 014283a9e, a68836237, 7d1603178 cited as FIXED_ELSEWHERE with the replay-report row, never re-fixed on uaef/v1; 20ff285e4 on branch cites its own gate | VERIFIED | verifier's own `merge-base --is-ancestor` (three not ancestors, 20ff285e4 ancestor); V-W8-UKDL-19/20 (drill: dropping FIXED_ELSEWHERE or using a wrong commit is refused); the phase diff touches none of envelope/mission_remedies/watchdog; wall-guard numbers recomputed: `wall_guard(175000, 90091)` -> OK, min_wall 135137 |
| 12 | D1 format/retrieval: each entry its own `###` chunk, <= 1,100 chars, block before the DAIF section, lint clean; recall returns each entry for its own words | VERIFIED | V-W8-UKDL-01 (largest 1097/1100), -05 (placement), -23 (2,586 words, 0 boosters, 0 lint hits, planted control reports 3); V-W8-INH-01..03 hermetic recall db. Five entries carry STATUS OPEN with an OPEN sentence (F3 registration, wall guard, scaffolder, torn result, superseded child): weaknesses are named, not hidden |
| 13 | D3 pointer block in CLAUDE.md: marked, <= 1,800 chars, every named path exists | VERIFIED | block is 1,026 characters including markers (SUMMARY says 982 without markers); V-W8-INH-04..07. The "two fresh-session size gates unchanged" claim is true but weak: the SUMMARY itself says those gates read other files, not project CLAUDE.md |
| 14 | D2 detector: exit 0/1/2 semantics; campaign layer passes; deficient fixture fails all four; single-defect fixtures fail one each; comments do not count; empty/unreadable is 2 | VERIFIED | V-W8-DET group 12/12; verifier's own deficient fixture read FAIL (all four ABSENT) with the mechanism words planted in a comment; `modules/durable_job` PASS (store.py:735 `AND fence=?`, :222 `synchronous=FULL`, local.py:51 `proc_created`, remote.py:587 heartbeat); missing path -> 2. Source is AST-based (`ast.parse`, docstrings/comments excluded), not a stub |
| 15 | Detector limit stated (presence, not per-write-site coverage) in docstring and entry text; three detector drills red | VERIFIED | docstring lines 22-27; `render()` prints the limit on every run; V-W8-DET-MUT-RAW-TEXT / ABSENT-PASSES / EMPTY-PASSES red |
| 16 | 09-01 rows turn green by 09-02: w8_ukdl, w8_detector, w8_inheritance PASS with floors raised to observed totals | VERIFIED | floors 23/12/11 in `W8_FLOORS`; observed 23/23, 12/12, 11/11 |
| 17 | 09-03 D3 recorded evidence: exactly one fresh-subagent run, neutral prompt (no campaign term), provenance label, forbidden-reads, verdict, and the mechanical-versus-recorded statement | VERIFIED (n=1, SELF_REPORTED) | `inheritance-fresh-agent.md`: Provenance SELF_REPORTED, verdict CORRECT, Forbidden reads none. Internally consistent: the report's JSON `files_read` (store.py, CLAUDE.md 100-170, UKDL 835-914, tools/job.py head) contains nothing under .planning/, vault/plans/, vault/programs/uaef/, progress.md or the ADV suite; `commands_run` uses a scratch file under the temp dir (never the default store or .claude/state); `observed_refusal` StaleFence for heartbeat, progress, put_result, finish matches the quoted lines; rules_found are ids that exist in the UKDL block; the prompt names none of UAEF/campaign/wave/W8/durable_job/UKDL. "Forbidden reads: none" and "no repo change" rest on the agent's own account plus a `git status` before/after; no transcript was located. The record says so and does not oversell (n is 1; run predates B2; it saw B1). V-W8-INH-RECORD-VALID has 11 negative controls. The first-pass UNVERIFIED record is in history (f9b8353ce); the replacement is commit 7ab36e15e and the run was made once, not repeated |
| 18 | D2 baseline B2: new file via `ratchet.promote_with_evidence`; B0/B1 byte-unchanged vs fork 5b136558b; B2 = B1's 15 entries unchanged + 4 new; each new entry has an origin whose quote verifies, a check naming the detector, promoted_by; verify_chain ok [0,1,2] | VERIFIED | verifier compared parsed JSON: B2's first 15 entries equal B1's, four new ids as claimed; generation 2, parent 1, parent_sha256 present; `git diff 5b136558b HEAD` on B0/B1 empty; chain OK; evidence block present (deficient FAIL to durable_job PASS, five negative controls rc 1, positive control rc 0, reuse pointer at 7ab36e15e). `promoted_by` is a plan-approval authority, entries not individually reviewed: handoff OWNER_QUEUE (f) asks the Owner to ratify or revert; honest |
| 19 | D2 ratchet negative control: withdraw/reword/revert of a B2 entry without a record reads WITHDRAWN/REWORDED/REVERTED; with reason+authority ok; older generation edited reads TAMPERED; promote refuses bad input; two drills red | VERIFIED | `--group ratchet` 7/7 incl. V-W8-RAT-MUT-DIFF red; promote refusals (seven) per 09-03 SUMMARY and the group |
| 20 | D3 mechanical gates: persistent_state membership/classification poles; the four new entries active and retrievable by `family_baseline rule`; injected/deferred recorded as data | VERIFIED | inheritance 11/11; V-W8-INH-NEW-ENTRIES-ACTIVE-AND-RETRIEVABLE: 19 active, 7 injected, 12 deferred, all four new entries deferred (character budget), each returned by `rule` |
| 21 | D0 08-VERIFICATION carry-ins: V-DJ-ADV-09 asserts >= 2 claimers; setup asserts become RuntimeError; soak with captured output; 41/42 left UNIDENTIFIED; W11 corrected | VERIFIED | ADV diff read: `f9_contention_problem`, second start barrier, gate 09B negative control; setup asserts converted at the sites listed; ADV 45/45 on the verifier's run; the soak's one red (V-DJ-ADV-11, same-tick `created_at` tie) was reproduced deterministically, fixed in the gate with a gate that builds the tie (11B), and is NOT claimed to be the old 41/42 flake. The dj_remote flake fixed by `962035fc1` is a genuine one-token product fix (`ORDER BY at, rowid` in `acks()`); dj_remote 33/33 in the verifier's full donegate run |
| 22 | D0 hook path (05 W2) recorded, not applied; settings never written | VERIFIED | handoff OWNER_QUEUE (a) carries scrubbed before and after and the settings_merger behaviour; `settings.json` mtime/size unchanged (49,103 B, 11:25:35); no ~/.claude write in the diff |
| 23 | D5 and D6 recorded, not tuned (wall-guard wiring call site; long_sleep OWNER DECISION NEEDED) | VERIFIED | handoff Backlog (tools/gsd_mission.py `set_envelope` hunk read from `git show 7d1603178`) and OWNER DECISION NEEDED 1 (2192.429 ms vs 30 s, keep recommended); the diff since 5f1b42fa3 touches no router or threshold file |

**Score:** 22/24 truths verified (R1 failed, truth 4 partial). 0 present-but-behavior-unverified.

## Required artifacts

| Artifact | Status | Details |
|---|---|---|
| `tools/uaef_donegate.py` (911 lines) | VERIFIED | engine, parsers, rows, table writer; substantive and wired (run by the verifier) |
| `tools/test_uaef_donegate.py` | VERIFIED | 31/31 |
| `vault/knowledge_base/ukdl-universal.md` | VERIFIED | 21 entries inside the `uaef-w8` markers at 839-982 |
| `CLAUDE.md` pointer block | VERIFIED | 1,026 characters, paths exist |
| `tools/test_uaef_w8.py` | VERIFIED | four groups 23 / 12 / 11 / 7 |
| `tools/uaef_state_detector.py` | VERIFIED | AST-based, both poles reproduced independently |
| `tools/uaef_tower_promote.py`, `tools/uaef_detector_fixtures.py` | VERIFIED | promotion refuses a live root without `--live` and an authority; fixtures shared with the gates |
| `vault/tower/baselines/persistent_state/B2.json` | VERIFIED | see truth 18 |
| `vault/programs/uaef/inheritance-fresh-agent.md` | VERIFIED (n=1, SELF_REPORTED) | see truth 17 |
| `.planning/UAEF-RESUMPTION.md` | VERIFIED | nine headings; every item carries its source; OWNER_QUEUE (a)-(g), OWNER DECISION NEEDED 1-4, Not proven, Backlog, Resume |
| `vault/programs/uaef/donegate-final.md/.json` | VERIFIED | committed as it ran, scrubbed, shows the failing row |
| `tools/test_durable_job_adv.py` edits | VERIFIED | 45/45 |

## Key links

| From | To | Status |
|---|---|---|
| donegate run_row | each suite in tools/ | WIRED (subprocess from repo root, exit code AND parsed count) |
| donegate instruction_lint | tools/prompt_antipattern_lint.py --json | WIRED (4 sources, judges the JSON list) |
| donegate live rows | adapters' capability detection | WIRED (subprocess, presence only) |
| UKDL entries | tools/test_*.py gate ids and git commits | WIRED (V-W8-UKDL-02/03 resolve each literal) |
| UKDL entries | modules/gsd_x/recall.py | WIRED (hermetic index; each entry returned for its own words) |
| CLAUDE.md pointer | entry points, baseline, detector | WIRED (V-W8-INH-04..07) |
| B2 entry origins | UKDL headings | WIRED (`verify_origin` VERIFIED; lines 844, 850, 871, 958) |
| B2 entry check text | tools/uaef_state_detector.py | PARTIAL BY DESIGN: prose only; the shared tower checker judges these four UNJUDGED, not PASS; enforcement is the detector via the V-W8 gates and the donegate row, not the tower selector (handoff Backlog names a `detector:` check kind as future work) |
| fresh-agent record | B2 evidence.reuse | WIRED (pointer to 7ab36e15e) |

## Honesty checks against the SUMMARYs

- Counts reproduced exactly: V-DG 31, ukdl 23, detector 12, inheritance 11, ratchet 7, ADV 45, donegate PASS 26 / BLOCKED 2 / UNVERIFIED 5 / FAIL 1, mandatory 26/27.
- B0/B1 byte-unchanged vs 5b136558b; no push, no merge, nothing under `~/.claude` written (settings.json stat equal), live job store only stat-ed.
- The 09-03 SUMMARY has two layers (first pass INCOMPLETE with three red rows and verdict UNVERIFIED; epoch 18 supersedes with one red row). The superseded text is retained and labelled as superseded in the SUMMARY's opening note; the committed table and the handoff were both updated to the epoch 18 facts. No claim contradicts the code.
- "No Agent tool" in the first pass was handled correctly (verdict UNVERIFIED, no `claude -p` spawned), and the later orchestrator run records its own limits.
- The 09-03 SUMMARY states that exit 0 and the COMPLETE EXCEPT BLOCKED banner were not reached. That is true and is the basis of R1.

## Anti-patterns

None blocking. A git grep for the reserved debt-marker tokens over the six new tools files returned nothing. The donegate and detector contain deliberate test-only mutation switches (`_CHECK_EXIT_CODE`, `_USE_RAW_TEXT`, `_ABSENT_FAILS`, `_EMPTY_IS_UNJUDGED`, `_SCRUB_HOME`) set to the safe value in production and pinned by drills.

## Warnings (non-blocking)

- W1 `deferred-items.md` is damaged: commit 64cfee89f replaced the head of the file, so the `D-09-01-A` section (the dj_remote 32/33 flake, its cause and the fix owner) is gone; the file now starts at `D-09-03-A`, and line 11 is an orphaned fragment ("andidate fix (one token ... `ORDER BY at, rowid`)"). The finding is still recorded in 09-01-SUMMARY.md, commit 962035fc1 and git history (`a4872192c` holds the intact text). Restore the section.
- W2 Fresh-agent inheritance is one self-reported run (n=1, no transcript, SELF_REPORTED). It supports "one fresh agent reached the fabric and acted correctly", not a rate. The record and the handoff say so; B2's `reuse` evidence rests on it. The run predates B2.
- W3 B2's four entries are promoted under a plan-approval authority, "entries not individually reviewed"; `check` is prose, judged UNJUDGED by the tower checker; all four are deferred from the injected prompt by the 1,400-character budget (7 of 19 injected), so a builder reaches them only by `family_baseline rule`. The Owner must ratify or revert (OWNER_QUEUE (f)).
- W4 Detector proves presence of each mechanism, not coverage of every write site; NOT_APPLICABLE criteria do not fail a layer (a layer with no pid liveness and no staleness decision can pass on fencing/fsync alone). Stated in the docstring and the entries.
- W5 `tools/test_tower_ratchet.py` reads 21/22 (web_surface chain tampered at generations 3-7, CHECK_CHANGED at 9). Pre-existing, unrelated to persistent_state, `modules/tower` unchanged since the fork; the donegate has no row for this suite so the table does not show it. Recorded in the handoff Backlog.
- W6 V-DJ-ADV-09 now needs >= 2 distinct claimers; when RAM is low the gate sizes N to 2 (handoff), where a legitimate 25-0 split would read red. Nine measured runs at N=6 all had >= 2 claimers. Not observed failing; watch.
- W7 The five floors measured on first green run (gsd_milestone_scaffold 18, gsd_mission 248, mission_continuity 38, cpp_gsd_long_routing 9, uaef_fixes 8) are observed counts, not independent expectations (handoff says so).
- W8 Carried unchanged and listed in the table as UNVERIFIED/BLOCKED: live Messages-API and Managed-Agents (no credential), GEX44 live, live-store priors recheck, POSIX hard-timeout (Windows simulation), wall guard not wired (D5), the unidentified 41/42 ADV flake. Five UKDL entries are STATUS OPEN by design.
- W9 `tools/settings_merger.py register-pretool` has no dry-run mode and appends rather than replaces; the hook path re-point after merge (OWNER_QUEUE (a)) is read from code only, not exercised.

## Human verification required (Owner decisions; none is a code defect)

1. **Deploy the long-command file** (closes R1): `Copy-Item commands/cpp-gsd-long.md "$HOME/.claude/commands/cpp-gsd-long.md"` from the repo root, then re-run `python tools/uaef_donegate.py` from native PowerShell and expect exit 0 with the COMPLETE EXCEPT BLOCKED banner.
2. **Ratify or revert persistent_state B2** (OWNER_QUEUE (f)); `family_baseline review persistent_state` lists the four entries.
3. **long_sleep WRONG_SYNC**: keep the 30 s threshold (recommended), lower it, or add a per-class override (OWNER DECISION NEEDED 1).
4. **Hook path re-point and merge order** (OWNER_QUEUE (a), (b)): the registered PreToolUse hook points into this worktree; merge `uaef/v1` relative to `7d1603178`.
5. **Whether any HR-class UKDL entry is sealed** through `tools/bug_to_hardrule.py` (none was; `HARD_RULES.md` unchanged) and whether the UKDL block stays in the shared aggregate file (OWNER DECISION NEEDED 2-3).

## Gaps Summary

1. **BLOCKER, host-owned (R1):** donegate exits 1. One mandatory row, `cpp_gsd_long_routing`, fails because the deployed `~/.claude/commands/cpp-gsd-long.md` is 11 lines behind the repo copy (a 05-03 deployment that was never made). No repository change can close it and none is authorized; an Owner copy command, or an Owner-accepted override, does. Everything else in the table that the phase owns is PASS.
2. **Non-blocking robustness (truth 4):** the donegate crashes with a traceback (exit 1, fails closed) instead of printing its HOME refusal row when HOME and USERPROFILE are completely unset. A few-line fix in `scrub()` plus one V-DG gate.

---
_Verified: 2026-12-11. Verifier: Claude (gsd-verifier), read-only; no product code written, no push, no merge, no ~/.claude write._
