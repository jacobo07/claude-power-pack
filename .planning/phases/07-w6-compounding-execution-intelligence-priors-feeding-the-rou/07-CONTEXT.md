# Phase 7: W6 Compounding execution intelligence -- priors feeding the router - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning
**Mode:** Unattended smart discuss (workflow.skip_discuss=true; worker epoch 15). Every answer is the recommended
option, derived from the approved plan `vault/plans/uaef-campaign-20261210.md` (W6 row, line 124; routing, lines
104-108) and from the phase 5 and phase 6 verifications. Reversible: `/gsd-discuss-phase 7` rewrites it.

<domain>
## Phase Boundary

W6 turns per-job telemetry into duration and resource priors that feed `modules/durable_job/router.py`, with
provenance and rollback. Learned priors never override authority or safety.

Done-gate (plan line 124): a prior predicts a held-out set better than the static default, or the result is
reported as not better. Both outcomes pass the phase. A fabricated or leaked evaluation does not.

Measured at discuss time: the real job store (`~/.claude/state/durable_jobs.sqlite3`) holds 0 jobs, 0 finished
attempts and 1 advice row. Store history alone cannot feed an evaluation today, so W6 adds a second real source
(D1).
</domain>

<decisions>
## Implementation Decisions

### D0 Carry-ins fixed first (wave 1, before any prior is learned)
- **Router class anchoring** (05-VERIFICATION warning 1): a class pattern matches a tool name anywhere after
  whitespace, so `echo npm audit` reads as `audit`. Priors are keyed by class, so a loose class pollutes every
  prior. Anchor each pattern to the command start or to a segment start after `&&`, `||`, `;` or `|`. Keep it in
  the regex subset shared by Python and JavaScript (the PreToolUse hook reads the same config). Add negative
  examples (`echo npm audit`, `grep pytest x`, `git commit -m "fix build"`) to the REGEX-PARITY gate.
- **Remote worker escape** (06-VERIFICATION W1): `job.py run --worker remote:x` on the inline path runs locally
  and then stops counting toward the local cap. Refuse a `remote:` worker on the inline path (exit 2 with a reason)
  and add gate V-DJ-REMOTE-NO-LOCAL-SLOT.
- Deferred to W7 (hardening, no effect on priors): 05 warning 3 (a global admit with a full cap writes no deferral
  event) and 06 W2-W4 (POSIX hard-timeout drill, cert link-failure precedence, `-`-led root segment).

### D1 Telemetry sources (both real, neither fabricated)
- **Store attempts:** finished attempts in the durable-job store (existing; `lease_expired` excluded, as in A3).
- **Transcript tool calls:** Bash and PowerShell tool calls mined from Claude Code session transcripts through the
  existing reader `tools/transcript_events.py`. Duration = tool_result timestamp minus the timestamp of the
  assistant record that carries the tool_use. Excluded: `run_in_background` calls (they return at once),
  interrupted calls, and calls with no paired result. This includes permission and hook latency; the report says
  so.
- Only commands that classify into a known class contribute. `unknown` never gets a prior: it keeps
  `unknown_default_s` and is never guessed long (A4).
- Privacy: no command text is stored or committed, only class, command sha256, duration, timestamp and a
  source id (a transcript basename, no path). Transcripts can hold secrets (HR-SECRET-002).

### D2 Prior storage, provenance and rollback
- Priors live in the durable-job store, in a new `prior` table: version, created_at, class, kind (`duration` or
  `resource`), value, n, statistic, train window, verdict and a provenance JSON. The provenance carries the source
  kinds, the source count, a sha256 over the sorted source ids, the estimator version, and the held-out result.
- A build writes a new version and never edits an old one. Exactly one version is active.
- `python tools/job.py priors build|show|eval|rollback` (`--json` on the read verbs). `rollback` makes the previous
  version active in one transaction; routing after a rollback equals routing under that version.
- Off switch: `CPP_DURABLE_JOB_PRIORS=off` ignores every prior. `CPP_DURABLE_JOB=off` still wins over everything.

### D3 How the router uses a prior
- Precedence for expected duration: store median with n >= 3 (existing, unchanged) > active, promoted prior >
  static class default. `inputs.expected_source` names it: `measured n=K`, `prior v<N> n=K`, or `static`.
- A prior changes only `expected_s`. It never touches the `off` or `durable-required` rules, the thresholds, the
  admission cap's CPU term, or the RAM floor. Gates pin each one.
- Only a prior whose held-out verdict is BETTER for its class is used. A NOT_BETTER or INSUFFICIENT prior is stored
  with its verdict and ignored by the router.

