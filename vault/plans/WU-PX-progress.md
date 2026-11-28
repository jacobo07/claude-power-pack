# WU-PX progress (PARTIAL, stopped by SESSION BUDGET BREAKER at 31 tool calls > 1.5 x 20)

Worktree: C:\Users\User\Apps\recon_work\wt_tennis_rf (branch as checked out). Tokens used so far: well under 1.0M.

## Done
- Step 1 (checkpoint met): commit 55dacad -- `tools/wros/binary/decomp/dossier.py` + 9 `dossiers/fn_*.json`
  (family_key = primary|subsignal|size delta; best source taken from highest match_percent ledger row; note 802128D4 best is the D9 `v_bool_var_init1` 60.625, not the 16.9 as-is).
- Step 2: commit 545e983 -- `gex44/candidate.py` `judge --l0 PATH`, `l0_absent()`, refusal `CAND_JUDGE=L0_ROW_ABSENT` (rc 2, nothing written);
  `gex44/test_candidate_l0.py` both poles PASS. Verdict logic unchanged. All 9 fns ARE in `wst_tennis\w10\factory\corpus\tennis_L0.jsonl` (the profile L0), so batch L0 = that file.

## Open points / facts for the next run
- Compiler sha on GEX44 = ledger compiler_sha256 (f54d5644...) OK. GEX44: 20 cores, 56 GB avail.
- BLOCKER for step 3: `/opt/ksr-decomp` is NOT writable by the ssh user (git clone and venv create both "Permission denied"). Needed: `id; ls -ld /opt/ksr-decomp; sudo -n true`. If no sudo, clone to `/home/kobii/ksr_stage/permuter` and `/home/kobii/ksr_stage/permuter-venv` instead and record the deviation (Owner path is a soft preference).
- ssh script gotcha: piping `Get-Content` from PowerShell prepends a BOM ("set: command not found"). Use the Bash tool `ssh gex44 bash -s < file` (needs `# bash-safe` marker) with a no-BOM LF file.
- Steps 3-6 not started: permuter admission, control fixture, routes, job 4 (JOBS.md row 4 must be rewritten BEFORE send), receipt `WU-PX-receipt.md`.
- Ledger summary: 136 rows (65 w10c_model, 31 d9_variant, 28 d8v2_armB, 12 w10c_donor). Donors exact_match: tns:802029B0, 802047D0, 80209DD8 (O4p). Source texts for any sha are in `F\jobs\*\task.json` units[].source_text (job ksrmb-20261012-171117 = jobs\candidate-20261012T170916Z).

## Next exact action
/kclear, resume WU-PX at step 3 with the writable-path check above.
