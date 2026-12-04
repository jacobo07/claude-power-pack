---
phase: 08-production-reality
status: passed-with-limits
verified: 2026-12-02
---
# Phase 8 verification
Final done-gate (`UWRE_PROBE_TIMEOUT=900 python3 tools/uwre_done_gate.py --final --json`, default runs dir): DONE-WITH-LIMITS 29, VERIFIED 8, EXPERIMENTAL 3, FAIL 1, PENDING 0.
The single FAIL was UWRE-11: the probe (`tools/test_uwre_p5b.py`) needs truth runs fx2/fx2v, which live in `/home/kobii/missions/uwre-data/runs`, not in the default `~/.uwre/runs` (component tool printed `REFUSED: cannot open run fx2`; p5b 16/18 there). With `UWRE_RUNS=/home/kobii/missions/uwre-data/runs`: p5b 18/18, and the gate judge returns DONE-WITH-LIMITS for both UWRE-10 and UWRE-11. So the whole gate is closed (no PENDING, no FAIL) only with that variable set; the second run was done per item, not as one end-to-end gate run. Cause is environment, not a regression; the claims need the data dir by design.
Phase 8 gates: `tools/test_uwre_p8.py` 25/25. Limits: see EVIDENCE.md (UWRE-09/12 EXPERIMENTAL, VID-05/06/07/09 fail, holdouts for screenshot/video unregistered, width 375 blind).
Run for a clean gate: `UWRE_RUNS=/home/kobii/missions/uwre-data/runs UWRE_PROBE_TIMEOUT=900 python3 tools/uwre_done_gate.py --final`.
