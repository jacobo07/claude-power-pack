# UDIE knowledge (anonymised) -- index

UDIE is a demand-intelligence engine built in a private repository and distilled here without tenant data
(missions m-e0650db4b1cb and m-b79c66b094d4, 2026-11/12). Read in this order:

| Need | Read |
|---|---|
| What UDIE is, what was left out, the anonymisation map | `vault/programs/udie-distilled/README.md` |
| Reusable methods: done-contract, ranking, evidence ledger, simulation-is-not-evidence, pre-registration, X vs X-prime | `vault/programs/udie-distilled/FRAMEWORKS.md` |
| Aggregate results, incidents and what stayed UNKNOWN | `vault/programs/udie-distilled/RESULTS.md` |
| Lessons (TRAP / RULE / evidence), tagged by scope | `vault/programs/udie-distilled/LESSONS.md` |
| UKDL families distilled earlier from UDIE | `knowledge_vault/ukdl/ukdl-demand-research-family.md`, `ukdl-business-viability-family.md`, `ukdl-research-evidence-family.md`, gate `tools/demand_research_gate.py` |
| Social evidence for a demand investigation | `/usie` (`commands/usie.md`); UDIE consumed it through CLI/JSON |

Tools that came out of UDIE (generic, tested by `python tools/test_udie_distilled.py`, V-UDD-*):

- `tools/pii_redact.py` -- JSON-safe, idempotent email redaction; run it at acquisition, before storing or hashing.
- `tools/clean_history_branch.py` -- build and verify a new branch whose history carries no addresses, without
  rewriting any existing ref; `verify --src` also catches a clean branch built before the last commits.
- `tools/publication_leak_gate.py` -- run on anything distilled from private work before it enters this public repo.
  It needs a LOCAL denylist (`--denylist` or `PP_LEAK_DENYLIST`; never commit it). Without one the verdict is UNKNOWN.
