# WU-W8b receipt
Status: DONE

Plan: `vault/plans/d21-tennis-token-budget-2026-10-12.md` (new; 10-10 and 10-11 kept). Arithmetic: `evidence/w8b/calc.py` (reproduces W8's 103/122 and 1,949/1,739 on W8 inputs). HANDOFF.md sections 1-3, 6-7 updated. `C3-FEED-W8.md` does not exist; not waited for. D8/D9 have no receipt (W8B-READY): no tournament rate; family discount stays U. Zero model work on functions; no GEX44 job.

## Scope A (M processed tokens; N = 50/50/100/160)
| | LOWER | P50 | P80 | P95 |
|---|---:|---:|---:|---:|
| Semantic lower bound | 2.0 (D) | | | |
| CURRENT-TOPOLOGY | 26 | 88 | 314 | 811 |
| COMPILED-LEARNING | 31 | 97 | 326 | 830 |
| W8 current / compiled | 31 / 44 | 103 / 122 | 351 / 376 | 883 / 918 |
Hard authority ~330M in 25-fn tranches; confidence LOW; not fundable in the 15.7M left (M).

## Scope B (1,797 fns; 263 class-1 deterministic, 1,522 unpriced model path)
| | LOWER | P50 | P80 | P95 |
|---|---:|---:|---:|---:|
| Semantic lower bound | 62.1 (D) | | | |
| CURRENT-TOPOLOGY | 383 | 1,956 | 4,719 | 8,335 |
| COMPILED-LEARNING (U) | 367 | 1,911 | 4,732 | 8,354 |
| W8 current / compiled | 394 / 339 | 1,949 / 1,739 | 4,633 / 4,383 | 8,053 / 8,088 |
No hard authority; confidence VERY LOW.
Inputs: W12 12/22 sent = 0.545 (Wilson95 0.347-0.731) (M); 0/12 without context (M W10c); classes 12/263/1,307/92/92/31 (M D3); c/s per model fn unchanged from W8 (H); tokens per verified fn UNKNOWN (ceiling 288k per MATCH, D).

## Admission: NOT YET (2 of 4)
A/A passes MET (jobs 1, 3 controls 3/3); >=20 verified fns with measured tokens NOT MET (12; tokens UNKNOWN); >=3-member family curve falls NOT MET (not run); >=20-insn discriminator MET n=1 (fn_8025C600, 22 insns).

## K7
W8b worker: goal-lineage lease L22 (cap 2,160,000) showed 750,000 open at the time of the spend read; final settled figure not available in-session (UNKNOWN). Programme: 84.29M used of 100M before this unit.
