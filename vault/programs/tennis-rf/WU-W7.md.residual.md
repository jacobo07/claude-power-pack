# WU-W7 -- Families and novelty density over all 1,797 Tennis candidates (zero model calls on functions)

Common brief: `PROGRAMME.md`. Plan section 5 (W7). Needs W3 DONE (runs after W6 in the chain). Scripts only.

1. Features per function (from step0-3 artefacts + W3's m2c run extended to all 1,797, still no compile): masked
   shape hash (exact and loose), size, CFG block count, call targets, callers, data objects touched, controller-getter
   use (step3), unresolved-type and unk-field counts, Resort exact/loose donor and whether that donor is SRC PROVEN.
2. Families: cluster with at least two independent views agreeing (e.g. loose shape AND call-context); a singleton is
   a family of one. Report method, thresholds and a red control (shuffle features -> family structure collapses).
3. Outputs `measure/families.json` and a summary: family count, size distribution, recurrence (functions in families
   of >= 3), novelty density = independent families / functions, deterministic-eligible share (exact donor proven,
   or m2c-clean + family with a verified member from W5), model-needed share (the rest), and which W5 results
   validate or contradict the clustering.
4. Scope A closure: using step3's 50 getter callers + one level of argument propagation (D21 step 4), list the motion
   closure functions and how many families they span. State the closure definition used.
Receipt (write it to vault/programs/tennis-rf/WU-W7-receipt.md, Status line per PROGRAMME.md step 3; the chain reads only that file): the summary numbers with method, the Scope A closure count, commits.


## Residual
Written by the steward for stopped mission m-c02873d7a4cc. The programme chain may arm it (bounded residual re-arm); otherwise the Owner/coordinator does.
Continue from the work below; do not redo steps it already covers. Commit early.
- Partial receipt: C:\Users\User\.claude\skills\claude-power-pack\vault\programs\tennis-rf\WU-W7.md.partial.json
- RESUMPTION_FILE: none written by this mission
- Salvage: C:\Users\User\Apps\recon_work\wt_tennis_rf\vault\specs\salvage\m-c02873d7a4cc
- Uncommitted in the tree (2): M RESUMPTION_FILE.md; ?? vault/specs/salvage/
