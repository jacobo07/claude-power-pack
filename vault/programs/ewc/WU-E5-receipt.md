# WU-E5 receipt
Status: IN_PROGRESS
Stopped by the session budget breaker (55 calls vs estimate 20). Host is starved (node start 10-20 s, ~100 node procs), which drove the call count.

DONE, committed 05750915 (worktree C:\Users\User\Apps\wt_ewc):
- Step 1 M9: fault matrix in tools/test_ewc.py, `EWC_PASS=65/65` (run under USERPROFILE set; launch from PowerShell). Row 15 (token budget) is a recorded GAP: the Stop gate has no token-budget input, only max_cycles/max_hours. Rows 18 (covered by 13f), 16/17 covered as FM-16/17.
- Step 4 M11: TOKEN BUDGET section added to commands/ultra.md step 3 (canonical template per PREMISES). Plan-lint gate: none found by a targeted search (the repo-wide grep timed out); gap recorded, none invented.
- Step 2 (partial): tools/test_ewc_dispatch.py committed. Earlier result 4/7: HB1-HB3 failed because dispatcher gsd member has a 5000 ms critical timeout and node start alone is 10-20 s on this host (INCONCLUSIVE, not a logic fault). Timeout raised to 400 s; a rerun was NOT started (breaker). Output would go to %TEMP%\hb_run.txt.

NOT DONE: step 2 rerun + node hooks/tests/test-matcher-liveness.js; step 3 liveness (python modules/liveness/reachability.py); step 5 reviews (pp-code-reviewer then woz -> vault/programs/ewc/REVIEW-E5.md, scope git diff 696ce37a..HEAD); step 6 full re-run incl. node hooks/tests/run-all.js and tools/test_hook_boundary.py; step 7 latency n=5 before/after.

Next exact action: rerun `python tools/test_ewc_dispatch.py` when host load is lower (check node startup < 2 s first), then steps 3, 5, 6, 7 in order. Untracked vault/specs/salvage/ is not mine; do not commit it.
