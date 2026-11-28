# WU-D9 -- Ph9 synthesis probe (gated by D2 evidence)

Common brief: `D28-BRIEF.md`. Plan Ph9 ("only if Ph2 shows flag/codegen classes").

Step 0 (gate): read PP `evidence/d28/d2/near_match.json`. If no PARTIAL function has class FLAG/CODEGEN (or
SCHEDULING) with <= 16 insns, write the receipt `Status: DONE` with the line `NOT_ADMITTED: <counts per class>`
(NO_WORK is a result) and stop. If D8 is BLOCKED_HUMAN on jobs, this unit needs a job too: receipt
`Status: BLOCKED_HUMAN` naming "Owner: approve one GEX44 job for D28 Ph9" and stop.

If admitted and a job is approved:
1. For each admitted function (<= 16 insns): enumerate bounded source variants (operand order, temporaries,
   signedness, explicit casts; at most 32 variants per function) deterministically from its m2c output.
2. One job with all variants + 3 donor controls, W12 route, JOBS.md row BEFORE send.
3. Per function: first MATCHing variant (or none) and which variant dimension closed it. `synthesis.json`.
Receipt: `WU-D9-receipt.md`.


## Residual
Written by the steward for stopped mission m-01f9fc6e7b95. The programme chain may arm it (bounded residual re-arm); otherwise the Owner/coordinator does.
Continue from the work below; do not redo steps it already covers. Commit early.
- Partial receipt: C:\Users\User\.claude\skills\claude-power-pack\vault\programs\tennis-rf\WU-D9.md.partial.json
- RESUMPTION_FILE: none written by this mission
- Salvage: C:\Users\User\Apps\recon_work\wt_tennis_rf\vault\specs\salvage\m-01f9fc6e7b95
- Uncommitted in the tree (15): M RESUMPTION_FILE.md; ?? d2_scratch/; ?? vault/specs/salvage/m-3c94dbd588a1/; ?? vault/specs/salvage/m-54fb8e8f62d1/; ?? vault/specs/salvage/m-8efc5eeb569b/; ?? vault/specs/salvage/m-9cfd7e47ee67/; ?? vault/specs/salvage/m-9dc5e93dfdf7/; ?? vault/specs/salvage/m-b7ab43dcb063/; ?? vault/specs/salvage/m-bc94a142defd/; ?? vault/specs/salvage/m-be10c5cf2724/; ?? vault/specs/salvage/m-c759749e651e/; ?? vault/specs/salvage/m-c7df62888a14/; ?? vault/specs/salvage/m-e854ad27e947/; ?? vault/specs/salvage/m-eec63420b3cd/; ?? vault/specs/salvage/m-fc51844697f8/
