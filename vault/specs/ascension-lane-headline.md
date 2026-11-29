---
covers: [ascension_headline, headline, TENNIS, FIFATC, KSR, reconstruction-percent]
tier: T2
owner_decisions: 2026-11-29 pane 71203ad2 (AskUserQuestion, all three recommended options)
---
# Ascension lane headline: % reconstructed, derived from the judge ledger

## Problem
The Owner asked for the % reconstructed per lane (2026-11-29). Objdiff lanes (FIFA, MKW, MKWLIB, WIIPARTY, WSR)
have `report.json`. The certificate lanes have no current number:
- KSR `tools/ksr_headline.py` (t1-campaign) is a hand-pinned list whose last component is S59K (2026-11-15). Every
  AGREE generation since then is missing from its 9,962 / 30,388.
- TENNIS and FIFATC have no headline instrument at all. TENNIS `evidence/frontier/counters.json` n=1,797 is a legacy t1
  cohort that the AGREE claims (1,961 new certs) already exceed.

## Owner decisions
1. TENNIS denominator = 12,237 function symbols of the Sports DOL (`fa0f39d8...`, census S428T `sports_fn_symbols`).
2. FIFATC denominator = cohort f41 (`build/f41/census_cohort.json`, 23,484 ids of RSO module 1), labelled
   "universe = cohort f41, not verified as the full module".
3. Only AGREE generations count. INCONCLUSIVE and DISAGREE add nothing.

## Rule
For lane L with product P:
- The verdict for a checkpoint is the LAST judge row for that checkpoint path (`@sha` stripped). AGREE is the only
  admitting verdict.
- Generation dir = dirname(checkpoint), resolved under P. Refused (never scanned): outside P, P itself, `evidence`,
  `evidence/ascension`.
- In each admitted dir, recursively, every `*.jsonl` row whose verdict field (`verdict`, or `status` for FIFATC) is
  exactly `CERTIFIED` is a candidate.
- The id is normalised per lane; rows from another binary are excluded and counted under `excluded`:
  - KSR: `id` = `main:ADDR` or `ADDR` -> `ADDR`; any other prefix is excluded.
  - TENNIS: `key` = `fa0f39d8:ADDR` -> `ADDR`; no key -> `dol_sha256` must start with `fa0f39d8` and `address`/`fn` gives
    ADDR; anything else is excluded (`unattributed`).
  - FIFATC: `id` = `1:ADDR`; any other module is excluded. Ids outside cohort f41 are counted but reported apart.
- Base: KSR adds the CERTIFIED ids of every component pinned in `ksr_headline.COMPONENTS` (Owner-approved). TENNIS
  legacy frontier is reported apart and NOT in the headline (its binary is not stated). FIFATC has no base.
- Headline = |distinct ids|. pct = 100 * headline / denominator. It is refused (not written) if headline > denominator.

## FIFA whole-module line (added 2026-11-29, Owner "haz todo eso")
`build/fifa/report.json` covers only its configured units (36,232 code bytes). The denominator is the code section of
`orig/fifaf.code.rso`, picked by content (most `blr` words) because the RSO exec bit is clear: section 1, 6,461,372 B
(30,254 blr, 19,594 `stwu r1`; the other sections hold none). Headline = objdiff `matched_code` / that size.
Refused if the report claims more bytes than the section holds.

## Never-do
- Never write inside a product tree (a dirty product tree parks the lane: MKW NOT_ELIGIBLE, 2026-11-29).
- Never edit receipts, the ledger, the autopilot, or `ksr_headline.py`.
- Never print a % for a lane whose denominator source is missing: report REFUSED with the reason.

## Delivery
- `tools/ascension_headline.py` + `tools/test_ascension_headline.py` in PP (laptop). Copy runs on GEX44 from
  `~/agora/ascension-headline/` (outside every product and the autopilot), output `headline.json` there.
- AC: tests drive both poles (counted vs excluded) for: duplicate ids, non-AGREE, later DISAGREE overriding AGREE,
  refused dirs, foreign binary, headline > denominator. Live run prints three lines and agrees with the KSR pinned
  base (headline >= 9,962).
- Rollback: delete the two tools and `~/agora/ascension-headline/`. Nothing else changes.
