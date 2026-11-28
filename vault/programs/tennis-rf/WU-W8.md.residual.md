# WU-W8 -- C3 recompiled: Tennis Scope A and Scope B reforecast from measured capability

Common brief: `PROGRAMME.md`. Plan section 5 (W8). Needs W7 DONE. Iterate after the Scope A forecast and again after
Scope B.

Inputs: measure/records.jsonl, claims.jsonl, causal-ledger.json, families.json, W3 toolchain note, W4 disposition,
the old hypothesis file PP `vault/plans/d21-tennis-token-budget-2026-10-10.md` (47/215/755M; 434/1,927/4,640M).
1. Two forecasts per scope:
   - CURRENT-TOPOLOGY: measured cost per verified function under W5 as it ran x the scope's function count, plus fixed
     lines. This is the honest "do nothing more" number.
   - COMPILED-LEARNING: CAPEX (toolchain, transform, families, proof) once + per-family first-member cost + per-member
     marginal cost from the W5b curve + frontier long tail at the model-needed share + relink + WMOS + validation.
     If the curve did not fall, this forecast equals CURRENT-TOPOLOGY and says why.
2. For each: semantic lower bound, LOWER, P50, P80, P95, recommended hard authority, confidence, dominant drivers.
3. CAPEX (reusable: transform, certificate, lint, claim ledger, toolchain note) vs Tennis OPEX, with expected other
   beneficiaries (Resort CP50, other DOLs) and the share charged to Tennis.
4. Scope-B admission: ADMIT / NOT YET with the evidence (curve slope, recurrence, model-needed share, proof
   automation, context duplication). NOT YET is a valid answer; the scope stays.
5. Compare with the old hypothesis: what changed, why, what is measured vs inferred vs unproven savings.
Write `vault/plans/d21-tennis-token-budget-2026-10-11.md` (new file; keep the old one) with every figure tagged
M / D / H and its source. Receipt (write it to vault/programs/tennis-rf/WU-W8-receipt.md, Status line per PROGRAMME.md step 3; the chain reads only that file): the two scope tables and the admission line.

Oracle (Owner 2026-10-11, W10a-c): take compile-verified rates from WU-W10c-receipt.md and MEASURE.md with their n. If W10c recorded a FAIL, report FAIL; use UNKNOWN only for a layer it did not measure.


## Residual
Written by the steward for stopped mission m-b41537d4e9b2. The programme chain may arm it (bounded residual re-arm); otherwise the Owner/coordinator does.
Continue from the work below; do not redo steps it already covers. Commit early.
- Partial receipt: C:\Users\User\.claude\skills\claude-power-pack\vault\programs\tennis-rf\WU-W8.md.partial.json
- RESUMPTION_FILE: none written by this mission
- Salvage: C:\Users\User\Apps\recon_work\wt_tennis_rf\vault\specs\salvage\m-b41537d4e9b2
- Uncommitted in the tree (9): M RESUMPTION_FILE.md; M tools/wros/binary/decomp/gex44/candidate.py; M tools/wros/binary/decomp/gex44/capsule_build.py; M tools/wros/binary/decomp/gex44/pack_inputs.py; M tools/wros/binary/decomp/gex44/reproduce.py; M tools/wros/binary/decomp/gex44/test_capsule.py; ?? tools/wros/binary/decomp/gex44/capsule_profile.py; ?? tools/wros/binary/decomp/gex44/test_tennis_profile.py; ?? vault/specs/salvage/
