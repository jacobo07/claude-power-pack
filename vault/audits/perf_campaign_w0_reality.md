# Perf campaign "va lento al crear" — Wave 0 reality (2026-11-22, pane 8fd6ace9)

Status: Wave 0 IN PROGRESS. Plan approved by Owner ("y"). Mission NOT armed (host admission RED).
Origin audit ref: main@ed9de300 (historical, not a restore target). HEAD at scan: b832860c.

## Host (OBSERVED, Win32 CIM)
- Free RAM 275 MB at 1st probe, 1563 MB at 2nd probe (of 32061 MB).
- 28 claude.exe. 17 are `--resume`; **12 of those started within 15:52-15:53** = one mass revival
  (pane restore), ~250-500 MB each. 9 FG, 2 BG (one live mission worker sid 98c7c873 + its parent).
- Owner cap (Session Cost Discipline #3): 2 parallel sessions. Observed: ~26 interactive.
- Symptom evidence: Glob one pattern timed out 20 s x2; `gsd_mission.py status` + 3-file Select-String > 90 s.
- Leading hypothesis H1 (OBSERVED correlation, causality NOT proven): perceived slowness is dominated by
  host memory starvation from concurrent/revived panes, not by any single hook.

## Mission state (OBSERVED, gsd_mission.py status)
- 44 missions flagged CODE DRIFT (last written by another build than 522cff4751bb).
- Economic incidents: m-74f5c958bfc6 (54.2M/55M), m-144eafe0ff5f (399M/400M), m-a006cafb31ca (estimate ratio, 80M).

## P-classification so far
- P04 CONFIRMED_ACTIVE: tools/verify_bench_all.py:151-156 uses `min(vals)` (rationale: additive spawn noise).
  Fix direction: keep min as "potential floor", add p50/p95 verdicts; do not delete min.
- P06 CONFIRMED_ACTIVE (design): tools/bench_all.py:5,39 regression = 15% vs the prior run only, no host-state equivalence.
- P01 PARTIAL: bench_all.py:16 says secondary metrics are not gated; primary-metric exit gating not yet read.
- P16, P17 CONFIRMED_ACTIVE (observed now): admission does not govern total host consumption.
- All other P-ids: UNKNOWN (not yet inspected).

## Owners located
tools/{bench_all,verify_bench_all,verify_spp,measure_hook_event,measure_session_start,session_autopsy,
token_corpus_audit,cost_to_completion,route_admission,resource_admission,work_class_profile,gsd_mission}.py;
modules/{trace_context,capability_runtime,fable_distillation}. UCR-CIF + Baseline Ratchet: location UNKNOWN.

## Next
1. Owner decides which revived panes to close (no process is killed without an explicit yes).
2. Re-probe RAM; arm only when resource_admission says GREEN (proposed floor 4 GB free).
3. Continue Wave 0: P01 exit path, locate UCR-CIF/Ratchet, read iteracion-avanzada-universal.txt, D1.
