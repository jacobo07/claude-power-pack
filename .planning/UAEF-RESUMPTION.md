# resumption for the UAEF campaign (universal async execution fabric, certified durable job primitive)

This file is written for a fresh agent that knows nothing of the campaign. Every number below is copied from the record
named beside it. Where the campaign did not prove something, it says so under its own heading.

## Identity

- worktree `.claude/worktrees/uaef`, branch `uaef/v1`, forked from `5b136558b` (feature/knowledge-acquisition). Nothing
  was pushed and no merge commit exists since the fork (reconciliation row of the donegate checks both).
- the approved plan, the source of truth: `vault/plans/uaef-campaign-20261210.md` (Owner one-click approval 2026-12-10).
  The launch findings folded into W2, W7 and W8: `vault/plans/uaef-launch-findings-20261210.md`.
- the product: `modules/durable_job/` (store, router, procident, adapters), the CLI `tools/job.py`, the advisory hook
  `hooks/durable_job_route_advisory.js`, and the W8 additions `tools/uaef_donegate.py`, `tools/uaef_state_detector.py`,
  `tools/uaef_tower_promote.py`, `tools/test_uaef_w8.py`.

## Authority

- processed-token authority was 12M plus three automatic top-ups of 12M (ceiling 48M), at most 12 cycles in 24 hours.
- allowed: commits on `uaef/v1`, one PreToolUse advisory hook through the installer with the diff shown here, fault
  injection on processes the tests spawned.
- forbidden and not done: push, merge to main, paid API calls, opening the live job store, writing
  `~/.claude/settings.json`, writing `~/.claude/commands`, killing processes the campaign did not start.
- the phase 9 executor read `~/.claude/settings.json` once, only to print the one hook entry that names the router hook
  file, and compared its modification time and size before and after the work: both were 2026-12-11 11:25:35 +01:00 and
  49,103 bytes at the start of the phase and again when this handoff was written (the 09-03 SUMMARY records the check
  after the final donegate run).

## Frontier

- phase 9 (W8) is built but the campaign is not complete. The final donegate run is committed as
  `vault/programs/uaef/donegate-final.md` and `.json`; that table is the authority for which rows are PASS. Its banner is
  the most the campaign claims. Read the table, not this paragraph, for the status of any row.
