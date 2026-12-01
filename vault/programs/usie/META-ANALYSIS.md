# USIE meta-analysis (contract s27), 2026-12-01

Every claim names its source. "Not measured" is said where it applies. Success -> Pattern -> Transfer Test -> Reusable
Capability -> Benchmark -> Baseline was applied: only patterns with a passing transfer test were promoted
(`baseline/dimensions.json`, `cli gate ratchet`: 11 promoted, 11 transfer tests; 4 candidates left unpromoted with reasons).

## Which initial assumptions were wrong
- "searx.be answers 200 so SearXNG works": the body was an anti-bot HTML page; 0 of 34 public instances were usable (Phase 1 EVIDENCE).
- "Arctic Shift searches Reddit": it requires a subreddit or author; global keyword search is not offered (certified UNSUPPORTED).
- "Nitter/xcancel are an X search path": shut down (C&D) and 451.
- "FxTwitter could search": its own 503 says it does not; it retrieves by id.
- The first FxTwitter negative control was invalid (HTML 200 for small ids).

## Providers
- Exceeded expectations: Arctic Shift API (3 VERIFIED capabilities, 0.9-1.3 s, no key) and HN Algolia as an account-free X discovery channel (real status URLs with dates).
- FxTwitter: reliable by-id retrieval, no search.
- Disappointed: every account-free X search route (public SearXNG, DDG html, jina, nitter, xcancel) and the MCP wrappers (DECLARED only: not executed, no MCP client session). Paid X APIs untouched by decision (0 EUR).
- Redundant: two Arctic Shift MCP wrappers (one upstream with the API); fxtwitter_skill duplicates FxTwitter retrieval.

## Evidence that changed decisions
Public-SearXNG 0/34 removed the self-hosted container as a requirement (and docker access was denied anyway); the cycle-1
429 evidence led to a larger per-host interval for cycle 2 (recommended in CYCLE-1-NOTE.md); the fresh agent changed the CLI (`show`) and the skill; Phase 8 concurrency failures
changed the store transaction.

## Resource use
- Operations that consumed without paying back: flywheel cycle 1 (54 queries, 52 UNAVAILABLE, 0 promoted, rate limit); repeated probes of dead public instances (one pass each, bounded).
- Highest ROI: the content-addressed query cache (repeat investigation = 0 requests, measured), per-capability certification (the router selects only VERIFIED capabilities, so the 12 providers without one are never chosen), and writing the done-gate before building (it turned 25 UNKNOWN into a worklist).
- Tokens: measured spend 30,496,158 of authority 240,000,000 at the last supervisor reading (2026-12-01T13:35:43Z, 12.7%). Not re-measured at this closing; the supervisor figure is authoritative.

## Failures by kind
- Architectural: partial items without identity (a store contract defect), read-then-insert race (transaction boundary), global search not in provider design.
- Institutional: a hook that matches the word `bind` (H-1) blocked the legitimate mission binding command four times; the lesson did not exist anywhere a worker would read it before the first attempt; a stale STATE.md frontmatter (4/9 while GSD reported 8/9); the supervisor measures progress where the mission is bound, so unbound work in a worktree is invisible until fast-forwarded.

## What transfers, what became deterministic
Transferable (proven by a transfer test on a foreign subject): certification with controls, blind-instrument rule, upstream
independence, freshness, canonical identity, acquisition-time hygiene, untrusted text as data, five-state done-gate, atomic
check-then-write, retrieval-based inheritance. Now deterministic: provider state, selection, failover, dedup, redaction, budget
enforcement, gate verdicts. Still needs model judgement: which query strategies yield relevant items (flywheel labels came from a
blind subagent: agreement 84.8% with the independent check on 33 items, lexical relevance undercounted: 4 vs 9), interpreting
what a social post means, and deciding when a source is legitimate to use.

## Human intervention that can go away
Per-provider hand certification (already automatic: `cli certify`); hand-enrolling knowledge files (now globbed); remembering the
done-gate commands (`cli gate`). Remaining human items: payment authorisation for paid X APIs, docker access for a self-hosted
SearXNG, global hook fix for the `bind` word, UDIE store write after its mission ends.

## Instructions that can leave future prompts
"Never claim X global search", "certify before use", "hash authors", "report degraded states": enforced by code and gates, so
the prompt may point at `skills/usie/SKILL.md` and `cli gate` instead of restating them.

## Power Pack systems that should evolve (proposals, not done: global files are Owner items)
1. The harness hook that rejects commands containing `bind` (fix to match the git operation, not the word).
2. Family baselines in `vault/tower/families` are a fixed list of seven web/game families; "data acquisition" has no generation
   (`family_baseline.py show data_acquisition` -> no generation). Adding the family there was not done: it touches the shared
   tower classification, so it is an OWNER DECISION below.
3. A first-class "provider certification" module outside USIE if a second consumer appears (today it lives in `modules/usie/certify.py`, domain-free).

## Marginal cost of a comparable future integration
Not measured against a baseline integration (none exists to compare). Measured proxies: a provider is one `ProviderSpec` plus
two probes (9 specs in 263 lines of `providers.py`, ~29 lines each); the whole product is 2,825 lines of Python and 130 tests
that run in 5 s; certification, selection, ledger, dedup, redaction and the done-gate are reused unchanged. The claim "cost fell"
is therefore PARTIALLY PROVEN: structure shows reuse, no stopwatch comparison was run.

## New integrity dimensions to inherit
The 11 promoted ones, with scope: see `baseline/dimensions.json` (PROJECT 1, FAMILY 5, UNIVERSAL 5). Candidates not promoted for lack of a transfer test: fallback correctness, budget/cost observability (no paid path ever ran), fresh-agent discoverability (second agent not run), mutation gate over a second system.
