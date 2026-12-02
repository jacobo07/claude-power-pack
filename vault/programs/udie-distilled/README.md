# UDIE distilled: demand intelligence, anonymised

UDIE (Universal Demand Intelligence Engine) was built in a private repository. It finds business opportunities in
real demand evidence and ranks them. It starts from a business profile, collects observations from authorised sources,
stores them with their provenance, and produces a ranked, explainable list of opportunities. Each item names the
evidence behind it and what would change the verdict.

This folder keeps only the methods and the aggregate results, so they can be reused in other projects. It contains
no tenant data.

## The three layers

| Layer | What it adds | Gates |
|---|---|---|
| UDIE core | business profile, evidence ledger, source registry, query families, explainable ranking, consumer contract, expectation/outcome log | 21 original gates (the only ones that set the exit code) |
| BVSE (Business Viability Simulation Engine) | assumption map, deterministic economics, scenario lab, failure modes, experiment design, a prediction registry, and a simulation benchmark (Monte Carlo, agent-based, LLM-agent), all labelled SIMULATED | BVSE-01..22, reported beside the core gates and never counted in the exit code |
| SI (Signal Intelligence amendment) | public signal acquisition, Voice-of-Customer with literal quotes, temporal states, public-spending reading, need-to-experiment discovery, monitoring, knowledge index, incident register, X vs X-prime baseline comparison | SI-01..30, reported beside the others and never counted in the exit code |

Overall status, as the source itself states it: **PARTIALLY PROVEN.** The mechanisms are implemented and checked by
gates. The source makes no commercial, predictive or longitudinal claim.

## Files

- `FRAMEWORKS.md`: the reusable methods. Each one gives the problem it solves, the procedure, the verdict states and
  the failure it prevents.
- `RESULTS.md`: aggregate numbers only. Each number names its source file (paths relative to the source repo's
  `docs/udie/`). A missing value is written UNKNOWN, never 0.
- `LESSONS.md`: the institutional lessons (TRAP / RULE / evidence) from the three UKDL files, each tagged with its
  narrowest scope.

## Deliberately left out

- All tenant data: business profiles, seed lists, keywords, search queries, community lists, competitor names,
  homepages, domains, prices, margins.
- Raw and derived stores: run files, the LLM call ledger and cache, per-seed simulation results, signal and spending
  stores, monitor journals, and any personal data (the stored copies were redacted; see INC-006).
- Code. No code was copied from the source repository. Each method is described in prose so it can be reimplemented.
- Host names, user paths, branch names and commit hashes that point into the private repository. Mission ids are kept
  where they help trace a decision.
- Revenue, fees or prices of any client. Provider costs are kept with their units.

## Anonymisation map

| In the source | Written here |
|---|---|
| first real tenant | Tenant A (consumer vehicle leasing) |
| second real tenant | Tenant B (consumer travel services) |
| third business mentioned in the programme | Tenant C (law firm) |
| B2B context built from public hiring and procurement data | PP B2B (reusable infrastructure) |
| the remote machine that ran the missions | the execution host |
| a national public statistics source and an EU procurement journal | "a national statistics source", "a public procurement journal" |
| the market of the tenants | "a European market" |
| monitor watch names, signal-run topics | not reproduced ("a monitor watch") |

Public sources that are not tied to a tenant keep their generic names: news.ycombinator.com (HN), github.com,
reddit.com (blocked, so never acquired), and dataforseo.com as a paid provider.

## How to use this

1. Before building a demand, research or viability system, read `FRAMEWORKS.md` sections 1 (done-contract) and
   5 (simulation is never evidence).
2. Before claiming an improvement, follow sections 6 (pre-registration) and 7 (X vs X-prime). The motivating
   incidents are in `RESULTS.md`.
3. Check the lessons in `LESSONS.md` tagged `universal` before starting any acquisition or evaluation work.