- the one recorded fresh-agent run happened (epoch 18, commit `7ab36e15e`): `vault/programs/uaef/inheritance-fresh-agent.md`
  reads `Scenario verdict: CORRECT` with `Provenance: SELF_REPORTED` (the subagent's transcript file was not located, so the
  file list and commands are the agent's own account) and n is 1. The first pass of plan 09-03 had recorded UNVERIFIED
  because its executor had no Agent tool; that record is in git history (commit `f9b8353ce`).
- persistent_state B2 was then promoted (commit `015042fa8`): `vault/tower/baselines/persistent_state/B2.json` holds B1's 15
  entries unchanged plus four new ones, written through `tools/uaef_tower_promote.py` under the plan-approval authority
  quoted in OWNER_QUEUE (f). B0 and B1 are byte-unchanged from the fork. The ratchet group of `tools/test_uaef_w8.py` (7
  gates, two of them drills) and three baseline gates in its inheritance group (11 in total) pin it. The donegate rows
  `w8_ratchet` and `instruction_lint` (its tower_b2 source) read what the committed table says; the one red row expected
  from the host is `cpp_gsd_long_routing` (OWNER_QUEUE (e)).
- next action: the Owner ratifies or reverts B2 (OWNER_QUEUE (f)) and takes the items under OWNER DECISION NEEDED; then the
  merge decision (OWNER_QUEUE (b)).

## What the campaign measured

- benchmark X-prime versus X (`vault/programs/uaef/benchmark-X-prime-vs-X.md`): n is 5 per workload in both records and
  the instrument sha256 `cc32d2ebddbc3c7e` is unchanged. short_sync: X-prime chose sync and the verdict is CORRECT. The
  median sync_ms went from 206.703 to 163.288 and the spread was 130.261 against 28.112, so the median delta is host
  noise and no speed improvement is claimed. long_sleep: median 2162.581 ms for X and 2192.429 ms for X-prime, caller
  blocked 16.771 and 28.524 ms, verdict WRONG_SYNC (see OWNER DECISION NEEDED). repeat_call through the instrument path
  reads DUPLICATES in both records because that path is `subprocess.run`; through the fabric the supplementary row reads
  IDEMPOTENT 5 of 5. The F1, F2 and F3 facts flipped (UNFENCED to FENCED, NO_FSYNC to FSYNC_PRESENT, DISCARDED to
  WRITTEN) because of W1's in-place fixes in commit 70d5d740c, not because of `modules/durable_job`; CHILD_WAIT_EXPIRY
  stays unflipped by construction. The instrument covers one must-not-async workload.
- historical incident replay (`vault/programs/uaef/replay-report.md`): PREVENTED 2, DETECTED 2, FIXED_ELSEWHERE 3,
  NOT_COVERED 1. The three fixed-elsewhere rows are commits `014283a9e`, `a68836237` and `7d1603178` on
  feature/knowledge-acquisition; none is an ancestor of this branch and none was re-fixed here. The NOT_COVERED row is the
  scaffolder over-match from `20ff285e4`: `phases_from_packet` still reads numbered prose as phases (12 phases read, 9
  labelled, 3 extra).
- compounding priors (`.planning/phases/07-w6-compounding-execution-intelligence-priors-feeding-the-rou/07-VERIFICATION.md`):
  held-out result overall BETTER, with audit, build, install and test-suite each BETTER on log-MAE. Only audit changes
  the routed modality (static 60 s BACKGROUND, prior 11.6 s SYNC). Every resource row is INSUFFICIENT with n=0.
- adversarial certification (`tools/test_durable_job_adv.py`): 45 of 45 gates after this phase. The file holds 23 drills
  and 22 other gates; before this phase it held 23 drills and 20 other gates (43); this phase added V-DJ-ADV-09B and
  V-DJ-ADV-11B. The drill split by origin is 4 from 08-01, 18 from 08-02 and 1 from 08-03 (23), where 08-VERIFICATION W11
  says 4 plus 18 (22) and 08-02 said 6 plus 16.
- GEX44 live row (`.planning/phases/06-w5-remote-gex44-adapter-and-orca-x-json-contract/06-remote-live.json`): UNVERIFIED,
  recorded 2026-12-11T12:44:48+00:00, reason "probe unreachable: remote_exec UNVERIFIED"; STATE.md line 168 records it as
  canonical run 4 where the sshd aborted the probe at the banner.
- state-layer detector (`tools/uaef_state_detector.py`): on the campaign layer `modules/durable_job` all four criteria
  read PRESENT (fencing, fsync, identity, liveness); on the deficient fixture all four read ABSENT and the exit is 1. It
  proves that each mechanism is present, not that every write site is covered (09-02-SUMMARY, Limit).
- UKDL promotion: 21 entries in `vault/knowledge_base/ukdl-universal.md` (23 gates in the `ukdl` group). Five carry
  STATUS OPEN: the wall guard, the torn result, the superseded child, F3 registration and the scaffolder.
- persistent_state B2 (`vault/tower/baselines/persistent_state/B2.json`, written by `tools/uaef_tower_promote.py`): the
  evidence object was measured at promotion time, not typed. The detector read FAIL on a deficient fixture and PASS on
  `modules/durable_job`; five negative controls (the deficient fixture and the good fixture minus each of fencing, fsync,
  identity, liveness) each exited 1 and named their own criterion ABSENT; the positive control exited 0; the reuse record is
  the fresh-agent run above (n=1, SELF_REPORTED), which predates B2 and saw B1. The ratchet negative control: a raw next
  generation that withdraws, rewords or reverts a B2 entry with no record reads WITHDRAWN, REWORDED or REVERTED, the same
  with a reason and an authority is clean, B2 edited after B3 reads TAMPERED, and two drills (the record check always true,
  the diff always empty) turn the probe red. Selection of the 19 active entries by `modules/tower/select.py`: 7 injected
  (1,301 of 1,400 characters), 12 deferred, all four new entries among the deferred; each is returned by
  `python tools/family_baseline.py rule persistent_state <id>`.
- fault 9 contention, hardened in this phase: before, a verifier run split the 25 claims as [0, 0, 0, 0, 0, 25] and the
  gate still passed. After a second start barrier the first full run split them [0, 1, 4, 4, 7, 9] (N=6).
- ADV soak (this phase; full stdout and stderr of every run kept in a temp directory outside the repository, not
  committed): six full runs of the 44-gate suite after the fault 9 hardening, one plus five further. Five read 44 of 44.
  Run 5 read 43 of 44: the failing gate was `V-DJ-ADV-11-ADMISSION-PRESSURE`, output
  `AssertionError: global admit under low RAM: [{'job_id': 'a48ad68c...', 'verdict': 'REFUSE_LOW_MEMORY', 'available_mb':
  2500, 'floor_mb': 3000, 'profile': 'default'}]`. Read as test-side and reproduced deterministically: `store.list` orders
  by `(created_at, job_id)`, two jobs created inside one Windows clock tick tie on `created_at`, and a global admit under
  low RAM writes its single refusal note on the first listed job, which is then not the one the gate expected. Fixed in the
  gate (a fake clock that advances between the two jobs) with the new gate `V-DJ-ADV-11B-GLOBAL-REFUSAL-NOTES-FIRST-LISTED-JOB`,
  which builds the tie on purpose. After the fix the suite (45 gates) read 45 of 45 in four further full runs. Whether run 5
  is the same red as the 41 of 42 that 08-03 saw once is not established: 08-03 captured only the last 12 lines, all PASS,
  so that flake stays unidentified; the soak found one other, now identified, flake.

## Not proven

- live Messages-API and Managed-Agents certification: BLOCKED, no credential exists on the host. It is never counted as PASS.
- POSIX hard timeout: the hard-timeout kill ran only as a Windows simulation, so the POSIX row stays UNVERIFIED.
- the live-store priors recheck: the live store was never opened. The Owner can run the read-only command
  `python tools/job.py priors eval --json` against the live store; the donegate row `priors_live_recheck` carries it.
- GEX44 live certification: the canonical record reads UNVERIFIED (above).
- the wall guard: `uaef_replay.wall_guard` accepts the incident wall (175,000 over a fresh floor of 90,091 returns OK,
  minimum 135,137) and is not wired into the envelope. It is a named weakness, not a solved one.
- the torn-result unnamed CLEAR: a torn delivered-unconsumed result turns HOLD into a CLEAR that names nothing (08 W5).
- the superseded child: a child that was superseded keeps running, only its write is refused (08 W6).
- the unidentified ADV flake: the one-off 41 of 42 red in 08-03 was never reproduced. The soak above is the only evidence
  and it is a count of runs, not an identification.
- one must-not-async workload: the instrument covers short_sync only, so the must-not-async result rests on n=1 workload.
- Orca-side adoption of the job contract: not started (backlog D49).
- the detector proves presence of a mechanism and not coverage of every write site.
- the fresh-agent inheritance run: one run, n is 1, `Provenance: SELF_REPORTED`, verdict CORRECT. It is a single self-reported
  observation, not a rate, and it saw B1 and the UKDL block, not B2. What is mechanical (discoverability, recall retrieval,
  baseline selection, the detector) is checked by gates; the recorded part is this one run.
- persistent_state B2: promoted, and the four new entries are deferred from the prompt by the 1,400-character budget (7 of 19
  active entries are injected), so a builder reaches them by `python tools/family_baseline.py rule persistent_state <id>`
  and not by the prompt. B2 was not individually reviewed by the Owner (status auto). The check text of each entry is prose
  that names the detector, so the shared tower checker judges it UNJUDGED, not PASS.
- the donegate floors for the five suites measured on the first run (09-01) are observed counts on this host, not
  independent expectations.

## OWNER DECISION NEEDED

1. long_sleep (`vault/programs/uaef/benchmark-X-prime-vs-X.md`, baseline-X-prime.json). The measured median is 2192.429 ms,
   the router's background threshold is 30 s (`background_s`), the caller was blocked 28.524 ms, and the W0 expectation was
   background for any multi-second block, so the verdict reads WRONG_SYNC. Options: keep 30 s; lower the class threshold;
   add a per-class override. Recommended: keep, because the advisory never forces a modality. No threshold was changed.
2. whether to seal any HR-class UKDL entry through `tools/bug_to_hardrule.py`. None was sealed; `vault/hard_rules/HARD_RULES.md`
   is unchanged.
3. whether the UKDL block stays in `vault/knowledge_base/ukdl-universal.md` or moves to a candidates file. The block sits
   before the "DAIF Two-Arm Behavioral Trial" heading, insertions only; the tension with
   PR-APPEND-FIRST-INSTITUTIONAL-WRITES-001 is recorded in 09-02-SUMMARY. Moving it is one path constant in
   `tools/test_uaef_w8.py` plus the `ukdl` entry of `lint_sources_default()` in `tools/uaef_donegate.py`.
4. the injection ceiling versus the new B2 entries: whether to raise it for persistent_state or accept that the four new
   entries are reachable by command only. Measured: 7 injected using 1,301 of 1,400 characters, 12 deferred (B1 alone already
   deferred 8). Nothing was changed in `modules/tower/select.py`.

## OWNER_QUEUE

(a) the PreToolUse hook path (05 W2). The registered entry points into this worktree. Nothing was applied; the settings
file was only read for this entry.

before (the one entry of `hooks.PreToolUse`, matcher `Bash`, type `command`, timeout 10, home directory scrubbed):

    "/c/Program Files/nodejs/node.exe" "<home>/.claude/skills/claude-power-pack/.claude/worktrees/uaef/hooks/durable_job_route_advisory.js"

after (the same hook at the main-tree path once uaef/v1 is merged):

    "/c/Program Files/nodejs/node.exe" "<home>/.claude/skills/claude-power-pack/hooks/durable_job_route_advisory.js"

settings_merger: `python tools/settings_merger.py register-pretool --node-script <absolute path of the merged hook>
--matcher Bash --timeout 10` has no dry-run mode. Read from `tools/settings_merger.py` (`register_pretool`, `_register`):
it refuses a script path that does not exist (exit 5), de-duplicates on the full forward-slash script path, and otherwise
appends one new entry; it does not replace the old one. So after the merge the Owner runs it once for the new path and
removes the old worktree entry by hand. Only a read of that code pins this; no test exercises the case where the registered
path was deleted, and whether Claude Code treats a failing advisory hook as blocking was not measured here.

(b) merge `uaef/v1` to main and decide the order relative to `7d1603178`, which lives on feature/knowledge-acquisition and
touches `tools/gsd_mission.py` (`set_envelope`).

(c) Orca adoption of the `uaef.job.v1` contract: backlog item D49 in `vault/plans/deferred-backlog.md`. It needs authority over the Orca repository.

(d) the launch-findings item about a plaintext credential in a user-level MCP configuration file
(`vault/plans/uaef-launch-findings-20261210.md`, line 18, HR-SECRET-003). By reference only: the value was not read or
copied. Rotation is the Owner's decision.

(e) deploy the routing section of the long command: `Copy-Item commands/cpp-gsd-long.md "$HOME/.claude/commands/cpp-gsd-long.md"`
(run from the repository root). The deployed copy lacks the 05-03 section the repo copy has, so the donegate row
`cpp_gsd_long_routing` reads 8 of 9 (gate `V-ROUTE-LIVE-COMMAND-IS-REPO-COMMAND`). Nobody authorized a write to the global
commands directory, so it was not done. This is the one red row that comes from the host and not from the code.

(f) ratify or revert persistent_state B2 before the merge. B2 was written by the 09-03 executor under this authority string:
Owner plan approval of `vault/plans/uaef-campaign-20261210.md` on 2026-12-10 (W8 row, line 126: tower baseline B<n+1> with a
detector); entries not individually reviewed; effect on main only via the Owner's merge; written by the 09-03 executor.
The campaign plan's authorization list does not name baseline promotion, so this is a plan-approval authority and not a
per-entry Owner go (the precedent, web_surface B7 and B11, carries one). Nothing here took effect outside this branch: B2 reaches
main only if the Owner merges `uaef/v1`. To ratify: read the entries with `python tools/family_baseline.py review persistent_state`
(it lists the four as awaiting review; no verb marks an entry reviewed) and merge. To revert: `python tools/family_baseline.py revert persistent_state <entry id> --reason ... --authority ...`
writes a new generation per entry (it does not delete B2), or drop commit `015042fa8` before the merge, which removes B2 together
with its promotion script and gates. The gate `V-W8-RAT-04-LIVE-B2` pins the promoted state on purpose and reads red after a
revert until the Owner changes it.

(g) run the donegate from native PowerShell with `C:\Program Files\Git\cmd` first on PATH. Under the MSYS git of Git Bash three
suites (`mission_continuity`, `gsd_mission`, `uaef_fixes`) read falsely red.

## Backlog

- D5, the wall guard wiring. In commit `7d1603178` the file is `tools/gsd_mission.py`, function `set_envelope`. The
  `if autocompact is not None:` block (hunk at line 4547 of that commit's tree) sets `changes["autocompact"]` and then
  `changes["_rederive_wall"] = True`; further down (hunk at line 4588) `if changes.pop("_rederive_wall", False):` copies the
  wall, zeroes `advisory_tokens` and stores it in `changes["wall"]`. The guard `uaef_replay.wall_guard` (tools/uaef_replay.py)
  is to be called in that block, on the wall the next launch will derive, and to refuse a result below
  `ceil(fresh_floor x 1.5)`. Condition: after `7d1603178` has merged on the main tree, to avoid a conflict in that function.
  The donegate row `wall_guard_wired` tracks it and reads UNVERIFIED until then. The factor 1.5 is locked by D2 and was not tuned.
- a `detector:` check kind for the shared tower checker (`modules/tower/checks.py`). Today the grammar returns PASS only
  for fixed repo-relative file, glob and regex checks, so a B2 check can only be prose that names
  `python tools/uaef_state_detector.py <repo> --state <path>`.
- UKDL-only candidates for later baseline promotion: idempotent repeat, torn results, result delivery.
- standing debt unrelated to the campaign: `tools/test_tower_ratchet.py` reads 21 of 22 before and after B2 (gate
  `V-TRAT-REAL-CHAINS`: the web_surface chain reads TAMPERED at generations 3 to 7 and CHECK_CHANGED at generation 9; the
  persistent_state chain is clean); `tools/test_autocompact_per_session.py` reads 33 of 38 on this host
  (STATE.md line 109); `test_restart_kclear` 13 of 14, `test_enforcement_systems` 17 of 19, `test_compact_rescue` exit 1 and
  `router_freshness_gate` (one of four stores unreachable) are red before and after the 09-02 edits (09-02-SUMMARY).
- the plan names a "low-RAM suite drift" item; no record that states it was found. What was found is that the ADV fault 9
  sizing reads available RAM (N is 6, or 2 when RAM is below floor plus N x 60; 08-02-SUMMARY), so its process count varies
  with host load.
- the router hook writes advice rows to the live store between runs, so a concurrent session can turn the ADV live-store
  gate red without any fault in the code (08 W12).
- `RESUMPTION_FILE.md` at the repository root belongs to an unrelated program and was left unchanged; it carries no UAEF frontier line.

## Resume

1. `python tools/uaef_donegate.py` from native PowerShell (it takes minutes; run it in the background with the output in a
   file). Read the per-row table. `python tools/uaef_donegate.py --list` shows the rows; `--only a,b` runs part of them
   and never prints COMPLETE.
2. `python tools/family_baseline.py show persistent_state` and `python tools/family_baseline.py verify persistent_state`.
3. the CLAUDE.md block between `<!-- uaef-w8:begin -->` and `<!-- uaef-w8:end -->` names the entry points.
4. `python -m modules.gsd_x.recall --query "<words>"` finds a UKDL entry by its own words (HR-, PR- and T- ids).
5. `python tools/uaef_state_detector.py . --state modules/durable_job` runs the detector.

Where each artifact lives: UKDL entries in `vault/knowledge_base/ukdl-universal.md`; the donegate and its table in
`tools/uaef_donegate.py` and `vault/programs/uaef/donegate-final.md`; the fresh-agent record in
`vault/programs/uaef/inheritance-fresh-agent.md`; the benchmark and replay in `vault/programs/uaef/`; the phase plans and
summaries in `.planning/phases/` (phase 9: `09-w8-institutional-promotion-ukdl-tower-constitutive-baseline`); the
deferred and out-of-scope findings of phase 9 in `deferred-items.md` in that directory.
