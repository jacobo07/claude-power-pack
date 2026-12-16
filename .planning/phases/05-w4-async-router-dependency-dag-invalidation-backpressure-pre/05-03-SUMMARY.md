---
phase: 05-w4-async-router-dependency-dag-invalidation-backpressure-pre
plan: 03
status: complete
completed: 2026-12-11
commits: [095acdf6f, ded134f9c, cdb13414d]
covers: [D1, D2, D3, D4]
requirements: [UAEF-W4]
---

# 05-03 SUMMARY: PreToolUse advisory hook, registration, boundary test, reachability

## What landed
- **`hooks/durable_job_route_advisory.js` (D1):** a PreToolUse(Bash) advisory.
  - A node regex pre-filter reads the router config's class patterns. A command that matches no class exits
    without starting Python.
  - On a match it runs `python -m modules.durable_job.router --advise --json` and injects the returned text as
    additionalContext.
  - It never denies or asks and always exits 0. Every path fails open.
  - `CPP_DURABLE_JOB=off` silences it.
  - The text never quotes the command.
- **`modules/durable_job/router.py`:** `advise()` records an advice row for every advised call (D2), `main()`
  serves `--advise --json`, and the drill switch is `_RECORD_ADVICE`.
- **`modules/durable_job/store.py`:** an additive `advice` table (class, cmd sha256, modality, rule,
  already_background, expected_s, expected_source), plus `record_advice()`, `advice_rows()` and a
  `busy_timeout_s` constructor kwarg (the advisory uses 2 s). There is no schema-version change.
- **`commands/cpp-gsd-long.md`:** worker guidance to ask `python tools/job.py route --json -- <cmd>` before a
  long command (D4, path b).

## D3: the live registration (HR-001 class, authorized by vault/plans/uaef-campaign-20261210.md line 169)
The hook was registered through `tools/settings_merger.py register-pretool` only:
1. A dry run against a temp copy produced the diff below.
2. The live run printed
   `settings_merger: OK event=PreToolUse registered=C:/Users/User/.claude/skills/claude-power-pack/.claude/worktrees/uaef/hooks/durable_job_route_advisory.js backup=settings.json.bak-1796984735 PreToolUse_len=22->23`.
3. A re-run printed `settings_merger: already registered (...)` and exited 0.

**Backup:** `~/.claude/settings.json.bak-1796984735`. The diff is also committed as `05-03-settings.diff`:

```diff
--- settings.json (before)
+++ settings.json (after)
@@ -530,4 +530,14 @@
           }
         ]
+      },
+      {
+        "matcher": "Bash",
+        "hooks": [
+          {
+            "type": "command",
+            "command": "\"/c/Program Files/nodejs/node.exe\" \"C:/Users/User/.claude/skills/claude-power-pack/.claude/worktrees/uaef/hooks/durable_job_route_advisory.js\"",
+            "timeout": 10
+          }
+        ]
       }
     ],
```

**Undo** either way:
- restore `settings.json.bak-1796984735`;
- or delete the one PreToolUse entry that names `durable_job_route_advisory.js`.

The path points at this worktree, because the main tree lacks the module and merging is not authorized. If
the worktree is deleted, node exits non-zero on the missing script, and the harness treats that as a
non-blocking hook error. That case is accepted under T-05-12.

## Wired by name (registry entries removed because they are now REACHABLE)
| unit | via |
|---|---|
| durable_job/router | hooks/durable_job_route_advisory.js |
| durable_job/admission | tools/job.py |
| durable_job/store | tools/job.py |
| durable_job/procident | tools/job.py |
| durable_job/__init__ | tools/background_verifier_run.py |
| durable_job/integration | tools/background_verifier_run.py |

The six `durable_job/adapters/*` units are still unreached and stay PLANNED. Their notes no longer name W4: the
router advises a modality but does not pick an adapter, so the consumer is now W5 (the remote adapter and the
Orca contract) and the W7 replay.

## Evidence (epoch 12, 2026-12-11, this host)
- `python tools/test_durable_job_route.py` exit 0, **40/40**. This plan added:
  - HOOK-MATCH-ADVISES, HOOK-ALREADY-BACKGROUND, HOOK-NO-MATCH-NO-SPAWN, HOOK-SYNC-SILENT, HOOK-FAIL-OPEN
    (four poles), REGEX-PARITY (4 patterns × 16 commands, 11 matches) and HOOK-REGISTERED-REAL (node → python on
    the exact registered path). Together these are the done-gate's test of the real registered hook.
  - REACH;
  - drill MUT-ADVICE, caught.
- `test_hook_boundary.py` HOOK_PASS=7/7. `test_reachability.py` REACHABILITY_PASS=15/15.
  `python modules/liveness/reachability.py` exit 0.
- `test_durable_job.py` 23 passed, 0 failed. `test_durable_job_adapt.py` 30/30. `test_durable_job_int.py`
  24 passed, 0 failed.
- `python -I tools/prompt_antipattern_lint.py commands/cpp-gsd-long.md` exit 0.
- **Proof that a non-match starts no Python:** a `sitecustomize.py` marker sits on PYTHONPATH. `git status`
  leaves no marker. The pytest pole, a real spawn, writes it.

## Gaps stated
- **No carrier is pointed at `tools/job.py route` yet.** D4 mentions carriers. The two ordinary paths, the hook
  and `/cpp-gsd-long`, are what reach the router today (plan-checker info 5).
- **The hook advises on every matching Bash call in every session on this host**, and writes the advice rows
  into the default store `~/.claude/state/durable_jobs.sqlite3`.
- **V-DJ-ROUTE-HOOK-REGISTERED-REAL depends on this host's live settings.json.** Its FAIL message says so.
