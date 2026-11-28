# WU-R3 -- C2c residual + readiness certificate (goal cp50-c2, root wt_cp50_c2)
Plan: vault/plans/cpx-control-plane-extinction-cp50-2026-10-11.md section 5 (R3). 3cf66819 already settled (799,548). Mission m-ae80353974b4 is HALTED: never re-arm.
1. Baseline-compare the 2 FAIL gates (fail only if worse than baseline).
2. Port W1 fa8aaf0; port trim (runner_lib.py:1472 shutil.copyfile -> trim_objdiff_report, PP patch 147115b0).
3. Output-budget admission: sum(.o + trimmed diff) + log ceiling <= 20,971,520 else NOT_READY:OUT_BUDGET.
4. Job-key exactly-once; rm_a prepare --first 1 --last 5; verify CURRENT_CAPSULE + TRIM_CALLS.
5. Replay the job-2 directory: it MUST refuse. Write readiness certificate vault/programs/cp50-c2/R3-certificate.md (W1 port, trim, budget, job-key, CURRENT_CAPSULE).
Done-check: certificate present and valid; replay refusal output in receipt.
Route: route-L.json.
Common: no Monitor, no waiting call, no Agent spawns, no GSD commands. Pathspec commits on feature/knowledge-acquisition (no push), message ends with the Co-Authored-By line from the commit attribution. Never tick a chain by hand. Receipt K7 row: estimate vs actual processed tokens. Receipt line 1 '# <ID> receipt', line 2 'Status: DONE'.
Receipt path: C:\Users\User\.claude\skills\claude-power-pack\vault\programs\cp50-c2\WU-R3-receipt.md


## Residual
Written by the steward for stopped mission m-69d6d47ce153. The programme chain may arm it (bounded residual re-arm); otherwise the Owner/coordinator does.
Continue from the work below; do not redo steps it already covers. Commit early.
- Partial receipt: C:\Users\User\.claude\skills\claude-power-pack\vault\programs\cp50-c2\WU-R3.md.partial.json
- RESUMPTION_FILE: none written by this mission
- Salvage: C:\Users\User\Apps\recon_work\wt_cp50_c2\vault\specs\salvage\m-69d6d47ce153
- Uncommitted in the tree (18): M .ksr_vault/_preserved/CLAUDE_md_pre_extraction.md; M .ksr_vault/context/GX_CRITICAL_RULES.md; M .ksr_vault/context/HARDWARE_RUNTIME.md; M .ksr_vault/context/INJECTION_RULES_V2.md; M .ksr_vault/context/PRD_POINTERS.md; M .ksr_vault/gates/LEVEL_10_COMPLETENESS.md; M .ksr_vault/gates/SUPREMACY_GATES.md; M .ksr_vault/laws/FORENSIC_REFLEX_ARC.md; M .ksr_vault/laws/N_LAWS_INDEX_FULL.md; M .ksr_vault/mistakes/MISTAKE_48_SCENEHOOK.md; M .ksr_vault/mistakes/PATRICIA_TREE_TRAP.md; M .ksr_vault/rules/RULE_084_NULL_GUARD.md; M .ksr_vault/rules/RULE_087_CANON_CITATION.md; M .ksr_vault/rules/RULE_088_FRAME_TRUTH.md; M .ksr_vault/standards/CODE_STANDARDS.md; M .ksr_vault/standards/PLAYABLE_STATE_DIRECTIVE.md; M .ksr_vault/standards/ROLES.md; ?? vault/specs/salvage/
