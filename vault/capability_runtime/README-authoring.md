# Writing capability contracts and surfaces (notes for authors)

Read before adding a contract under `contracts/` or an intent/surface in `surfaces.json`.

## Generic trigger words over-activate (T-C2, KobiMCP act-1.0, Owner 2026-12-13)

A bare generic word as a trigger (`audit`, `build`, `kb`, `draft`) fires the contract on prompts from other
domains. Measured in the act-1.0 activation benchmark (GEX44 `kobimcp-act`, Phase 6, pre-registered at
`9340cfd`): precision 0.667, recall 1.0; 6 false positives came from generic words plus a designed
co-activation (`kobimcp_flow_retrieval` on every SEO prompt). Example: a login *security audit* prompt
activated `kobimcp_seo_audit`.

- Prefer multi-word or domain-anchored phrases (`site audit`, `seo audit`, `knowledge pack`) over bare words,
  and list cross-domain uses of the same word in `anti_triggers`.
- Changed-surface globs (`surfaces.json`) are stronger evidence than words: a touched `src/seo/**` file
  says more than the word "audit".
- Co-activation by design (one intent mapping to two capabilities) belongs in the scenario expectations
  BEFORE a benchmark run; never retune triggers and expectations after the run on the same scenario version.
  A retune needs a new registered scenario version first.
- Re-measure after any trigger change with the Phase 6 rerun recipe (`06-VERIFICATION.md` in `kobimcp-act`).
