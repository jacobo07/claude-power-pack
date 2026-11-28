# D2A+ Replacement Systems Discovery — Post-IMF — FASE -2 Reality Scan + STOP #1

**Date:** 2026-07-17 · **Mode:** ULTRA-PLAN · **Status:** AWAITING OWNER APPROVAL (STOP #1)
**Predecessor:** `vault/plans/imf-corpus-2026-07-17.md` (IMF rejected, 10/11 domains DO_NOT_BUILD)

---

## 0. Taxonomy note (read first)

Your brief references "12 macrofamilias propuestas (A–L)" without listing them. No such list
exists earlier in this session or in any file found. Rather than guess blind on something that
would invalidate every downstream candidate if wrong, **this session synthesized A–L directly from
your own FASE -1 lens list** (14 gap-types → merged into 12 by combining capability+runtime and
temporal+repair, which are adjacent in every corpus that owns them). **Correct this now if you had
a different A–L in mind** — everything below is built on it.

| | Macrofamily | Source lens(es) |
|---|---|---|
| A | Runtime & Capability Proof | capability + runtime gaps |
| B | Economic/ROI Model | economic gaps |
| C | Causal Chain Demonstration | causal gaps |
| D | Governance & Accountability | governance gaps |
| E | Cross-Corpus Interoperability | cross-corpus gaps |
| F | Knowledge Transfer | transfer gaps |
| G | Temporal Decay & Repair | temporal + repair gaps |
| H | Adversarial/Security Testing | security gaps |
| I | Adoption & Usage Tracking | adoption gaps |
| J | Measurement Methodology | measurement gaps |
| K | Human-Agent Coordination | human coordination gaps |
| L | Institutional Evolution & Versioning | institutional evolution gaps |

---

## 1. Reality Scan Report — corpora read this session (content, not names)

Beyond the DAIF/SQI/FD/DRK/CO/graphify already read for the IMF audit, this pass added real
content from: `dataset_first/` (DFP, 7 files), `acis/` (3 files), `frontier_intelligence_os/`
(FIOS), `enforcement/` (SCS C92), `testing/`. Also newly catalogued (not previously listed by
Owner): **cdio** (design-quality gate, out of scope here), **duplicate_to_advantage** (the
*original* D2A doctrine — `d2a_fabric`/DAIF is its later EXTEND, same root law
`PR-DUPLICATE-TO-ADVANTAGE-001`).

---

## 2. Ownership Map — 12 macrofamilies, evidence-based

\# | Macrofamily | Owner on disk (evidence) | Coverage | Residual gap
---|---|---|---|---
A | Runtime & Capability Proof | SQI (12-state verdict ontology, Article Five) + ACIS (E2→E3 requires independent `prove()`/`attest()` re-derivation, `acis_00:51-54`) + DAIF-21 (self-audit instance) + enforcement P2 Done-Gate ("done is an artifact on disk, never an exit code") | **COVERED** | None found
B | Economic/ROI Model | CO-01 WU/MTok (session-level) + FIOS `token_irr.py` (asset/session-level: immediate_roi, reuse_multiplier, compound_roi, payback_tokens) + DFP citation-rate (proxy only, no formula) + FIOS `evolution_engine.py` (corpus-level, but a health/mutation *heuristic*, not a cost-vs-benefit number) | **PARTIAL** | **No formula converts a sealed corpus's build+maintain token cost into a worth/ROI verdict.** Confirmed absent in FIOS, DFP, and CO — checked directly, not inferred.
C | Causal Chain Demonstration | ACIS Part III (6 causally-separable effects, mandatory `causal_mechanism` schema field, `acis_00` II.1) | **COVERED** | None found
D | Governance & Accountability | DRK-07 (Governance Evolution & Authority) + ACIS No-Autopromotion Invariant (`acis_00:68-85`) | **COVERED** | None found
E | Cross-Corpus Interoperability | DAIF-04 Contract Fabric (DFP explicitly delegates here, `dfp_00` VII.7/VIII.5-8) | **COVERED** | None found
F | Knowledge Transfer | FD-04 six-lens transfer test + ACIS E5 cross-model portability proof | **COVERED** | None found
G | Temporal Decay & Repair | FD-04 `gold_freshness` gate + stale-gold→INCONCLUSIVE + re-curation queue (`fd_04:321-331,619-621,693`) + CO-06 aging eviction | **COVERED** | None found
H | Adversarial/Security Testing | Secret Firewall/URB/cascade_prevention (code+security only) + SQI Q3/Q4 adversarial pass (code/decision only) + enforcement (structural compliance only — Rule Compiler, Sweep Enforcer, Reference Linter, none refute a claim's truth) | **PARTIAL** | **No mechanism actively tries to refute a sealed KB dataset's epistemic claims.** SQI's own constitution admits this by name: "does not test and cannot test" adversarial properties (`sqi_00_constitution_v1.txt:62`) — a self-acknowledged, uncllosed gap.
I | Adoption & Usage Tracking | DFP citation-rate (corpora) + `modules/liveness/liveness_ledger.py` (LIVE/WIRED-BUT-SILENT/DRIFTED/ORPHANED, general wired components) | **COVERED** (thin: liveness isn't dataset-typed by name, but the mechanism generalizes) | None material
J | Measurement Methodology | DFP Part X (metric+countermetric pairing) + ACIS `falsifiers` field + IIC-07 Metric Authority folded into DAIF-03 by explicit prior Owner decision | **COVERED** | None found
K | Human-Agent Coordination | ACIS E3→E4 Owner-promotion gate + `owner_queue` (D4) | **COVERED** | None found
L | Institutional Evolution & Versioning | DFP Part VIII (amendment protocol) + ACIS `version` field + FD-07 flywheel + `evolution_engine` — already audited DO_NOT_BUILD as macrofamily "EC" in the 2026-07-12 IIC gate | **COVERED** | None found

**Tally: 10 of 12 macrofamilies fully COVERED. 2 (B, H) carry a confirmed, evidence-backed,
non-hypothetical residual gap** — both checked twice (once broad, once against the two most
plausible owners by name) before being allowed to survive to candidate generation.

---

## 3. Candidates (only for B and H — no padding to hit a target count)

Per your own trap `T-SYMMETRY-PARTS`, candidate count is not padded to reach any number. Two
macrofamilies survived; each gets the candidates its evidence actually supports.

### B — Economic/ROI Model

**Candidate B1 — Dataset ROI Ledger**

Q | Answer
---|---
1. Qué parte ya existe? | `token_irr.py`'s IRR formula (asset/session-level) + DFP's citation-rate signal (adoption-only, no cost side)
2. Qué limitación real permanece? | Neither prices a corpus's build-cost (construction tokens, from session/commit history) against its realized value (citation rate × downstream reuse × gate-invocation count) as one ratio
3. Qué nueva capacidad reforzaría ≥3 sistemas? | Would let DFP's sufficiency engine (dim. "cost of error", VI.2), the D2A verdict pipeline, and Owner review of `IMF_MASTER_MANIFEST`-style ledgers all cite one number instead of three proxies
4. Puede ser infraestructura compartida? | Yes — extends `token_irr.py` upward from asset-scope to corpus-scope; same formula shape, new aggregation level
5. Prueba / puente / compilador / observatorio en vez de nuevo corpus? | **Bridge**: a small compiler that reads FIOS's per-asset ledger + DFP's citation log and emits one corpus-level ratio. Not a KB dataset of Parts.
6. Efecto compuesto | Every future DFP sufficiency-engine call and every D2A verdict gets a real number instead of "citation rate, informally"
7. Cómo se demuestra en producción? | Run it against the 8 already-sealed corpora (DAIF, SQI, FD, DRK, CO, graphify, DFP, ACIS) and check the ranking matches Owner intuition (e.g., SQI/DAIF should rank above any corpus with zero downstream citations)
8. Owner correcto | FIOS (`token_irr.py` is already FIOS's; this is its natural extension), not a new corpus

**Verdict: THIN_EXTENSION of FIOS `token_irr.py`.** Not a dataset. If built, it is a ~200-400
line addition to `modules/frontier_intelligence/token_irr.py` plus a DFP citation-log reader,
proven against the 8 existing corpora before being trusted.

### H — Adversarial/Security Testing (dataset epistemic claims)

**Candidate H1 — Dataset Red-Team Protocol**

Q | Answer
---|---
1. Qué parte ya existe? | SQI's 12-state verdict ontology + Article Five (permanent learning from every failure) + the adversarial-pass *pattern* already used for Q3/Q4 code changes
2. Qué limitación real permanece? | That pattern has never been pointed at a sealed KB dataset's FINAL LAW / claimed mechanism to find a counter-example or a case where the claimed gate doesn't actually fire
3. Qué nueva capacidad reforzaría ≥3 sistemas? | Any corpus with a "Production Reality Gate" claim (DAIF, SQI itself, DFP, ACIS) could be tested against its own claim, not just trusted on prose
4. Puede ser infraestructura compartida? | Yes — reuses SQI's verdict ontology and Article Five artifact requirements verbatim; adds one new *trigger* (pointed at datasets), not a new ontology
5. Prueba / puente / compilador / observatorio en vez de nuevo corpus? | **Protocol + evaluator**, not a corpus: a defined procedure (spawn N adversarial agents per dataset, task = refute the FINAL LAW / find the case where the claimed gate is silent) plus a pass/fail write-back into SQI's existing Article Five artifact set
6. Efecto compuesto | Strengthens every sealed corpus's actual reliability, not just its internal consistency; feeds refutations into FD-03 (Insight Triage) as real learnings if a claim breaks
7. Cómo se demuestra en producción? | Run it against 2-3 already-sealed datasets first (e.g., DAIF-03's fidelity claim, SQI-02's Missing-Test-Hunter claim) and confirm it can surface a real counter-example, not just theater-pass everything
8. Owner correcto | SQI (Article Five already owns "permanent learning from every failure" — this is SQI's own admitted gap, closed inside SQI, not a sibling corpus)

**Verdict: THIN_EXTENSION of SQI (protocol + evaluator, not a new dataset).** SQI's own
constitution names this gap; closing it inside SQI (a new Part or sub-protocol) is the D2A+-correct
move, not standing up a parallel corpus.

---

## 4. Coverage Matrix (all 12 macrofamilies, one line each)

Macrofamily | Verdict
---|---
A Runtime & Capability Proof | DO_NOT_BUILD (COVERED — SQI + ACIS + enforcement)
B Economic/ROI Model | **THIN_EXTENSION** — extend FIOS `token_irr.py`, not a new corpus
C Causal Chain Demonstration | DO_NOT_BUILD (COVERED — ACIS)
D Governance & Accountability | DO_NOT_BUILD (COVERED — DRK-07 + ACIS)
E Cross-Corpus Interoperability | DO_NOT_BUILD (COVERED — DAIF-04)
F Knowledge Transfer | DO_NOT_BUILD (COVERED — FD-04 + ACIS)
G Temporal Decay & Repair | DO_NOT_BUILD (COVERED — FD-04 + CO-06)
H Adversarial/Security Testing | **THIN_EXTENSION** — extend SQI (protocol + evaluator), not a new corpus
I Adoption & Usage Tracking | DO_NOT_BUILD (COVERED — DFP + liveness_ledger)
J Measurement Methodology | DO_NOT_BUILD (COVERED — DFP Part X, folded per prior Owner decision)
K Human-Agent Coordination | DO_NOT_BUILD (COVERED — ACIS + owner_queue)
L Institutional Evolution & Versioning | DO_NOT_BUILD (COVERED — DFP Part VIII + prior IIC-gate verdict)

**Zero CREATE_NEW_DATASET verdicts. Zero CREATE_NEW_FAMILY verdicts.** Two THIN_EXTENSION verdicts,
both scoped as a code-level bridge/protocol inside an existing corpus, not new Parts, new
ontologies, or a new family name.

---

## 5. Gap Register (carried forward, unresolved by this pass)

- **IIC-06** (Guardian Fleet Engineering) — still no recorded disposition in `DAIF_CANONICAL_MAP.md`
  (carried from the IMF audit; unaffected by this pass).
- **CPP-IRCF** — still unaudited (carried from the IMF audit; unaffected by this pass).

---

## 6. Recommendation

**Do not create a new corpus, family, or "D2A+ Replacement System."** The reality scan confirms
your own prior — the gap is in whether existing knowledge functions, is proven, measured,
transferred, repaired, and compounds — not in missing doctrine. Of 12 macrofamilies, 10 are fully
owned already; the 2 with real residue (B, H) are each a small, bounded extension **inside** an
existing corpus (FIOS and SQI respectively), sized at roughly 200-400 lines of code / one new SQI
sub-protocol — not a dataset, not a family, not a STOP #2 portfolio exercise.

If you want either B1 or H1 built, that's a MICRO/MACRO-sized implementation task against FIOS or
SQI directly — no FASE -1 candidate generation, no STOP #2 scoring, no FASE 0 architecture, no
Parts. Those phases exist to size a *dataset*; neither candidate is one.

**Awaiting Owner decision. No FASE -1 candidate generation until this is resolved — the 110-seed
generation phase in your brief is moot given 10/12 macrofamilies already closed at STOP #1.**

---

## 7. BUILT (2026-07-17, post-approval)

Owner approved both B1 and H1. Both shipped as thin extensions, exactly as scoped — no dataset,
no family, no Parts.

- **B1**: `modules/frontier_intelligence/corpus_roi.py` — disk-sourced citation-density proxy
  (words, cross-corpus citation count, D1 liveness state, citations-per-1k-words ratio), feeds
  CO-12. Hermetic test `tools/test_corpus_roi.py`, 9/9 PASS, including a live run ranking all 8
  real sealed corpora (top: CO at 66.5 citations/1k words; bottom: DAIF at 0.28/1k).
- **H1**: `modules/sqi/redteam_protocol.py` — claim extraction (fixed mid-build to handle BOTH
  SQI's standalone-header and DAIF's inline FINAL LAW conventions — the first real run against
  DAIF-03 found 0 claims until this was generalized), structural artifact validation (SQI's own
  Article Five shape), append-only ledger. Hermetic test `tools/test_redteam_protocol.py`, 15/15
  PASS.
  - **Proven in production, not just structurally**: two real adversarial agents dispatched
    against real FINAL LAW claims. Result: **REDTEAM_REFUTED** on DAIF-03 Part I — DAIF-02 (the
    CIR fabric DAIF-03 claims to gate) has zero running code anywhere in the repo; the claim is
    vacuously true. Routed as a `trap`. **REDTEAM_SURVIVED** on SQI-02 Part I — the "independent
    census" claim was verified by live execution + independent Glob cross-check (114 == 114),
    with a noted caveat (recall, not independence, could degrade under a customized pytest
    config — not a counter-example in this repo). Routed as `dataset_part`. Both verdicts
    recorded at `vault/audits/sqi_redteam_ledger.jsonl`.

Neither corpus, family, nor UKDL entry was created — per scope. The DAIF-02/DAIF-03 finding is
flagged here as a candidate for a future UKDL trap entry (`routing_decision: trap`), not
auto-sealed — that is a separate governance action from shipping the protocol.
