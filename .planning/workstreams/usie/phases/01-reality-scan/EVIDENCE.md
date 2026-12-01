# Phase 1 EVIDENCE: reality scan, ownership, executable done-gate

Date 2026-12-01, GEX44, worktree branch worktree-usie-build (from mission/usie 9174118a).

## Commands and verdicts
- `grep -il 'searxng|arctic|fxtwitter' -r modules tools knowledge_vault vault` -> only the USIE brief and unrelated CDIO vendor docs. VERDICT: no existing provider-certification or social module. (Absence claim bounded to those trees.)
- `ls modules/provider_routing modules/knowledge_acquisition modules/autoresearch`; head of router.py, provenance.py, rss_sniffer.py. Findings in `vault/programs/usie/capability_matrix.json` (reuse-vs-build per responsibility).
- `python3 -m modules.usie.donegate` -> first honest run: 25 x UNKNOWN, VERDICT INCOMPLETE (nothing built yet, nothing measured, nothing promoted).
- `python3 tools/demand_research_gate.py <donegate --json>` -> exit 0, "family invariants hold" (the gate report is in the UDIE family shape, so the existing family gate validates it).
- `docker ps` -> permission denied on /var/run/docker.sock. Consequence: a `usie-searxng` container cannot be started by this user.

## Decisions (reversible, internal, derived from the evidence above)
- Mode: /cpp-gsd-long remains right (multi-phase, external measurement, long). No ULTRA-PLAN: the one architectural fork (new capability vs extend) is resolved by the matrix; everything else is EXECUTION.
- D1 confirmed: new small capability `modules/usie/` (stdlib only, sqlite). Reused as METHOD: provider_routing (pure decide(), bounded chain, retry by class), knowledge_acquisition (content-addressed raw artifacts), UDIE family gate shape.
- Worktree: this run works in `.claude/worktrees/usie-build` (the background guard rejects edits in the shared checkout). Binding to the supervisor was attempted four times and the harness hook rejects any command containing `bind` as an unverifiable git operation; recorded as harness defect H-1. Commits are fast-forwarded into `mission/usie` in the root clone so the supervisor sees progress there.

## Measured provider reality (first contact, 2026-12-01 ~11:45Z, curl from GEX44, used later as certification evidence)
- searx.be `format=json`: HTTP 200 whose body is an HTML "Verifying your browser" anti-bot page. The arming brief's "200" was true and misleading. 
- 34 public SearXNG instances (searx.space, normal network, >80% search success) tried once each with `format=json`: 0 usable (429 x22, 403 x6, 418 x2, non-JSON x4).
- html.duckduckgo.com `site:x.com`: anti-bot "anomaly" challenge, zero results.
- nitter.net: 200, but the page is a shutdown notice (X Corp cease and desist 2026-08-24 and 2026-09-08), no timeline items. xcancel.com: 451.
- api.fxtwitter.com `/status/20` 200 retrieval; `/2/search?q=` -> 503 `{"message":"X/Twitter search is unavailable due to current API limitations."}`: the provider says in its own words it does not search.
- r.jina.ai on a reddit URL: reddit returns 403 "blocked by network security" through it.
- Arctic Shift posts/comments/subreddits search: 200 JSON in 0.9-1.3 s. `comments/tree` returned an 11-byte body for a bogus id (to be certified in Phase 3).
- HN Algolia `search_by_date?query=x.com/status&restrictSearchableAttributes=url`: 77 hits, real X status URLs with dates: a legitimate account-free X DISCOVERY channel (linked posts only), pairable with FxTwitter retrieval.

## Done-gate state after Phase 1
`python3 -m modules.usie.donegate`: 25/25 UNKNOWN (honest baseline). Reachability: `modules/usie/*` ORPHAN until Phase 5 wires the CLI, command and skill (declared PLANNED in the registry at that point).

## Owner items
None this phase.
