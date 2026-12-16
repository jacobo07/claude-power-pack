# Phase 9: W8 Institutional promotion UKDL, tower constitutive baseline with detector, inheritance test, uaef_donegate, handoff - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning
**Mode:** Unattended smart discuss (workflow.skip_discuss=true; worker epoch 17). Every answer is the recommended
option, derived from the approved plan `vault/plans/uaef-campaign-20261210.md` (W8 row, line 126; done-gate lines
128-134; authorization, lines 165-177), the launch findings `vault/plans/uaef-launch-findings-20261210.md` (Owner
directive: fold into W2/W7/W8 as UKDL + certification cases + wall-below-fresh-floor guard), and the warnings carried
by 07-VERIFICATION (W1, W4) and 08-VERIFICATION (W1-W13) plus the STATE W8 carry list. Reversible:
`/gsd-discuss-phase 9` rewrites it.

<domain>
## Phase Boundary

W8 turns what W0-W7 proved into institutional memory and closes the campaign with one executable gate.
1. **UKDL promotion:** HR/PR/Trap entries in `vault/knowledge_base/ukdl-universal.md` (and, where the repo's rules say
   so, `vault/hard_rules/HARD_RULES.md`) for F1-F3 and for every new finding of W1-W7. Each entry cites a real
   incident or measured fact and the gate that now pins it.
2. **Tower constitutive baseline B<n+1>** for the applicable families (`modules/tower/`; immutable
   `vault/tower/baselines/<family>/B<n>.json`) with a **detector** that FAILS a deliberately deficient future project
   (negative control), and the tower ratchet negative control.
3. **Fresh-agent inheritance test:** a new agent that knows nothing of this campaign, given only the repo, reaches the
   durable-job fabric (store, CLI, router, hook, UKDL entries, baseline) and acts correctly on one concrete scenario.
4. **`tools/uaef_donegate.py`:** the final executable done-gate. Runs every suite of W1-W7 plus
   `modules/liveness/reachability.py`, `tools/prompt_antipattern_lint.py` on new instruction text, the tower ratchet
   negative control, and a commit/branch reconciliation. Prints per-row PASS / BLOCKED / UNVERIFIED / FAIL; exits 0
   ONLY when every mandatory row is PASS. Live-provider rows are mandatory only if a credential exists, so with none
   the campaign ends **"COMPLETE EXCEPT BLOCKED: live API certification"** and is never reported as fully proven.
5. **Meta-analysis + handoff:** what the campaign measured (benchmark X-prime vs X, replay report), what it did not
   prove, and a handoff (RESUMPTION_FILE / `.planning/UAEF-RESUMPTION.md`) that a fresh agent can resume from.

Done-gate (plan line 126): `python tools/uaef_donegate.py` exit 0 with the per-row table committed.
</domain>

<decisions>
## Implementation Decisions

### D0 Carry-ins deferred here by earlier phases (each becomes a donegate row or a backlog entry, never silent)
- **05 W2:** the registered PreToolUse hook points into this worktree path. Re-point or shim before merge/deletion
  of the worktree; record the exact before/after in the handoff. Editing `~/.claude/settings.json` is an HR-001 class
  change: use the existing installer path (`tools/settings_merger.py`), show the diff, and do NOT apply it without the
  authorization the plan grants; otherwise record it as an OWNER_QUEUE item.
- **07 W1:** suites need HOME/USERPROFILE. The donegate passes the environment through and refuses to run a suite
  with a missing HOME (a row says so rather than reporting a false red or green).
- **07 W4:** read-only `priors eval` recheck on the live store. The live store is opened only if the Owner allows it;
  default is UNVERIFIED with the reason, never an opened store.
- **08 W1-W13** (see 08-VERIFICATION.md Warnings): fault 9 contention proof (assert >= 2 claimers or a second
  barrier); setup `assert` -> RuntimeError in `probe_kill_tree`/`probe_reclaim`; the 41/42 unidentified ADV flake
  (a soak run that captures full output); POSIX-SIM is a Windows simulation (row stays UNVERIFIED for POSIX).

### D1 UKDL entries (content, not volume)
- One entry per distinct finding, each with: ID, trigger, the rule, the incident or measurement, the gate that pins
  it. Findings to cover at minimum: F1 unfenced writes, F2 missing fsync, F3 discarded/unregistered results (W1);
  green-but-dead (a host that says "working" with no tool call since launch); identity gap (pid recycle);
  lost children at EXPIRED; wrong-terminal delivery; armed-never-started; wall below the fresh floor (x1.5 guard
  accepts 175,000 over a 90,091 floor, minimum 135,137 - a named weakness, not a solved one); scaffolder over-match
  (numbered prose read as phases; replay row NOT_COVERED); a torn delivered-unconsumed result turning HOLD into an
  unnamed CLEAR; a superseded running child that is not stopped; a global deferral with no event; link failure
  hiding a real FAIL; dash-led remote segments; trailing-newline validators (`\Z`); a gate whose live-store check
  compared only mtime; an instrument that could not see the fabric (benchmark repeat_call path).
