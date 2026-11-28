# V1 receipt
Status: DONE

Verdict: FAIL:runaway. Run 1 (OFF) processed 457,404 tokens, above the 400K guard, so the canary stopped after 1 of 6 runs. Saving not measured. Answer matched ground truth (1/1). modes.json restored (sha ABSENT equals original). Evidence: vault/programs/ccr/evidence-v4-stage2-V1.md.
K7: packet gives no estimate; actual processed = 457,404 (canary run) + roughly 400k for this session's own ~25 calls (not measured precisely).