### D4 Held-out evaluation (the done-gate)
- Temporal split per class: the oldest 70% of samples train and the newest 30% test. Every test timestamp is later
  than every train timestamp. There is no shuffle, and a gate asserts the ordering.
- The prior is the train median. The static baseline is the class `default_s`.
- Two metrics on the test set: mean absolute error in log seconds, and modality agreement (the share of test samples
  where the modality chosen from the estimate equals the modality the actual duration warrants under the same
  thresholds).
- BETTER means a lower log-MAE and no lower modality agreement. A class with fewer than 5 test samples is
  INSUFFICIENT.
- The real run over this host's transcripts writes `.planning/phases/07-.../07-heldout.json`: per-class n, both
  metrics for prior and static, and the verdict. It contains no command text and no home paths. If no class is
  BETTER, the phase reports "not better" and still passes.

### D5 Resource priors (monotone-safe)
- The local adapter samples the child's peak RSS through psutil (installed, 7.2.2) at its existing poll points.
  It records the peak on the attempt row. When psutil is missing or a read fails, nothing is recorded; an absent
  peak is never 0.
- A resource prior is the per-class p90 of peak RSS in MB. It may only tighten admission:
  effective per_job_mb = max(configured per_job_mb, learned p90). It can never raise the cap.
- With no samples (today), the resource row reads INSUFFICIENT. That is honest, not a failure.

### D6 Gates and wiring
- New suite `tools/test_durable_job_priors.py` (V-DJ-PRIOR-*), covering: complete provenance; rollback restores the
  previous routing; the off switch; a prior cannot change `off`, `durable-required`, thresholds or the CPU cap;
  `unknown` never gets a prior; no train/test leakage; a NOT_BETTER prior is ignored; a resource prior only
  tightens; a transcript fixture with a background call, an interrupted call and an unpaired call excludes all three.
- Mutation drills, each turning the suite red: shuffle before the split (leakage), drop the promotion check (a
  NOT_BETTER prior used), and allow a learned per_job_mb below the configured one.
- `tools/job.py priors` reaches the new code from an ordinary path. Reachability must exit 0.
- Regression: dj, adapt, int, route, contract, remote and hook_boundary suites stay green.

### Claude's Discretion
- The table's exact columns, the estimator version string, the transcript scan window, and whether the eval verb
  re-runs on demand or only at build.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `modules/durable_job/router.py`: `expected_duration` (store median, `_MIN_SAMPLES`, `MEDIAN_WINDOW`), `classify`,
  `load_config`, `DEFAULTS`, and the `Route.inputs.expected_source` field.
- `modules/durable_job/admission.py`: `cap()` reads `per_job_mb` from the router config. The resource prior enters
  there and only through max().
- `modules/durable_job/store.py`: schema DDL (lines 86-138), `_tx`, `record_advice` / `advice_rows` as the pattern
  for a new table and its verbs.
- `tools/transcript_events.py`: `events_from_file`, `select_files`, `parse_ts`, `_tool_use_entries`,
  `_tool_result_entries`, and `redact`.
- `modules/durable_job/adapters/local.py`: the poll loop where the RSS sample goes.

### Established Patterns
- Suites are `tools/test_*.py` with V-* gate ids and mutation-drill module switches (`_ENFORCE_CAP`, `_MIN_SAMPLES`).
- An absent value is reported as absent and never read as 0 (A3).
- Plans run in the main thread, not through gsd-executor (STATE epoch 11/12).

### Integration Points
- `tools/job.py` (new `priors` verb), the liveness reachability registry, the PreToolUse hook (shares the class
  config, so the D0 anchoring fix must keep REGEX-PARITY green), and the W8 `tools/uaef_donegate.py` row (W6 = PASS
  when the held-out report exists and is honest, whether the verdict is BETTER or not better).
</code_context>

<specifics>
## Specific Ideas

- Launch findings (`vault/plans/uaef-launch-findings-20261210.md`): the fresh-floor re-measurement deferred from
  W2 (STATE epoch 7) is not a router prior. It stays with W7/W8 certification and is out of W6 scope.
- The 05 verification warning 2 (the hook path points into this worktree) stays a pre-merge item for W8.
</specifics>

<deferred>
## Deferred Ideas

- A PostToolUse hook that records actual Bash durations live: it would make priors compound without transcript
  mining, but it is a second settings.json registration (HR-001 class). Backlog, Owner decision.
- Priors for the remote adapter (GEX44 timings): too few samples. W7 can revisit.
</deferred>
