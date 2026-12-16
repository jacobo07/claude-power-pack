---
phase: 07-w6-compounding-execution-intelligence-priors-feeding-the-rou
plan: 01
subsystem: durable_job router + admission + job CLI
tags: [uaef, w6, router, admission, carry-in]
requires: [06-VERIFICATION W1, 05-VERIFICATION warning 1]
provides: [anchored class keys for W6 priors, inline remote-worker refusal]
affects: [modules/durable_job/router.py, vault/config/durable-job-router.json, modules/durable_job/admission.py, tools/job.py]
key-files:
  modified:
    - modules/durable_job/router.py
    - vault/config/durable-job-router.json
    - modules/durable_job/admission.py
    - tools/job.py
    - tools/test_durable_job_route.py
    - tools/test_durable_job_remote.py
key-decisions:
  - "SEGMENT_HEAD exactly as planned; separators ^ && ; | newline; known limit (separator inside quotes) documented in the router docstring/comment and the config _doc"
  - "The new pole helpers live above the V-DJ-REMOTE-NO-LOCAL-SLOT gate because the suite's gate decorator runs a body at definition time"
metrics:
  plan_start_sha: dbf6dd657
  commits: [a8ed738b8, 172106705]
  completed: 2026-12-11
---

# 07-01 Summary: D0 carry-ins -- anchored router classes, inline `remote:` worker refused

Both carry-ins that would corrupt W6 are fixed and pinned before any prior is learned.

## What was built

**Task 1 (tracer, a8ed738b8): anchored classes.**
- `router.SEGMENT_HEAD` prefixes all four class patterns. A tool name counts only at a command segment head: the
  string start, `&&`, `;`, `|` (which also covers `||`) or a newline. Optional parts after the head: `&`, `NAME=value`
  assignments, `npx` / `uv run` / `poetry run`, and a head-token path.
- The config file's patterns were regenerated from `DEFAULTS` with `json.dumps` (no hand escaping). V-DJ-ROUTE-CONFIG-SYNC
  pins code and config as identical.
- An argv list is classified through `subprocess.list2cmdline`, so a spaced interpreter path stays one quoted head
  token. `command_sha256` still hashes the space-joined string (unchanged).
- New and extended gates:
  - V-DJ-ROUTE-ANCHOR: 6 negatives become `unknown` and 12 positives keep their class, under both the config file and
    in-code defaults. The spaced argv still reads `test-suite`. `job.py route -- echo npm audit` gives unknown/SYNC.
  - V-DJ-ROUTE-REGEX-PARITY: 34 commands, Python and JS agree, and no D0 negative matches any pattern in either.
  - V-DJ-ROUTE-HOOK-NO-MATCH-NO-SPAWN: `echo npm audit` starts no Python and writes no advice row;
    `cd x && python -m pytest -q` still does.

**Task 2 (172106705): inline `remote:` worker refused.**
- `admission.is_remote_worker(worker)` is now the one predicate. `admit()` uses it to skip remote workers, and
  `job.py cmd_run` uses it to refuse them inline. The refusal comes after the `--adapter remote` early return and
  before admission and claim: exit 2, a stderr line, and a JSON `error` (`refused`) with `--json`. The caller's worker
  string is not echoed.
- V-DJ-REMOTE-NO-LOCAL-SLOT now has four poles:
  - a remote RUNNING job frees the slot;
  - a local RUNNING job fills it;
  - an inline `remote:x` run is refused with rc 2, both in-process and as a real subprocess, with the job left QUEUED,
    0 attempts and no ADMITTED event;
  - an honest inline `job.py` run reaches SUCCEEDED.
- Drill V-DJ-REMOTE-MUT-INLINE-REMOTE-WORKER flips `job._REFUSE_REMOTE_WORKER_INLINE`, and the probe goes red (rc 0
  instead of 2).

## Verification (fresh runs, this epoch)

| Suite | Result |
|---|---|
| `python tools/test_durable_job_route.py` | 42/42, exit 0 |
| `python tools/test_durable_job_remote.py` | 29/29, exit 0 |
| `python tools/test_durable_job.py` | 23 passed, exit 0 |
| `python tools/test_durable_job_adapt.py` | 30/30, exit 0 |
| `python tools/test_durable_job_int.py` | 24 passed, exit 0 |
| `python tools/test_durable_job_contract.py` | 14/14, exit 0 |
| `python tools/test_hook_boundary.py` | 7/7, exit 0 |
| `python modules/liveness/reachability.py` | exit 0 |

Spot check before writing the gates: 20 commands classified as expected, 0 wrong
(job tmp `probe_anchor.py`).

Scope: `git diff --name-only dbf6dd657..HEAD` lists exactly the six frontmatter files. The only dirty paths are the
hook files `vault/progress.md` and `vault/knowledge_base/session_lessons.md`, plus the untracked `.pp-capabilities`
and `LEARNINGS_PENDING.md`, all left out on purpose as in earlier epochs.

## Deviations
- The helpers (`INLINE_ARGV`, `_inline_run`, `probe_inline_remote_worker`) sit above the NO-LOCAL-SLOT gate, not below
  it. The suite's `gate` decorator runs the body immediately, so the names must already exist. No behaviour changed.
- The plan-check I2 known-limit sentence was added both to the config `_doc` and to the router's SEGMENT_HEAD comment.

## Self-Check: PASSED
