---
covers: [ccr-compat-gate, ccr-compat-probe, ccr_compat_gate, COMPAT]
status: DRAFT 2026-10-17 (Owner "y" to "start with the version gate" after Unit Zero UZ2; the design below is mine and not yet reviewed)
tier: SDD T2 (new tool + versioned probe plugin + gate; no hook registration, no settings.json)
---

# CCR compat gate: detect an uncovered host version and re-measure it, never auto-widen

## Problem
`mods/cpp-cognitive-runtime/hooks/policy.ts` pins `COMPAT` to the Claude Code builds whose hook semantics were measured.
Any other build runs every mode as shadow. The host auto-updates: on 2026-10-16, 69 of 71 CCR session starts in 30 h ran on
2.1.299-2.1.301 with `compatible=false`, and on 2026-10-17 2.1.302 did the same. Recovery was manual and took four units
(UZ x3 and UZ2), because the probe did not exist, a release built from the wrong tree regressed the runtime, and a
spend-goal binding blocked the steward. The alert already exists (the status-line warning). The remedy was not repeatable.

## Existing owners (extend, never duplicate)
- `hooks/policy.ts` `COMPAT` and `register.ts` `compatible = COMPAT.includes(version)`: the pin and its reader.
- `tools/ccr_release.py release|rollback`: the only way a release is built. Nothing here replaces it.
- `vault/programs/ccr/unitzero/uz_probe_run.py` + `~/.claude/state/ccr/uz-probe`: the probe that passed 6/6 on 2.1.302 in UZ2.
  Both are uncommitted scratch; this spec makes them durable (versioned) under new names.

## Contract
1. `ccr_compat_gate.py check`: zero model calls. Resolves the host version (`claude --version`) and reads `COMPAT` from the
   ACTIVE release's `policy.ts` (the file the runtime really loads), not from a source tree.
   Verdict `COVERED` / `UNCOVERED` / `UNKNOWN`. An unreadable version or an unparseable policy is UNKNOWN, never COVERED.
   Exit 0 only for COVERED. It prints the active release id, the host version and the COMPAT list it read.
2. `ccr_compat_gate.py reprobe --confirm`: runs the probe (`tools/ccr_compat_probe.py`, plugin `mods/ccr-uz-probe`) on the host.
   It spends up to the probe guard (1,500,000 processed tokens, haiku), so it refuses to run without `--confirm`.
   It writes `vault/programs/ccr/compat/verdict-<version>.json` with the per-case verdicts, the host version and the active
   release id at probe time. It never edits `policy.ts` and never releases.
3. `ccr_compat_gate.py plan`: reads the verdict file for the CURRENT host version. Only when `all_required_pass` is true and
   its recorded host version equals `claude --version` now, it prints the exact steps to widen (edit line 8 in a source tree
   whose `policy.ts` and `register.ts` are identical to the active release except `COMPAT`, run the gates, `ccr_release.py
   release`, diff against the previous release). Otherwise it prints why it refuses. It changes nothing.
4. Required cases for a widen: S1b, S2, S3, S4. S5 may be PASS or INCONCLUSIVE and is named as a limit. INCONCLUSIVE is
   never PASS (a surface that did not fire proves nothing).

5. `ccr_compat_gate.py widen --tree P [--plane L]` (added 2026-10-24, Owner Q2 = auto, workstream ccr-next Phase 1): builds the
   release CANDIDATE. It refuses on exactly the conditions `plan` refuses (verdict for another build, INCONCLUSIVE, FAIL or
   missing S1b/S2/S3/S4, unreadable host version) and on a `policy.ts` with no COMPAT line. Otherwise it adds the host version
   to the explicit COMPAT list in P and changes nothing else (idempotent, line endings kept). It never releases: the release,
   the gates and the post-release start-receipt check are returned as `laptop_steps`, and `plane` labels where the verdict was
   observed (same host version on another plane is another measurement). This supersedes the "never auto-widen" title and
   the "Auto-releasing" exclusion below FOR THIS DECISION ONLY: a widen is auto-built when the four required cases PASS for the
   exact host version; any other outcome is red status plus evidence, no candidate.
6. Probe/plugin output path (added 2026-10-24): the driver exports `CCR_UZ_PROBE_OUT` and `mods/ccr-uz-probe` reads it (default:
   the laptop path). Before this, GEX44 measured 2.1.310 as six INCONCLUSIVE with 0 rows: the plugin wrote to a hardcoded
   Windows path, so an unmeasurable PLANE read as an unmeasurable HOST. Pinned by V-COMPAT-PROBE-OUT-ENV.

