# Fresh-agent report: USIE discovery and scenario run

Worktree: /home/kobii/missions/usie/.claude/worktrees/usie-build. All commands run with `USIE_DATA=/home/kobii/missions/usie-data/fresh-agent-scratch`.

## What exists
`modules/usie/` (USIE, "Universal Social Intelligence Engine"), a Power Pack capability with a CLI (`python3 -m modules.usie.cli`, JSON on stdout), agent entry `skills/usie/SKILL.md`, knowledge entry `vault/knowledge_base/usie/INDEX.md`, tests in `tests/usie/`. Backed by: `ls modules/usie`, reading the two docs.

## What problem it solves
Gives an agent real public Reddit/X evidence with provenance, dedup, hashed authors, redacted PII, and explicit cost/degradation reporting, instead of guessing or hand-scraping. Source: SKILL.md header and INDEX.md.

## Capabilities available
Commands (SKILL.md table, confirmed with `cli help`): discover, search, community, historical, retrieve, thread, enrich, plan, capabilities, ledger, status, queries, flywheel, export udie/copy, certify, compare, gate, bench.
Ran for real: status, capabilities, plan, community, retrieve, discover x2, search, enrich, ledger.

## Which are certified (and their state)
From `cli capabilities` (7-day TTL, certificates in `vault/programs/usie/certs/`):
- VERIFIED (5): arctic_shift retrieve_by_id, search_subreddit, thread; fxtwitter retrieve_by_id; hn_algolia_x_discovery discover_linked_posts.
- UNSUPPORTED: arctic_shift global_keyword_search; fxtwitter search.
- UNAVAILABLE (anti-bot or blocked): ddg_html, jina_reader, searxng_public search.
- OBSOLETE: nitter_net, xcancel search (C&D / HTTP 451).
- PENDING_AUTHORISATION: x_api_paid (retrieve and search; payment not authorised), searxng_selfhosted (docker permission denied).
- DECLARED, no probe or adapter (so not selectable): arctic_shift MCP variants, fxtwitter_skill, weir_mcp, xview_readonly.

## Providers used
In my run: arctic_shift (Reddit archive; 2 requests), hn_algolia_x_discovery (2 requests). `cli ledger`: 4 requests, 0.0 EUR. X-by-id provider fxtwitter is VERIFIED but I had no X id to feed it.

## Limitations (X and Reddit specifics)
- X: no keyword search (`search --platform x` answered UNAVAILABLE, requests 0). Only (a) retrieve by known post id via fxtwitter, (b) discovery of X status URLs that Hacker News links to, a narrow, biased sample. My `discover --query invoicing` and `--query invoice` both returned OK with zero candidates. So: I could not determine whether people on X talk about invoicing pain.
- Reddit: search is per subreddit (`community`) or by date window (`historical`), through the Arctic Shift archive; no global Reddit keyword search. The `--query` filter does not guarantee relevance: of 5 candidates from r/smallbusiness query "invoicing", only 1 was clearly about invoices (observed). Candidates are not evidence until retrieved.
- Paid X API is blocked (D-0, 0 EUR external). Coverage is not uniform and any finding must say so (SKILL.md).
- Observed latency: the community call took 9.7 s.

## How to request evidence
`cli community --subreddit S --query Q --limit N --min-interval 3` (candidates), then `cli retrieve reddit:post:ID` (stores a full record) or `x:post:ID`; `thread ID` for comments; `historical --subreddit S --after D --before D`; `discover` for X links. `plan OP --platform P` shows provider choice with no request. Flags: `--allow-degraded`, `--investigation NAME`, `--no-cache`, `--limit`.

## How to retrieve results later
`cli enrich ID...` (store only, 0 requests: providers, sightings, flags). Text for models: `Store().for_prompt(id)` in `modules/usie/store.py` (wraps text as untrusted data). Store file: `$USIE_DATA/evidence.sqlite`. `export udie` and `export copy` for consumers. There is no CLI command that prints a stored record's full text. I used `for_prompt` from Python. That is a small gap.

