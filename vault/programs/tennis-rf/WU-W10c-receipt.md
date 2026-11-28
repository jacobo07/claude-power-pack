# W10c receipt
Status: DONE

- Job 1 ksrmb-20261011-223128 (cap1-d3ae262b286b): W3b A/A PASS, 3/3 MATCH (objdiff 100, oracle2 MATCH).
- Job 2 ksrmb-20261011-233503 (build candidate-20261011T233329Z, certify READY inputs_hash cb1552ba...): 26 units (5 fns x 5 presets + 1 w5b_proto); 7 of 12 fns refused by source lint (UNK_FIELD) before send. Verdict: 0 MATCH, 0 PARTIAL, 26 BLOCKED (fn_801BD194 compile_error; fn_80203FEC, fn_8022621C, fn_80257978, fn_8025C600 BLOCKED_CONTEXT). Both jobs repatriated and judged.
- Verified rate table: det type repair 0/12 (n=12); model 0/12 (n=12, 0/26 units). Tokens/model calls UNKNOWN. Details in MEASURE.md; records appended to evidence/w5a/measure/records.jsonl.
- 2 of 4 Tennis jobs used; zero local compiles; no job 3.
- Custody read back: wst_tennis\w10\F\CURRENT_CAPSULE.json = cap1-d3ae262b286b; Resort (match_accel_factory) = cap1-bccaf88bf463; RF (recon_factory) = cap1-ba8a3cfe2822 (not touched by construction).
- Residual: BLOCKED_CONTEXT x4 needs Tennis context headers; UNK_FIELD x7 needs field typing; compile_error fn_801BD194 uncategorised.