7. Unattended pipeline (IMPLEMENTED 2026-10-27 as `ccr_compat_gate.py auto`, gates V-COMPAT-AUTO-*; Owner "rec" = D1 scheduled task,
   D2 goal `ccr`, D3 automatic release. NOT YET TRIGGERED: the scheduled task is not registered; registering it is the Owner's step.
   Owner Q2 = auto; measured need: 2.1.311 took a manual reprobe, a manual tree hunt and a
   manual release, and the same drift hit on 10-16, 10-17, 10-24 and 10-27). One command, `ccr_compat_gate.py auto`, idempotent,
   state-machine with a journal line per step under `vault/programs/ccr/compat/auto-<version>.jsonl`:
   a. `check` (free). COVERED -> stop, exit 0.
   b. Verdict for this exact host version present and required cases PASS -> go to d. Absent -> c.
   c. `reprobe` only if (i) the bound goal's lease holds >= 2,000,000 tokens, (ii) free RAM >= 3,000 MB (the probe plugin's own
      floor), (iii) no other `auto` run holds the lock. Else stop with the reason named; nothing is spent.
   d. Tree discovery, never a curated list: every worktree from `git worktree list` (plus the main tree) is run through
      `source-check`; exactly one `SAME_EXCEPT_COMPAT` -> that is the tree; zero or several -> stop, red notice, name them
      (2026-10-17: a release from the wrong tree silently lost 150 lines of the runtime).
   e. `widen --tree`, then the gates (plugin test, test_ccr_release, test_ccr_main_shadow, ccr_estate_gate --mod), then
      `ccr_release.py release --impact policy`, then `source-check` against the NEW active release (must stay SAME_EXCEPT_COMPAT)
      and `check` (must be COVERED). Any red step after the release -> `ccr_release.py rollback` and the failure is the output.
   f. The tree's `policy.ts` edit is left UNCOMMITTED and named in the output: the pipeline never commits.
   Kill switch: `CCR_COMPAT_AUTO=0` or a file `~/.claude/ccr/COMPAT_AUTO_OFF`. Spend is bounded per version by the probe guard
   (1,500,000) and the run records what it spent.
   Trigger (Owner decision D1): the pipeline is a command; what runs it is chosen by the Owner. Nothing here registers a hook or a task.
   Acceptance: V-COMPAT-AUTO-COVERED-NOOP (no spend, no write); V-COMPAT-AUTO-NO-ROOM (lease < 2M: stops, spends 0);
   V-COMPAT-AUTO-TREE-DISCOVERY (one match -> chosen; two or zero -> refused, both named); V-COMPAT-AUTO-ROLLBACK (a gate red after
   the release restores the previous active); V-COMPAT-AUTO-KILL-SWITCH; each driven from both poles, and a mutant that skips
   the post-release `check` must turn the rollback gate red.

8. AutoCompat T1 (2026-11-29, Owner "GO AUTOCOMPAT", plan `vault/plans/ccr-autocompat-20261129.md`). Measured: every
   `auto` run from 2.1.319 to 2.1.332 (12 versions, 25 runs) stopped NO_ROOM at 1,940,561 < 2,000,000, so UNKNOWN had no
   forward path; the probe really spends 845k-886k. Changes to step c and d:
   - c. The room a run needs is 3,000,000 (`MIN_LEASE_TOKENS`). Room is not spend: the estate's goal-budget hook holds a
     150k lease plus a 150k final-reply hold per live probe session (~8 sessions), so a probe needs ~2.4M of ROOM while it
     spends ~0.95M. Measured 2026-11-29 on 2.1.332: the first sizing (floor 1.5M, grant 1.7M) let the hook refuse the probe's
     Agent/Bash calls at 425k-552k used; the run spent 947,089 and measured nothing (S1a/S1b/S2 INCONCLUSIVE, S3 a false
     FAIL). That verdict is kept as `verdict-2.1.332.artifact-budget-refusal-20261129T1902.json`, never as a host verdict.
     RAM (>= 3,000 MB free, `MIN_FREE_RAM_MB`) is checked BEFORE any grant. When the
     room is short, `auto` asks `grant_probe_lease(version)` for ONE successor lease of 4,000,000 (`PROBE_GRANT_TOKENS`;
     unspent holds return at settle) on goal `ccr` with succession
     id `ccr-compat:<version>@<latest lease>`: idempotent per version and CAS on the latest lease (the ledger's own `lease_open`), inside the
     programme envelope (AUTHORITY_REQUIRED otherwise), at most 3 such grants per 7 days. It re-reads the room; still short
     -> NO_ROOM with the grant's reason. The real grant is reachable only when `auto` runs against the real `~/.claude/ccr`; a
     fixture world gets a refusing grant (V-COMPAT-AUTO-NO-REAL-GRANT; the suite opened lease L33 on the live goal before this).
   - d. Several SAME_EXCEPT_COMPAT trees are refused only when their whole CCR mod differs (`mod_digest`, COMPAT masked,
     CRLF-normalised). Byte-identical twins build the same release, so the first by path is used (V-COMPAT-AUTO-TREE-TWINS).
   - e. A gate script absent from the tree is UNMEASURED and named; an absent CORE gate (`plugin test`, `test_ccr_release`:
     the 2.1.330 evidence floor, 39/0 and 24/24) refuses and restores policy.ts (V-COMPAT-AUTO-GATE-ABSENT).

## Out of scope (Owner-gated or separate)
Auto-releasing (the release itself stays a separate, laptop-side step even under item 5); a scheduled task or a SessionStart hook that runs `check` (a hook registration returns to the Owner); editing
`settings.json`; spending tokens without `--confirm`.

## Done gate
`python tools/test_ccr_compat_gate.py` exit 0, V-COMPAT-* gates, each driven from both poles on real shapes:
`check` COVERED and UNCOVERED against the real policy.ts shape and a mutant that drops the version; UNKNOWN when the
version or policy is unreadable; `reprobe` refuses without `--confirm`; `plan` refuses a verdict for another version,
a failing verdict and an INCONCLUSIVE required case; and a mutant `plan` that ignores the version must turn the gate red.
Plus the driver selftest (`ccr_compat_probe.py --selftest`, 13 checks) and `claude plugin validate mods/ccr-uz-probe`.
