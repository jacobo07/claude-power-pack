# Crawl OS — STOP #1 Report (Corpus Boundary & Overlap Audit)

Date: 2026-07-19. Source: `Downloads/Dataset CrawlOS 1.txt` (verified read to EOF; one
`mcp_token=` URL present in the source, NOT copied here or anywhere else per
`T-CRAWLOS-TOKEN-IN-ARTIFACTS-001`).

## Method

Not a hand-written audit. Used the repo's own D2A engine
(`modules/duplicate_to_advantage/`), extended this session with a **Family Sizing Mode**
(`run_family()` / `--family-file`) so a proposed N-dataset family gets gap-mapped as a
batch instead of judged one dataset at a time by feel. Change is real, tested code:
`tools/test_duplicate_to_advantage.py` 25/25 (was 22, 3 new gates:
`V-D2A-FAMILY-DETECTS-FOLD`, `V-D2A-FAMILY-DETECTS-MERGE`, `V-D2A-FAMILY-FAILOPEN`).
Documented as a standing capability in `D2A_INDEX.md` — offered by default for any
3+-dataset proposal from now on.

## Verified facts (not assumed from CLAUDE.md prose)

- No existing system anywhere in `modules/` or `vault/knowledge_base/` owns general web
  acquisition, browser automation, evidence provenance objects, selector self-healing, or
  document normalization. The gap the source doc describes is real.
- `modules/deep-research/deep_research.py` (1,810 lines, git history shows "V1 PASS",
  "V2 PASS", "apex Research Axis sealed") already does recursive SERP-driven research →
  fetch → markdown → learnings extraction → cited report in `vault/research/`. Its own
  spec file (`vault/specs/deep-research-agent.md`) is STALE — still says
  `status: PASO-0, awaiting Accept before code`, weeks after the code shipped. Flagged as
  a documentation-debt finding, unrelated to Crawl OS.
- `modules/autoresearch/` (nightcrawler.py, rss_sniffer.py, youtube_firehose.py) is a
  real, scheduled acquisition system, narrowly scoped to RSS + YouTube polling.
- Neither was in the D2A `FAMILY_REGISTRY` before this session — the detector was
  structurally blind to them. Both added now (`DEEP-RESEARCH`, `AUTORESEARCH`).
- DAIF's claimed "292,276 words / 8 sealed datasets" (from CLAUDE.md) checks out exactly
  against `DAIF_INDEX.md` on disk.

## Family sizing — mechanical result

`d2a_engine.py --family-file` against the 20 proposed datasets (descriptions drawn from
the source doc's own §2/§12 language): **20 proposed → 15 recommended**, 5 FOLD, 0 MERGE.

| # | Dataset | Verdict | Folds into |
|---|---|---|---|
| 02 | Crawl Intent and Mission Compilation | FOLD (86%) | DRK-03 |
| 10 | Evidence Provenance and Integrity Fabric | FOLD (86%) | GK-04 |
| 15 | Cost, Performance and Resource Governance | FOLD (86%) | CO-01 |
| 17 | Evaluation, Benchmarks and Reality Gates | FOLD (95%) | DRK-03 |
| 18 | Claude Code Skills, MCP and Agent Interfaces | FOLD (86%) | FD-01 |

## Manual sanity check on the 5 FOLD verdicts (the detector is bag-of-words, not semantic)

The tool is real signal, not a rubber stamp — cross-checked each fold against what the
matched parent's index actually says it owns:

- **#15 → CO-01: HOLDS UP.** CO-01 is literally "Operating Economics / Cognitive
  Capital" (cost/budget/token/ledger/ROI). A Crawl Budget Governor is a domain instance
  of that same concern. Genuine fold — extend CO-01, don't reinvent cost governance.
- **#02 → DRK-03: LIKELY FALSE POSITIVE.** DRK-03 owns decision-review evidence
  sufficiency/confidence calibration. The description collided on the words "evidence"
  and "confidence" because a Mission Contract's own required *fields* are named
  `evidencias requeridas` / `nivel de confianza` in the source doc — different domain,
  same vocabulary. Recommend KEEP as its own dataset.
- **#17 → DRK-03: PARTIAL FALSE POSITIVE.** Same "evidence" collision. The 10 Production
  Reality Gates (was the page actually fetched, is content truncated, etc.) are
  crawl-specific QA, not general decision-review authority. Recommend KEEP, but the gates
  SHOULD cite DRK-03's evidence-burden vocabulary rather than inventing a parallel one
  (horizontal CONNECT, not FOLD).
- **#10 → GK-04: PARTIAL.** GK-04 genuinely owns provenance/confidence at the
  knowledge-graph *edge* level. Crawl OS's evidence objects (URL, redirect chain,
  content hash) are a different layer — external web evidence, not internal graph edges.
  Recommend KEEP as its own dataset, with an explicit interface to GK-04 (an Evidence
  Object gets written back as a typed GK-04 edge once institutionalized) rather than
  being subsumed by it.
- **#18 → FD-01: FALSE POSITIVE.** FD-01 (Fable Delta Extraction) is about extracting
  novelty from frontier model outputs. The collision is the word "extract" appearing in
  both "extract_dataset" (a Crawl OS skill name) and FD-01's "delta/extract/novelty"
  keywords. Different domain entirely. Recommend KEEP.

## Revised verdict

Mechanical: 15. Sanity-checked: **19 of 20 datasets are genuinely new** (only #15 Cost
Governance is a real fold into CO-01). This closes far less than the naive 20→15 reading
suggested — the tool caught one real duplicate and threw 4 false positives on generic
evidence/confidence/extract vocabulary. Recommend: 19 datasets, each declaring in its
contract a `does_not_own` line naming `DEEP-RESEARCH` / `AUTORESEARCH` / `CO-01` /
`GK-04` / `DRK-03` where noted above as compose-not-duplicate points, per the Fase 0
contract-first requirement already in the original prompt.

## Still open before Fase 1 (dataset writing) starts

1. Liveness commitment per dataset (Owner directive): each of the 19 datasets' contract
   must name the actual skill/agent/module that will consume it before content is
   written, per this repo's own Liveness Standard (156 previously-unreachable modules is
   the cited incident this rule exists to prevent). Not yet done — this is the next real
   step, not a formality to skip.
2. Final Owner sign-off on 19 vs. a different number, and on the CO-01/GK-04/DRK-03
   composition points above.
