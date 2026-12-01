# Phase 3: Certify the candidates - Context

**Gathered:** 2026-12-01
**Status:** Ready for planning

<domain>
## Phase Boundary

Certify every section-6 candidate (and better alternatives found) per capability on real behaviour, licence and terms, using the Phase 2 machinery (`modules/usie/certify.py`, `http.py`). Output: per-provider certificates under `vault/programs/usie/certs/`, `vault/programs/usie/provider_comparison.json`, a CLI (`certify`, `capabilities`, `gate`). Not in scope: evidence store (Phase 4), router (Phase 5).
</domain>

<decisions>
## Implementation Decisions

[auto] Selected all gray areas, recommended defaults.

- D3-1 Provider specs live in `modules/usie/providers.py` as data (ProviderSpec: id, upstream group, capabilities, probe callables with positive and negative controls). Reversibility: reversible.
- D3-2 Positive/negative controls use the measured facts in STATE.md and EVIDENCE.md: Arctic Shift (subreddit=smallbusiness 2015-12 returns id 3yyr4m; unknown id returns `{"data":[]}`); FxTwitter retrieval `/status/20`, its `/2/search` certified UNSUPPORTED (503 stated by provider); HN Algolia `x.com/status` URL discovery as account-free X discovery paired with FxTwitter retrieval.
- D3-3 Arctic Shift API and its two MCPs share one upstream group; counted once.
- D3-4 Known-dead on first contact, certified with dated evidence, not skipped: public SearXNG (0/34 usable -> UNAVAILABLE), DDG html (challenge), nitter.net (shutdown notice), xcancel (451), r.jina.ai on reddit (403). Self-hosted `usie-searxng`: docker permission denied -> BLOCKED:resource (record, no workaround).
- D3-5 Paid X APIs: BLOCKED:payment-not-authorised, no network call made. Decision D-0 EUR external.
- D3-6 Platform coverage: Reddit (Arctic Shift, historical), X (discovery via HN Algolia + retrieval via FxTwitter; no global search, stated), others only if a free legitimate path certifies; otherwise BLOCKED with reason.
- D3-7 Licence/terms recorded per provider as a field with source URL and fetch date; unverifiable terms are UNKNOWN, never assumed permissive.
- D3-8 Network is polite: ledgered, rate-bounded, no retries beyond class policy; bursts classified RATE_LIMITED. Data stays under ~/missions/usie-data (10 GB cap).
- D3-9 Evidence passes through `modules/usie/evidence.py` (hashed authors, PII redaction) before being saved.
- D3-10 Single entrypoint `python3 -m modules.usie.cli certify|capabilities|gate`; `gate` wraps donegate. Wiring into command/skill is Phase 5.

### Claude's Discretion
Probe request shapes, certificate JSON layout (must carry date, command, control results), test layout (offline fakes for unit tests; live probes only through the CLI).
</decisions>

<canonical_refs>
- vault/programs/usie/CONTRACT-VERBATIM.md (sections 6, 7, 26), vault/programs/usie/MISSION.md (D1..D8)
- .planning/workstreams/usie/phases/01-reality-scan/EVIDENCE.md, STATE.md measured facts
- modules/usie/certify.py, http.py, evidence.py
</canonical_refs>

<deferred>
- X global search via paid APIs (BLOCKED). Router, store, consumers: later phases.
</deferred>
