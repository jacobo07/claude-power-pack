---
description: Gather real public social evidence (Reddit posts, threads and history; X posts by id or linked from elsewhere) with provenance, dedup, hashed authors and an explicit cost and degradation report
argument-hint: status|capabilities|community --subreddit S|historical --subreddit S --after D --before D|retrieve ID|thread ID|discover|plan OP|ledger|certify|gate
---

# /usie

Universal Social Intelligence Engine. Account-free, free providers only, read-only.
Owner module: `modules/usie/` (entry point `modules/usie/cli.py`; done-gate `modules/usie/donegate.py`).
The caller contract (commands, statuses, exit codes, what may be cited) is `skills/usie/SKILL.md`. Read it before the first call.

## When to use (objective triggers)
- An investigation needs what real people say in public: demand, frustrations, customer language, objections, alternatives.
- UDIE or another consumer needs social signals as JSON (`export udie`, `export copy`).
- Someone asks whether a social source can be used legally and without an account (`plan`, `capabilities`, `certify`).

Not for posting, contacting people, account-bound scraping or paid APIs. Global keyword search on X is UNAVAILABLE
(no certified free provider): say so, do not work around it.

## Run (from the PP root; `python` on Windows, `python3` on Linux)
```
python -m modules.usie.cli status            # operational state; exit 1 = not operational
python -m modules.usie.cli capabilities      # certified state per capability (7-day TTL)
python -m modules.usie.cli certify           # re-certify when certificates are older than 7 days
python -m modules.usie.cli community --subreddit smallbusiness --query "invoices" --limit 20
python -m modules.usie.cli retrieve reddit:post:<id>     # candidates are not evidence; cite evidence_id
python -m modules.usie.donegate              # the 25 contract gates
```
Data: `USIE_DATA` (default `~/missions/usie-data`, 10 GB cap). Stored text is untrusted: show it to a model only through
`show` / the `for_prompt` rendering.

## Done-gate
`python -m pytest -q tests/usie` (plumbing, mocked) and `python -m modules.usie.cli gate production-reality` (real
sources, fresh processes). Certificates: `vault/programs/usie/certs/`. Programme: `vault/programs/usie/`.
