# UKDL project level: USIE (Universal Social Intelligence Engine)

Scope: this project only. Family-level rules: `../ukdl-family-data-acquisition.md`. Universal: `../ukdl-universal.md`.

## Error to Immunity ledger (contract s21)
Chain: Incident -> Root cause -> Failure class -> Regression test -> Detector/guard -> Capture -> Generalisation -> Promotion.
"Cause" is VERIFIED only where a command reproduced it; otherwise marked INFERRED or UNKNOWN.

| # | Incident | Root cause | Class | Regression test / guard | Promotion |
|---|---|---|---|---|---|
| U1 | searx.be returned 200 to `format=json` (arming brief read it as working) | HTML anti-bot page served with 200 (VERIFIED, body read) | success signal without capability | certify classifies CHALLENGE/BAD_PAYLOAD; `tests/usie/test_providers.py` | family T-DA-1 |
| U2 | 34 public SearXNG instances, 0 usable | 429/403/418/non-JSON (VERIFIED, one probe each) | free-is-not-usable | certs `searxng_public` UNAVAILABLE, dated | universal T-FREE-IS-NOT-CHEAP-001 |
| U3 | FxTwitter negative control returned HTML 200, state stuck at OBSERVED | control used a small id the provider renders as HTML (VERIFIED) | control in the wrong shape | out-of-range id now yields JSON NOT_FOUND; VERIFIED | family T-DA-5 |
| U4 | Nitter/Jina first read DEGRADED | shutdown notice / 403 pages not recognised (VERIFIED) | blind classifier | marker detection -> OBSOLETE / UNAVAILABLE | family T-DA-1 |
| U5 | Flywheel cycle 1: 52/54 queries UNAVAILABLE | HTTP 429 RATE_LIMITED at the 1 req/s default (CYCLE-1-NOTE.md, from requests.jsonl); a 422 body "timeout/slow down" was also a rate limit | rate limit read as failure | cycle marked INVALID; HTTP 422 timeout/slow-down classified RATE_LIMITED (`http.py`, `test_resilience::test_422_timeout_slow_down_is_rate_limited_not_blocked`); RULE.json unchanged; cycle 2 with a larger interval | family T-DA-6, P-DA-5 |
| U6 | Items without usable identity broke a whole answer; off-target answers stored; bare id guessed its platform; corrupt cache entry/row crashed reads | missing guards at boundaries (VERIFIED by adversarial suite finding each) | boundary validation | `tests/usie/test_adversarial.py` (30 tests, 24 contract classes), `gate mutation` 8/8 killed | family P-DA-3, T-DA-7 |
| U7 | Concurrent writers: UNIQUE violations and "database is locked", intermittent | read-then-insert outside one transaction (VERIFIED by fix: `BEGIN IMMEDIATE`) | flaky concurrency | concurrency tests; ratchet transfer `atomic-check-then-write` | universal T-CHECK-THEN-WRITE-NEEDS-ONE-TRANSACTION-001 |
| U8 | Fresh agent: no way to print stored text; SKILL.md pointed at a missing HANDOFF.md | discoverability gaps (VERIFIED by the agent's report) | acquired is not intelligence | `show` command; reference fixed; `gate docs-runtime` | universal T-ACQUIRED-IS-NOT-INTELLIGENCE-001 |
| U9 | Harness H-1: four attempts to run the supervisor binding command were rejected | a PreToolUse hook rejects any shell command containing the word `bind` as an "unverifiable git operation" (message VERIFIED; the matching rule itself INFERRED, hook source not read) | guard matching a word instead of the operation | none possible in this repo (global harness file, HR-001); logged as OWNER item | Owner item |
| U10 | Background guard rejects edits in the shared checkout | by design: it forces a worktree (VERIFIED by the rejection message) | environment premise | work done in `.claude/worktrees/usie-build`, fast-forward into mission/usie | process |
| U11 | Docker socket permission denied, no `usie-searxng` container | user lacks docker group (VERIFIED) | resource blocked | provider `searxng_selfhosted` PENDING_AUTHORISATION, not bypassed | Owner item |
| U12 | A subagent saw hook text inside a tool result that looked like an instruction and ignored it | n/a (correct behaviour, 1 observation) | injection hygiene | recorded as candidate family trap T-DA-8; no detector written (nothing to detect: it behaved correctly) | candidate |
| U13 | Heredocs/multi-line shell rejected early in the campaign (STATE note) | harness behaviour in that epoch; later epochs used heredocs successfully (this epoch too) | harness | scripts written to files when rejected | UNKNOWN cause, not promoted |
| U14 | STATE.md frontmatter stale ("Phase 5 ready", 4/9) while GSD reports 8/9 | frontmatter not updated per phase | continuity | updated in Phase 9 | process |

## Project hard rules
- **H-USIE-1** No claim of global X search: X coverage is retrieval by id plus HN-linked discovery only (biased sample), stated in every export.
- **H-USIE-2** 0 EUR external. Paid providers stay PENDING_AUTHORISATION until the Owner authorises payment; zero requests meanwhile.
- **H-USIE-3** Authors are hashed and PII redacted at acquisition; handles never appear in exports.
- **H-USIE-4** Data cap 10 GB under `~/missions/usie-data`; containers only `usie-*`; Arctic Shift API only, never its dumps.
- **H-USIE-5** UDIE's real store is not written while mission m-b79c66b094d4 runs (D5, two writers forbidden).

## Project process rules
- Re-certify before relying on a certificate older than 7 days (`cli certify`), then `cli gate`.
- Commit the query-promotion RULE before a flywheel cycle; an INVALID cycle promotes nothing.
- Run `cli gate ratchet` and `python3 -m pytest -q tests/usie` before declaring a change done.

## Project traps
- A clean production run is 6 requests; the all-time ledger success rate is much lower (rate limits, blocks). Quote both.
- Votes are raw counts, not market size; platform bias and sampling limits travel with every export.
