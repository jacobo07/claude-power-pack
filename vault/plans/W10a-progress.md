# W10a progress (session budget breaker tripped at 46 calls > 1.5 x 28; rotate with /kclear, then resume here)

Worktree: C:\Users\User\Apps\recon_work\wt_tennis_rf, dir tools\wros\binary\decomp\gex44\. NOTHING COMMITTED yet. No receipt written (Status not DONE).

## Done (uncommitted files)
- test_tennis_profile.py (RED gate; imports capsule_profile, tennis_inputs, calls CB.resolve_units(inp, profile=...)).
- capsule_profile.py (profile("resort"|"tennis"), active() via env KSR_CAPSULE_PROFILE, entity_id, ProfileRefused, TENNIS_DONORS, TENNIS_MODELS, tns_id).
- capsule_build.py edits APPLIED: constants from profile("resort"); default_inputs(profile); resolve_units(inp, profile) incl. unit_verdict; resolve_targets(..., profile) signature only.

## Edits that FAILED (breaker/anti-thrash) - redo in ONE Edit after a Read of capsule_build.py
1. resolve_targets: replace `if len(targets) != EXPECTED_TARGETS:` block with want_targets = (profile or _RES)["expected_targets"]; None -> CapsuleRefused TARGET_COUNT.
2. build(): add `profile=None` param; prof = profile or _RES; refuse set_current for non-resort (PROFILE_SET_CURRENT); default_inputs(prof);
   out_root default = custody.gex44_root() for resort else prof["f_root"]; resolve_units(inp, prof); resolve_targets(inp, idx, obj_dir, prof).
3. CLI: `--profile` (default resort), main passes profile=capsule_profile.profile(args.profile), catches ProfileRefused (exit 3).

## Remaining
- Write tennis_inputs.py: W3B_DONORS, W5A_FNS, write_inputs(dir, donors, models) -> dict of overrides (ledger, registry, donors, census, census_summary, rank, class_coverage, l0).
  Generate under profile f_factory (wst_tennis\w10\factory): ledger rows verdict "UNPROVEN" (entity tns:ADDR, name, preset O4p, flags from capsule_build.eval_presets, asm_unit from wst_tennis\w3\tennis_fns.json "unit", source_path, source_sha256, seq),
  registry rows keyed tns:ADDR with origin "ledger seq N", donors rows (donor_id tns:ADDR, best MATCH, family/template/shape_id copied from Resort DONORS.jsonl row of the Resort donor), L0 rows {id,module:"main",kind:FUNCTION,name,start}.
  Donor sources = Resort src (match_accel_factory\src\<sha>.c) with the symbol renamed fn_80012E88->fn_80209DD8 etc, written to w10\factory\src\<sha>.c; models = evidence\w5a\cand_fn_*.c (12 fns in capsule_profile.TENNIS_MODELS). Donor map: fn_80209DD8->main:80012E88, fn_802029B0->main:801C333C, fn_802047D0->main:8010C960.
- Thread the other 5 modules to capsule_profile.active(): candidate.py:44-49, pack_inputs.py:21-24, reproduce.py:33-35, propagate.py:125, sda_stub.py:91,113 (resort values must stay identical; test a3 checks).
- Run suites with C:\Program Files\Git\cmd on PATH: test_candidate (2 pre-existing failures V-CAND-OPERANDS-NORMALISED, V-SDA-PRECHECK-REAL), test_custody, test_reproduce, test_fanout_preconditions, test_capsule; record before/after counts (baseline BEFORE edits: use git stash-free approach = run in a clean `git worktree`-less copy or compare with HEAD checkout of the files in a temp dir).
- Build Tennis capsule locally: python -I capsule_build.py --profile tennis (no --set-current), record manifest path + sha256.
- Mutation drill on an isolated copy (tennis falls back to a Resort path; resort default changed) -> both RED.
- Receipt WU-W10a-receipt.md (Status: DONE), commit pathspec (git -C, Co-Authored-By line), PP commit for receipt. If still too big: continuation W10a-b per PROGRAMME.md step 4.
- Use PowerShell/Read/Edit tools only; Bash is hook-blocked for ls/git chains.
