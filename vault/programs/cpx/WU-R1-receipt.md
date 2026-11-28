# WU-R1 receipt
Status: DONE

## Delivered
- `tools/rule_router.py`: `route(unit)` keys goal `cp50-c2` / root `wt_cp50_c2` to D21, D22, D23, D24, D26; streams the backlog line by line, keeps only those sections (cap 12 lines each, stops at the next `## D` heading). CLI: `python tools/rule_router.py --goal cp50-c2`. Missing backlog or absent row: returns what was found and appends to `vault/programs/cpx/rule_router.log`.
- `tools/test_rule_router.py`: RED first (ModuleNotFoundError), then `RR_PASS=7/7`: V-RR-SURFACE, -BOUNDED, -ROOT-KEY, -UNRELATED, -MISSING-SOFT, -MISSING-LOGGED, -ROW-ABSENT-LOGGED.
- Real backlog check: D21 at l.930 is the first row printed; the CLI only reads the requested sections.

## Canary drill (tools/mutation_drill.py, isolated copy, live file untouched)
- Drop D22 from the route: `MUTANT KILLED gate=V-RR-SURFACE`.
- Make a missing backlog raise: first run was UNJUDGED (the test crashed on the raise), so the test now catches the exception. Second run: `MUTANT KILLED gate=V-RR-MISSING-SOFT`.

## Commits (feature/knowledge-acquisition, no push)
- b2ddcf0f feat(cpx R1): rule router surfaces D21-D26 rows for cp50-c2 units + V-RR tests

## Open points
- The router is a library plus a CLI. It is not yet called from the arm path (`arm_a`/R3 packets). Wiring it belongs to R2 or R3, whichever touches arming. I did not edit gsd_x modules (out of this packet's scope).
- The worktree HEAD reported as `cpx/main`; the packet says feature/knowledge-acquisition. I committed on the worktree's current branch.

## K7
Estimate: not stated in the packet. Actual processed tokens: about 45k (about 20 calls, read-only except two new files).
