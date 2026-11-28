# R3b readiness certificate (cp50-c2, WU-R3b) -- supersedes R3-certificate.md for J3

VERDICT: READY

| Item | Result |
|---|---|
| prepare | `arm_a.py prepare --first 1 --last 5` -> ARM_A_PREPARED job=candidate-20261012T115157Z, capsule cap1-ba8a3cfe2822, units=50, functions=5, no_unit=none. Zero SOURCE_LINT findings (lint runs inside build_units; source_lint.py untouched). Nothing transported or sent |
| units prepared / excluded | 50 prepared (5 functions x 5 presets x 2 arms) / 0 excluded: main:80426354, 804263A4, 8042A4D0, 8044064C, 8044D4A8 |
| presets | all 5 functions are family CXX. Oracle match.py has no c++ preset, so each unit carries preset=null + flags_delta "<preset>: -lang c -> -lang c++ (CXX family)", only -lang changed: O2, O3, O4p, O4p_inline, O4s. Unknown family -> FAMILY_UNKNOWN refused. match.py not edited |
| types/fields | tools/wros/binary/decomp/arm_a_context.h built from R6 dossier Ghidra decompiles + DTK callees/SDA xrefs; passed to m2c --context and embedded in each unit source. No m2c output hand-edited |
| tests | test_arm_a 12/12 (new V-ARMA-CXX-PRESET, V-ARMA-UNKNOWN-FAMILY); test_fanout_preconditions 29/29 |
| output budget (measured) | 50 units x 262,144 trimmed diff = 13,107,200; .o upper bound = target .o size per unit (candidate .o of <=6,414-byte sources is far smaller) = 5,741,400; log reserve 65,536 (runner_lib OUT room); total 18,914,136 <= 20,971,520, headroom 2,057,384 |
| exactly-once guard | `_prior_send`/ALREADY_SENT present in stage.py (from 63946b5) |
| CURRENT_CAPSULE | cap1-ba8a3cfe2822 (manifest feaee0636c04794f63593a27bd5e14c58e53b850a1019e45edb932e5e3629aba) |
