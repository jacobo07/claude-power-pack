# R3 readiness certificate (cp50-c2, WU-R3)

VERDICT: NOT_READY:PREPARE_REFUSED_SOURCE_LINT (the control plane is ready; the cohort units are not sendable)

| Item | Result |
|---|---|
| W1 port (fa8aaf0) | APPLIED to tree (git apply --ignore-whitespace; source_lint.py, test_fanout_preconditions.py new). test_fanout_preconditions 29/29 (needs git on PATH; 28/29 without) |
| trim (runner_lib.py:1472 -> trim_objdiff_report) | PRESENT, staged. Every kept diff <= DIFF_KEEP_MAX_BYTES 262,144. TRIM_CALLS: 2 call sites (1312, 1472) in runner_lib.py. Pre-trim evidence: job ksrmb-20261010-203003 return held 171,426,787 B of diff.json in 106 files |
| baseline compare | Changed-file gates: transport 42/42, custody 69/69, capsule 39/39, batch_local 74/74, reproduce 56/56 PASS. Remaining FAILs are in untouched files or worktree-missing inputs (test_runner_gates V-RUNNER-NO-CR: gex44_decomp_l1.sh holds CR, file not touched; test_candidate/test_contract/test_admission: .planning or dispatcher_patches files absent from this worktree; test_return_path 3, test_p2a 1, test_p3b 1: stale-receipt/real-vault inputs). No gate was made worse by the port. A strict HEAD-run baseline was not executed (session breaker) |
| output budget | NOT MEASURED: no unit set exists because prepare refused. Bound: units x (262,144 trimmed diff + .o, max small) + log ceiling <= 20,971,520. Receipt-side figure left open; admission must be rerun on the first prepared job. Declared NOT_READY:OUT_BUDGET until it is |
| job-key exactly-once | FOUND ABSENT, then ADDED: stage.send had no guard, replaying a sent job dir would have re-queued. Added `_prior_send` + result ALREADY_SENT (exit 17), checked before any remote call and without rewriting the original job_record.json |
| CURRENT_CAPSULE | cap1-ba8a3cfe2822, manifest feaee0636c04794f63593a27bd5e14c58e53b850a1019e45edb932e5e3629aba, unchanged by prepare |
| rm_a (arm_a.py) prepare --first 1 --last 5 | `ARM_A_REFUSED BuildRefused: SOURCE_LINT A-main_80426354-m2c-O2: UNRESOLVED_TYPE: ? used as a type; UNK_FIELD ->unkC4; LANG_C_ON_CXX: family CXX compiled with -lang c`. Nothing transported. Lint works as designed; the cohort's raw m2c text and its CXX preset need a fix before any job |
| replay of job-2 (candidate-20261011T071346Z, job ksrmb-20261011-094630) | REFUSED: `REPLAY_RESULT ALREADY_SENT exit 17 job dir candidate-20261011T071346Z already sent as ksrmb-20261011-094630` (fake Remote that raises on any call: no remote touched; job_record.json sha256 9714AAE4...BE2BB unchanged) |

Open points: (1) arm_a presets use -lang c for CXX units and m2c text keeps unresolved types: decide a CXX preset (-lang c++) and a stub/type header, or exclude those units. (2) Run the budget admission on the first job that prepares. (3) Stage.py RF_CURRENT_PHASE 3 -> 7 is an unstaged predecessor edit, committed here with the guard (phase 7 cap 4, 2 adds used).
