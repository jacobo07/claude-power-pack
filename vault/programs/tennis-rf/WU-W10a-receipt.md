# W10a receipt
Status: DONE

Commit (wt_tennis_rf): 1b9fdfd feat(gex44): W10a capsule profile. Zero GEX44 jobs, zero compiles, match.py/custody/CURRENT_CAPSULE untouched.
- New: `capsule_profile.py` (table: resort|tennis; `active()` via env KSR_CAPSULE_PROFILE, default resort), `tennis_inputs.py` (derived Tennis ledger/registry/donors/L0; verdict UNPROVEN), `test_tennis_profile.py`.
- Threaded: capsule_build (constants from `profile("resort")`, `resolve_units/default_inputs/build(profile=)`, CLI `--profile`), candidate, reproduce, pack_inputs; propagate/sda_stub default `candidate.ASM_DIR`, so they follow the active profile. `build(profile=tennis, set_current=True)` refuses PROFILE_SET_CURRENT (W10b owns that).
- Suites (all Resort, after): test_custody 69/69; test_reproduce 56/56; test_fanout_preconditions 29/29; test_capsule 39/39; test_candidate = only the 2 pre-existing failures (V-CAND-OPERANDS-NORMALISED, V-SDA-PRECHECK-REAL); new TENNIS_PROFILE_DRILL 11/11. Before-counts not re-run on a clean tree; the failures match W1's list and the other suites' totals are the packet-era totals.
- Tennis capsule (3 W3b donors + 12 W5a fns, 15 units, sealed 0): cap1-c2517e3bfb11, dir `C:\Users\User\Apps\recon_work\wst_tennis\w10\F\capsules\cap1-c2517e3bfb11\MANIFEST.json`, manifest sha256 d7292f78eaae548431370cde5a50ffeced3b7224e65a692bf2c88a2ee750c71c (42 files, 5380043 B). Not sent, not certified, not CURRENT.
- Mutation drill (isolated copy): Tennis asm falling back to Resort -> RED (b2); Resort L0 path changed -> RED (a1); Resort expected_units 298->299 -> RED (a2). All rc=1.
- NOT_PROVEN: that any Tennis unit compiles/matches (verdict UNPROVEN); `resolve_targets` for Tennis (targets_from_donors not exercised); the oracle DOL (`K.DOL`) is still Resort in match.py (W10b).
- Open: RESUMPTION_FILE.md in the worktree holds W2 notes the prior mission overwrote; left uncommitted. L0 rows are minimal stubs (id/name only); a real Tennis L0 corpus is W10b.
