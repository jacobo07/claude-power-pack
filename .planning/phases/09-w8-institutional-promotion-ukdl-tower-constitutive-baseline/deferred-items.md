
## D-09-03-A: tools/test_tower_ratchet.py reads 21/22 before and after B2 (V-TRAT-REAL-CHAINS)

- Found by 09-03 Task 2 when running the tower suites that read the real generations before the live promotion. The suite
  printed `TOWER_RATCHET_PASS=21/22` on the commit before B2 and again on the commit after it; no other tower suite changed
  (select 15/15, checks 23/23, baseline_generations 16/16, family_baselines 20/20, tower_donegate 18/18).
- The red gate is `V-TRAT-REAL-CHAINS`: the web_surface chain reads `tampered: [3, 4, 5, 6, 7]` and four `CHECK_CHANGED`
  regressions at generation 9 (`web_surface-sec-xss-reflected`, `-hardcoded-secret`, `-vulnerable-dependency`,
  `-missing-authz`). The persistent_state chain is clean. It is a web_surface history matter, not caused by W8 and not touched.
- The donegate has no row for this suite, so the final table does not show it; the handoff Backlog records it.
andidate fix (one token, needs its own plan and the dj suites re-run): `ORDER BY at, rowid`.
- Effect on the donegate: `dj_remote` reads FAIL whenever the tick ties. Standalone runs of the same suite passed 33/33
  (2 of 2) after failing 32/33 under the donegate (2 of 2); the 09-01 measurement run (driver, same environment) passed.
- Owner: 09-03 (final run) must either land the fix first or report dj_remote honestly.

## D-09-01-B: cpp_gsd_long_routing reads 8/9 because the deployed command file is stale

- `tools/test_cpp_gsd_long_routing.py` gate `V-ROUTE-LIVE-COMMAND-IS-REPO-COMMAND` compares
  `~/.claude/commands/cpp-gsd-long.md` (14.1 KB) with the repo `commands/cpp-gsd-long.md` (14.7 KB). The repo copy has
  the 05-03 "Long commands inside a worker" section (11 lines) that the deployed copy lacks.
- The suite's own remedy is `Copy-Item commands/cpp-gsd-long.md ~/.claude/commands/cpp-gsd-long.md`. That writes the
  user's global command directory, which no plan authorizes; it is an OWNER_QUEUE item for the handoff (09-03).
- Effect: the `cpp_gsd_long_routing` row is FAIL (8/9) until the Owner deploys the file.

## D-09-01-C: run the donegate with native git first on PATH

- Three suites (`mission_continuity`, `gsd_mission`, `uaef_fixes`) read falsely red when `git` resolves to the MSYS build
  (`C:\msys64\usr\bin\git.EXE`): worktree paths print as `/c/Users/...` and `git status` shows a spurious
  `M vault/programs/uaef/baseline-X.json`. With `C:\Program Files\Git\cmd` first on PATH they read 38/38, 248/248, 8/8.
- The donegate does not rewrite PATH (the environment passes through unchanged). A FAIL row now carries a note when
  `git` on PATH is the MSYS build. The handoff must say: run the donegate from native PowerShell.
