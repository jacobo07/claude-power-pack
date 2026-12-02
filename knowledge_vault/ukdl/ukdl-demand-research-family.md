# UKDL - Demand / Research family (inheritable core from UDIE)

Source: UDIE (geo-seo-os, branch worktree-udie-auto), distilled from `vault/knowledge_base/ukdl-udie.md`. Applies to any project that
estimates demand, ranks opportunities, learns from research or reports commercial outcomes. UDIE open item U-1 is CLOSED (2026-11-29):
reconciled against GEO-audit UKDL-demand-engine-2026-10-29 (PR-DE-01..05, T-DE-01..15, read in full; 0 duplicates). Overlaps are marked EXTENDS
below; do not restate the earlier entries. Renumber on collision with other families.

- HR-DEMAND-01 Unknown demand is never a number: UNKNOWN stays None; a measured zero is a different state; evidence quality never stands in for attractiveness.
- HR-DEMAND-02 Synthetic, templated and probe queries contribute 0 observed demand; an unlabelled or unknown seed source is refused.
- HR-DEMAND-03 No favourable economic claim without an economic metric AND attribution with confounders assessed; visibility is never economic.
- HR-DEMAND-04 One tenant's raw evidence and spend ledger are unreachable from another tenant; a foreign id fails closed.
- HR-DEMAND-06 (Phase 8) A business's public page is untrusted DATA: parse with a parser that ignores script/style/comments, fill only what the page states, never infer margin/capacity/budget (they stay UNKNOWN); only paths robots.txt allows.
- HR-DEMAND-05 A recommendation, hypothesis or prediction is never evidence; N copies of one story are one evidence.
- PR-DEMAND-01 A done-gate passes only through a checker that returned non-empty evidence; external blocks are named BLOCKED:<cause>; partial is never PASS.
- PR-DEMAND-03 (EXTENDS PR-DE-02, Phase 8) A paid call runs through the tenant's OWN ledger after a free credential read proves the credential; reserve worst case, settle with the provider-reported cost, read the cost back, grep that the secret is absent from repo, docs and outputs.
- PR-DEMAND-02 Benchmarks drive the failure pole, carry a positive control and mutants; missing guards are pinned as strict xfail, never skipped.
- T-DEMAND-01 First-seen-wins on conflicting sources hides the conflict; report CONFLICTING.
- T-DEMAND-02 A candidate source is not a verified source; ACTIVE needs primary-doc URLs and no UNVERIFIED field.
- T-DEMAND-03 (resolved for one tenant by an Owner-staged homepage) An unreachable site is BLOCKED:network, never "no business"; never invent a profile.
- T-DEMAND-04 (Phase 8) A white-label platform's catalogue prices are not the business's price or margin; leave the economic layers PARTIAL/UNKNOWN. T-DE-04 (visible text excludes script payloads) applies to the same page.