- The launch findings 014283a9e, a68836237, 7d1603178 are fixed ELSEWHERE (feature/knowledge-acquisition) and are
  recorded as UKDL entries that cite those commits and the replay-report FIXED_ELSEWHERE rows. They are NEVER
  re-fixed on uaef/v1.
- Check the repo's UKDL format and any lint/test that governs it BEFORE writing; run it after.

### D2 Tower baseline + detector
- Choose the applicable families from `modules/tower/families.py` (recommended default: `persistent_state`, which is
  what a durable job store is; add others only where a baseline criterion genuinely applies). Baselines are
  immutable: write B<n+1> as a NEW file, never edit an existing B<n>.
- The detector is code that a deliberately deficient fixture project (no fencing / no fsync / no identity check /
  mtime-only liveness) FAILS and the campaign's own repo PASSES; both poles are gates. Run the ratchet negative
  control through `modules/tower/ratchet.py` (a baseline that weakens a criterion is refused).
- Read `modules/tower/{baselines,families,ratchet,select,checks,donegate}.py` and one existing B<n> before writing.

### D3 Inheritance test
- A fresh-agent test is real only if the agent has no campaign context. Preferred: a scripted fresh `claude` or
  subagent run is NOT run by the gate (paid/unbounded); the gate instead checks the mechanical preconditions that
  make inheritance possible (the entry points are discoverable from the repo's index files, the UKDL entries are
  retrievable by `python -m modules.gsd_x.recall`, the baseline selects for a matching new project) and ONE recorded
  fresh-subagent transcript is committed as evidence. State plainly which part is mechanical and which is recorded.

### D4 Donegate semantics (honesty rules)
- Mandatory rows: every V-DJ suite (route, adapt, int, base, priors, remote, contract, adv), test_hook_boundary,
  test_uaef_baseline, test_gsd_epoch, test_gsd_milestone_scaffold, reachability, prompt lint, tower detector +
  ratchet control, reconciliation. BLOCKED (credential absent) / UNVERIFIED (no POSIX host, live store not opened,
  GEX44 unreachable) rows are listed with reasons and are never counted as PASS.
- A suite is run as a subprocess from the repo root with HOME/USERPROFILE intact, output captured, exit code and the
  printed N/N line parsed; a missing or unparsable count is FAIL, not PASS. The gate has its own negative controls
  (a deliberately failing suite makes it exit nonzero; a missing suite is FAIL).
- Reconciliation: the commits the plan names exist on `uaef/v1`; nothing was pushed; the unrelated dirty paths are
  listed, not staged. No paid API call, no push, no merge, no production mutation.

### D5 Wall-below-fresh-floor wiring
- `uaef_replay.wall_guard` is a pure check. Wiring it into `envelope --autocompact` is deferred until 7d1603178
  merges on the main tree (avoids a merge conflict). W8 records this as a named backlog item with the exact insertion
  point and adds the donegate row `wall_guard_wired = UNVERIFIED (blocked on merge of 7d1603178)`.

### D6 long_sleep decision
- 08-03's `long_sleep` WRONG_SYNC (2.19 s median < the router's 30 s background threshold vs the W0 expectation
  "multi-second -> background") is a threshold choice. Do NOT tune it silently. Record it as an OWNER DECISION NEEDED
  in the handoff with options (keep 30 s / lower the class threshold / add a per-class override), recommended: keep,
  because the advisory never forces anything and the measured caller-blocked time is ~20 ms.

### the agent's Discretion
- File layout of the donegate, fixtures, and the UKDL entry wording, within the constraints above.
</decisions>

<canonical_refs>
## Canonical References
- `vault/plans/uaef-campaign-20261210.md` lines 120-134, 165-196 (waves, done-gate, authorization, final gate)
- `vault/plans/uaef-launch-findings-20261210.md`
- `.planning/phases/08-*/08-VERIFICATION.md` (Warnings W1-W13), `08-0[123]-SUMMARY.md`
- `.planning/phases/07-*/07-VERIFICATION.md` (W1, W4), `.planning/STATE.md` (W8 carry list)
- `vault/programs/uaef/replay-report.json`, `benchmark-X-prime-vs-X.json`, `baseline-X.json`
- `modules/tower/`, `vault/tower/baselines/persistent_state/`, `vault/knowledge_base/ukdl-universal.md`,
  `tools/prompt_antipattern_lint.py`, `modules/liveness/reachability.py`, `.planning/UAEF-RESUMPTION.md`
</canonical_refs>

<specifics>
## Specific Ideas
- Estimated forecast for W8 in the plan: 5M processed tokens. Keep plans small; the donegate is the spine.
- Tracer first: a donegate that runs ONE suite and prints one row, with its two-pole control, before adding rows.
</specifics>

<deferred>
## Deferred Ideas
- Wiring the wall guard into `envelope --autocompact` (D5).
- Live Messages-API / Managed-Agents certification (BLOCKED, no credential).
- Orca-side adoption of the `uaef.job.v1` contract (canonical backlog).
</deferred>
