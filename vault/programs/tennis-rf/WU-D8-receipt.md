Status: PARTIAL (session budget breaker fired at 7 tool calls vs estimate 4; no draw, no send, no job used)

## Step 0
JOBS.md carries "Owner approved jobs 5-6 for D28 Ph8 (D8, one batch per pair of arms)". Gate passed. Rows 5 and 6 are still empty: nothing sent.

## Facts read (inputs for the next worker)
- D6: certified facts = 0; header unchanged (276 lint-clean of 1,797). So arm E (D4 dominators certified first) has nothing certified, and F (B+D+E) collapses to B+D. D4 red control FAILED (ranking is degree-driven), so E must be reported as EMPTY/INCONCLUSIVE, not run as a separate source.
- D3 `evidence/d28/d3/residuals.jsonl` (1,797 rows): fields `fn`, `distance` (0:12, 1:263, 2:1307, 3:92, 4:92, 5:31), `certified.motif_cover_insns`, `lint_clean`, `w12_verdict`. Use for the stratified draw (distance 1-3).
- Exclusion list for the draw: `evidence/w12/draw.json` (W12 draw), `evidence/w5a/` (W5a draw), plus functions named in D2-D7 attribution (D2 `causality.json`, D5/D6 variants, D7 dirty closures).
- Arm A history: W12 12/22 MATCH (O4p), W10c 0/12 without context; tokens 3,453,372/22 is a ceiling only.

## Not done
Held-out draw (40 fns, seed), per-arm candidate sources, JOBS.md rows 5-6, sends, `tournament.json`.

## Next exact action
1. In a fresh session, write `evidence/d28/d8/draw.py` (seeded, stratified by distance 1-3, excludes the sets above, never redraw) and run it on the laptop only if it loads residuals.jsonl (1.8 MB, fine) else on GEX44.
2. Build arm B/D sources on GEX44 by script; report E as empty (0 certified) and F = B+D.
3. Write JOBS.md rows 5 and 6 BEFORE send (two arms each + 3 donors), W12 route, read custody back.

## Plan delta
MDG 16, 19: not settled. Prediction (UNMEASURED): E adds no candidates over B because certified facts = 0.
