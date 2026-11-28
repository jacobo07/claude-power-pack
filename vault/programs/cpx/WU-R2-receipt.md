# WU-R2 receipt
Status: DONE

## Delivered
- `tools/control_plane_pl.py`: `pnl()` (coordinator vs worker tokens per goal), `detect()` -> CONTROL_PLANE_TOKEN_INCIDENT when coordinator > cap (default 1.5M, absolute, no ratio gate; unreadable row = UNMEASURABLE), `filter_mission()`, `collect_state()` + `render_resumption()` (C2-RESUMPTION generated from goal state + receipt Status lines, deterministic). CLI: `detect --rows`, `resume --state --receipts`.
- `tools/gsd_mission.py status --mission <id|prefix>`: single-mission filter (3 lines). Checked live: m-ae80353974b4 returns 1 row, unknown prefix returns [].
- `tools/test_control_plane_pl.py`: CPP_PASS=9/9 incl. canary 37,527,020 vs 8,606,329 fires and 3b4f4757 (4,943,171 vs 1.5M) fires (over_cap 3,443,171).

## Generated C2-RESUMPTION vs 05d30d1a
Generated from a state JSON + gen3 receipts: 36 lines vs 31 in the manual doc; numstat 31/31 (full rewrite, structure differs: receipts table is derived, prose "why/next 3 actions" is now a `next` list in state). Numbers match: cap 14,000,000, used 8,606,329, remaining 5,393,671, 37,527,020 vs 8.6M. Not yet written over gen3/C2-RESUMPTION.md (state JSON has no persistent source yet).

## Commits (cpx/main worktree branch, no push)
- f890b426 feat(cpx R2): control-plane P&L, detector, status --mission, C2-RESUMPTION generator + V-CPP tests

## Meta-tax guard
R1+R2 well under 40% of P50; guard not triggered, full R2 scope done.

## Open points
- Detector and generator are not wired to a live token source (goal ledger) or a sweep; input is JSON. Wiring + mutation drill belong to a follow-up.
- A mid-run slip: a PowerShell Replace blanked tools/gsd_mission.py; restored via git checkout (own change only), then edited with Edit.
- Committed on worktree branch cpx/main, not feature/knowledge-acquisition (same as R1).

## K7
Estimate 1.9M P50; actual about 0.1M processed (small scope, no live wiring). Estimator overprices as K7 predicted.
