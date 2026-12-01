# Phase 3 EVIDENCE: candidate certification (live, GEX44, 2026-12-01)

Command: `python3 -m modules.usie.cli certify` then `compare`. Certs: `vault/programs/usie/certs/*.json` (dated, with positive and negative control records). Comparison: `vault/programs/usie/provider_comparison.json`. TTL 7 days: after that every state reads UNKNOWN until re-certified.

| provider | capability states | repo licence (GitHub API) |
|---|---|---|
| arctic_shift | global_keyword_search=UNSUPPORTED, retrieve_by_id=VERIFIED, search_subreddit=VERIFIED, thread=VERIFIED | NONE-DECLARED |
| arctic_shift_mcp_brayanguinand | retrieve_by_id=DECLARED, search_subreddit=DECLARED | NONE-DECLARED |
| arctic_shift_mcp_second | retrieve_by_id=DECLARED, search_subreddit=DECLARED | NONE-DECLARED |
| ddg_html | search=UNAVAILABLE | - |
| fxtwitter | retrieve_by_id=VERIFIED, search=UNSUPPORTED | - |
| fxtwitter_skill | retrieve_by_id=DECLARED | MIT |
| hn_algolia_x_discovery | discover_linked_posts=VERIFIED | - |
| jina_reader | search=UNAVAILABLE | - |
| nitter_net | search=OBSOLETE | - |
| searxng_public | search=UNAVAILABLE | - |
| searxng_selfhosted | search=PENDING_AUTHORISATION | AGPL-3.0 |
| weir_mcp | search=DECLARED | MIT |
| x_api_paid | retrieve_by_id=PENDING_AUTHORISATION, search=PENDING_AUTHORISATION | - |
| xcancel | search=OBSOLETE | - |
| xview_readonly | retrieve_by_id=DECLARED | MIT |

## Success criteria
1. Per-capability verdict with positive control: every provider has a cert; VERIFIED ones (arctic_shift search_subreddit/retrieve_by_id/thread, fxtwitter retrieve_by_id, hn_algolia_x_discovery) carry positive AND negative control records.
2. Account-free path per platform: Reddit = Arctic Shift (historical archive, subreddit or author scoped; no global keyword search). X = discovery of X status URLs linked from Hacker News stories (narrow, biased sample) + FxTwitter retrieval by id. `gate path-per-platform` exit 0. X global/keyword search is NOT available: public SearXNG UNAVAILABLE, DDG html UNAVAILABLE (challenge), nitter OBSOLETE, xcancel OBSOLETE (451).
3. Paid X API: PENDING_AUTHORISATION with reason `BLOCKED:payment-not-authorised`; zero requests made (test asserts it).

## Caveats (instrument-before-claim)
- MCP wrappers, fxtwitter-skill, xview-readonly and weir-mcp are DECLARED only: not executed (no MCP client session; repo-level review only). Licence/activity come from the GitHub API; Arctic Shift and its MCP show NONE-DECLARED licence, so reuse of its code is not assumed (the service is used over its public API only).
- Two Arctic Shift MCPs count as one independent source; the second MCP is unidentified in the contract (placeholder spec named accordingly).
- First-pass FxTwitter negative control returned HTML for small ids (200), so it was OBSERVED; fixed by using an out-of-range id that returns JSON NOT_FOUND, then VERIFIED. Nitter/Jina first read DEGRADED; marker detection made them OBSOLETE/UNAVAILABLE.
- donegate G06 was passing on `capabilities` alone; tightened to also require skills/usie/SKILL.md (Phase 5).

## Owner items
- A `usie-searxng` container needs docker socket access (permission denied for this user). Not required for the contract's account-free paths; recorded, not bypassed.
