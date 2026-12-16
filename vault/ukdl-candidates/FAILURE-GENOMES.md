# Failure genomes and analogous exposure (ACT-COMP-01)

Families from the Owner brief (XLVII). "Observed" = occurred in this mission with a commit or file as evidence. "Exposure scan" = where else the same shape could live in KobiMCP. No entry is claimed as prevented unless a test exists.

| Family | Observed here | Prevention that exists | Analogous exposure / gap |
|---|---|---|---|
| Existence confused with discovery | Phase 4 tools existed but no agent-facing router knew them until Phase 5 | Phase 5 surfaces.json + contracts (unapplied to shared CPP) | any new MCP tool: add a surfaces entry in the same change (not enforced) |
| Discovery confused with activation | No live-agent run; hook not wired | none | OPEN debt: phase5.patch apply + hook |
| Activation confused with consumption | search_intel_query returns data nothing consumes yet | status OK_UNVALIDATED | OPEN: no consumer proof |
| Available confused with applicable | Phase 6: precision 0.667, 6 false positives (`audit`, `build`, `kb`, flow co-activation) | none (not retuned, by design) | OPEN: needs a new registered scenario version, then tuning |
| Explicit prompt match confused with intent | Triggers are keyword based; N05 | intent + changed-surface in Phase 5 | partially mitigated |
| Automation confused with authorization | Phase 2 rejects indexnow_submit, installers | search_intel_query is read-only; no write tool added | any future write connector must be per-action gated |
| Composition confused with accumulation | flow_retrieval co-activates on every SEO prompt | dedupe in activation.py | not measured whether complementary |
| Knowledge storage confused with operational intelligence | FLOW pack retrievable via knowledge_search_all, no decision changes yet | recommendations cite pack items (Phase 4) | partly closed for seo_audit |
| Source authority confused with universal truth | FLOW is one author's methodology | zone/rights metadata on pack items | OPEN: no scope-bound check on citations |
| Documentation confused with executable contract | `phase5.patch` documented, unapplied; README says hook call but no hook | README states NOT wired | OPEN until applied and run |
| (extra, observed) Supervisor reading stale tree | Phase 6 reported missing while present | repository wins rule | verify bound worktree first |