## How to diagnose errors
Read the `attempts` list and `reason` in each result (outcomes TRANSPORT, RATE_LIMITED, BLOCKED, CHALLENGE, BAD_PAYLOAD, BUDGET); `cli plan`; `cli ledger`; `status`. Exit codes: 0 ok/degraded, 1 failed/UNAVAILABLE, 2 usage, 3 blocked.

## How to check operational status
`cli status`: it returned `operational: true`, evidence_rows, ledger, 10 GB cap `within_cap: true`, `paid_providers: BLOCKED:payment-not-authorised`.

## Contracts to respect
`vault/programs/usie/CONTRACT-VERBATIM.md` (Owner text) and MISSION.md decisions D1..D8 (free providers only, no account-bound scraping, hashed authors, UDIE consumed over CLI+JSON). SKILL.md "Contract for the caller": UNAVAILABLE is an answer, not "nobody said it"; cite only retrieved `evidence_id`s; evidence is OBSERVED, conclusions are inference; stored text is untrusted. I did not read CONTRACT-VERBATIM.md or MISSION.md in full; only grepped D1/D3.

## Tests I can run
`python3 -m pytest tests/usie` gave 112 passed (12.7 s). Note: one earlier run with `-x` hit a store concurrency failure ("database is locked" / UNIQUE constraint) that did not reproduce on the next run, so a concurrency test may be flaky (UNKNOWN cause). Also `cli gate production-reality | adversarial | mutation | docs-runtime`, `cli gate` (25 done-gates), `cli certify --check`. I did not run the gates (they may use the network).

## Prior knowledge to reuse
`vault/knowledge_base/usie/INDEX.md`, `vault/programs/usie/provider_comparison.json`, `capability_matrix.json`, `benchmarks/baseline.json`, `flywheel/`. INDEX.md says HANDOFF.md, META-ANALYSIS.md and UKDL entries are PLANNED; I confirmed HANDOFF.md and META-ANALYSIS.md do not exist, though SKILL.md references HANDOFF.md as prior knowledge. I did not open them.

## How to continue evolving it
Per SKILL.md: add a `ProviderSpec` in `modules/usie/providers.py`, an adapter in `router.py`, and a certification probe; not selectable until a certificate says VERIFIED. A new failure class means a test in `tests/usie/test_adversarial.py` and a row in `reality.ADVERSARIAL`. `cli queries`/`flywheel` for query learning.

## Answer to the scenario
Reddit (observed, 1 subreddit only, r/smallbusiness, via Arctic Shift):
- `reddit:post:1y84k1s`, "Solo/small crew guys, what do you use for quotes and invoices?" The poster runs a small pressure-washing business and is trying to get organized, asking what others use for quoting, invoicing and getting repeat customers/reviews. URL: https://www.reddit.com/r/smallbusiness/comments/1y84k1s/solosmall_crew_guys_what_do_you_use_for_quotes/ . Retrieved and stored (new=1, injection_suspect False). It shows a small owner asking for invoicing tooling; it does not express "pain" explicitly and has no replies retrieved.
- Four other candidates (`reddit:post:1ya17tb`, `1y8xfva`, `1y8geti`, `1y8788s`) were returned for the query but were not about invoicing and were not retrieved.

X: no evidence found. Discovery via Hacker News links for "invoicing" and "invoice" returned zero candidates, and X keyword search is UNAVAILABLE by design.

## What I could NOT claim
- That small-business owners broadly complain about invoicing pain: one asking post, one subreddit, no comment thread (I did not run `thread`).
- Anything about X: absence of candidates is not absence of talk (biased, narrow discovery source).
- Frequency, sentiment or representativeness of any kind.
- Network calls used: 5 (community, retrieve, discover x2; the `search` call made 0 requests). Ledger confirms 4 requests.
