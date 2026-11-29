# Roadmap: Humanistic Copywriting & Pre-Sales Intelligence Engine — workstream `humanistic-copy`

Plan of record: Owner mission prompt 2026-11-29 (`/cpp-gsd-long`), distilled in `vault/programs/humanistic-copy/MISSION.md`.
READ THAT FILE FIRST in every phase: it carries the invariants and the done-gate contract (§28).
Prior input already on disk: `vault/research/2026-11-29_170321_deep-research-on-humanist-trust-building-marketing.md`
(+ `.ledger.json`) — a claim, not evidence, until its sources are graded in Phase 2.

Principle: EXTEND existing owners. BUILD only with a written reason why EXTEND/CONNECT fails. A stored dataset is not
operative knowledge; a score is not commercial evidence; UNKNOWN / INCONCLUSIVE / BLOCKED are never PASS.

## Operating constraints (every phase)

- Repo `C:\Users\User\.claude\skills\claude-power-pack`, branch `feature/knowledge-acquisition`. The tree is SHARED with other
  sessions and already dirty: commit by explicit pathspec only, never `git add -A`, never touch files you did not write.
  After each commit check `git log -1 --format=%s`. Do not push.
- Never edit `~/.claude/settings.json`, `~/.claude/CLAUDE.md`, `~/.claude/rules/` or credentials (HR-001). Where the baseline
  ratchet needs an always-loaded or global surface, write the proposed change into the phase EVIDENCE.md as an Owner item.
- No external effects: no deploy, no publishing, no emails/messages, no GSC indexing requests, no paid APIs. If
  `ANTHROPIC_API_KEY` would be needed for a step, record BLOCKED for that step and continue.
- External repos: inspect via `gh api` / web reading or a clone into a new empty directory under `C:\Users\User\Apps\_oss-intake\`;
  never execute their code unaudited; record licence before storing any distilled text; no wholesale vendoring.
- SEO/GEO decisions must cite the GEO-audit corpus SG-IDs (global rule `seo-geo-corpus-methodology`), graded E1-E2.
- Client data: use only data already in the estate and authorised for that client; keep client-specific facts out of
  generalisable stores; no cross-tenant reuse.
- Never ask the Owner mid-run: write the blocker into the phase EVIDENCE.md, mark the step BLOCKED/UNJUDGED, continue.
- Each phase ends with `phases/NN-*/EVIDENCE.md`: commands, exit codes, verdicts. Two identical failures -> change method.
- New module => `python modules/liveness/reachability.py` must not name it unreachable (wire, declare, or delete it).

## Phases

- [ ] **Phase 1: Reality scan and ownership** - inventory every existing copy/marketing/trust/demand/SEO-GEO/eval/retrieval capability with an owner and a works/disconnected/partial/doc-only/duplicate verdict; decide EXTEND vs BUILD per responsibility; write the executable done-gate commands
- [ ] **Phase 2: Knowledge acquisition and evidence grading** - verify the 10 OSS candidates plus better alternatives (licence, activity, real code, adopt/distil/reject); grade the humanist/trust literature and the 2026-11-29 deep research by evidence class into the existing knowledge owner
- [ ] **Phase 3: Business reality and claim-evidence contract** - business/customer/founder fact model with provenance and a claim ledger (evidence, validity, authorisation, dependents) with invalidation that finds affected content automatically; UNKNOWN preserved; generation cannot mint facts
- [ ] **Phase 4: Customer, trust, objection and angle intelligence** - evidence-backed needs/JTBD/objections/trust deficits and angle discovery (each angle with justification, audience, evidence, risk, confidence, outcome to validate); trust gaps map to business actions, not wording
- [ ] **Phase 5: Narrative generation and the autonomy guard** - claim-grounded copy across surfaces through the existing page/copy owners, plus a deterministic manipulation/autonomy detector (false scarcity, urgency, invented testimonials, simulated authority, hidden cost, dark patterns)
- [ ] **Phase 6: Humanistic Copy Score and Pre-Sales Decision Readiness** - multidimensional evaluator with non-compensable hard gates and per-dimension evidence; PSDR metric definitions with denominators, sources, windows, proxy vs observed; experiment design that refuses causal claims it cannot support
- [ ] **Phase 7: Active knowledge delivery and demand/SEO/GEO/AEO integration** - the right knowledge reaches the generating agent through PP's existing retrieval (traceable: what, why, source, version, misses); demand and search intent feed angles and uncertainties; with/without comparison on held-out cases
- [ ] **Phase 8: Benchmark factory, adversarial suite and Production Reality** - reproducible benchmark across business conditions (B2B/B2C, sparse/contradictory info, languages) and the six generation conditions; adversarial attacks on the real contract; one end-to-end run on a real authorised estate case from a fresh process
- [ ] **Phase 9: Flywheels, baseline ratchet and inheritance** - learning loops that cannot promote fiction (held-out sets, generator not sole judge, optimiser cannot edit acceptance); the new web/commercial completeness dimensions wired into the existing design/web done-gate so future builds receive them automatically; Fresh-Agent Test
- [ ] **Phase 10: UKDL, meta-analysis and handoff** - every incident through Incident->Immunity with a detector where viable; iteration-procedure adversarial review of the whole mission; two-layer handoff (MISSION.md §31) with PROVEN/OBSERVED/INFERRED/UNVERIFIED and the commercial empirical frontier

## Phase Details

### Phase 1: Reality scan and ownership
**Goal**: A verified world model so no later phase builds on an assumption or a duplicate.
**Depends on**: Nothing
**Requirements**: HC-01, HC-02
**Success Criteria** (what must be TRUE):
  1. `EVIDENCE.md` holds an inventory table (capability, path, owner, verdict, evidence file:line or command) covering at least:
     skills `copywriting`, `marketing-psychology`, `voz-jacobo`, `humanizer`, `generated-content-needs-an-evidence-gate`,
     `design-taste-frontend`, the CDIO agents and `modules/cdio`, the design router, GEO-audit corpus + engine, AKOS,
     prompt recall / JIT / graphify retrieval, demand/founder/customer intelligence modules (`cpp-founder-round`, any
     `demand*`), eval/benchmark infrastructure, the Construction Ratchet / Baseline Compiler owners (or NOT FOUND + searches run).
  2. Each of MISSION.md §10 A-I, §11, §14, §15, §19 has a named owner and an EXTEND / CONNECT / BUILD decision with reason.
  3. The executable done-gate for this milestone is written (exact commands, created in later phases) and recorded in REQUIREMENTS.md.
  4. Token budget recomputed from real scope and recorded in STATE.md.
**Plans**: TBD

### Phase 2: Knowledge acquisition and evidence grading
**Goal**: External and literature knowledge enters the existing knowledge owner graded, licensed and retrievable.
**Depends on**: Phase 1
**Requirements**: HC-03, HC-04
**Success Criteria** (what must be TRUE):
  1. Each OSS candidate and each discovered alternative has: exists?, licence, last activity, what it really implements, decision (adopt/integrate/adapt/distil/pattern/benchmark/reject) with reason.
  2. Distilled humanist/trust knowledge lives in the Phase-1 owner with evidence class, provenance, scope, date and contradictions per item; nothing graded above its source.
  3. No external code executed; licences recorded before any stored text.
**Plans**: TBD

### Phase 3: Business reality and claim-evidence contract
**Goal**: Every material claim traces to evidence and stale facts propagate to dependent content automatically.
**Depends on**: Phase 1
**Requirements**: HC-05, HC-06
**Success Criteria** (what must be TRUE):
  1. A claim ledger schema + implementation in the chosen owner, with tests driving both poles: backed claim passes, unbacked/expired/unauthorised claim blocks.
  2. Changing one fact (e.g. a price) lists every dependent content item without manual search — shown by a test.
  3. UNKNOWN survives every transform (tested); the generator path cannot write to the fact store.
**Plans**: TBD

### Phase 4: Customer, trust, objection and angle intelligence
**Goal**: Angles and trust work are derived from evidence about the business and its customers.
**Depends on**: Phase 2, Phase 3
**Requirements**: HC-07, HC-08
**Success Criteria** (what must be TRUE):
  1. From a real estate business fact file, the system emits ranked uncertainties/objections, trust deficits mapped to resolution mechanisms (incl. business actions), and angles each carrying the six required fields.
  2. Observed vs inferred is a field, and an inferred need never appears as observed (tested).
**Plans**: TBD

### Phase 5: Narrative generation and the autonomy guard
**Goal**: Copy generated through existing owners is claim-grounded and cannot ship manipulation.
**Depends on**: Phase 3, Phase 4
**Requirements**: HC-09, HC-10
**Success Criteria** (what must be TRUE):
  1. The autonomy/manipulation detector catches each attack class in a planted corpus and passes negative controls (honest urgency with a real deadline, real testimonial with provenance).
  2. Generated copy for at least two surfaces cites claim ids; an uncited material claim fails the gate.
**Plans**: TBD

### Phase 6: Humanistic Copy Score and Pre-Sales Decision Readiness
**Goal**: A calibratable evaluator whose hard gates cannot be outweighed, and PSDR metrics a business can actually collect.
**Depends on**: Phase 5
**Requirements**: HC-11, HC-12
**Success Criteria** (what must be TRUE):
  1. Score emits per-dimension result, justification, evidence, uncertainty, unbacked claims, diff vs previous; a page with an invented testimonial fails regardless of other dimensions (tested); zero assessed dimensions => ABSTAIN, never a number.
  2. PSDR spec lists each metric with denominator, source, window, segmentation, proxy/observed label and a falsifier; labels LLM-judged vs human vs commercial evidence.
**Plans**: TBD

### Phase 7: Active knowledge delivery and demand/SEO/GEO/AEO integration
**Goal**: Agents receive the relevant knowledge automatically, and it measurably changes their output.
**Depends on**: Phase 2, Phase 6
**Requirements**: HC-13, HC-14
**Success Criteria** (what must be TRUE):
  1. A delivery trace shows for a run: items received, why, source, version, and known misses.
  2. With vs without delivery on held-out cases, scored by the Phase-6 evaluator plus a second independent judge; result reported as measured, including if no difference.
  3. Demand/search intent from existing owners feeds uncertainties and angles in one real case; corpus SG-IDs cited.
**Plans**: TBD

### Phase 8: Benchmark factory, adversarial suite and Production Reality
**Goal**: Reproducible proof the capability is superior to baseline under stated conditions, and that it holds under attack.
**Depends on**: Phase 7
**Requirements**: HC-15, HC-16
**Success Criteria** (what must be TRUE):
  1. One command runs the benchmark and writes a reproducible report (cases, conditions, cost, time, scores, errors).
  2. Adversarial suite covers MISSION.md §21 attack list; each attack has an expected verdict and is driven from both poles.
  3. A full real flow (ingest -> retrieval -> angles -> generation -> claim check -> eval -> persistence -> consumer) runs from a fresh process on a real authorised case; Viajes Tenant B only if real authorised data exists (else recorded and another case used).
**Plans**: TBD

### Phase 9: Flywheels, baseline ratchet and inheritance
**Goal**: Future web/commercial builds inherit the capability without the Owner re-explaining it.
**Depends on**: Phase 8
**Requirements**: HC-17, HC-18
**Success Criteria** (what must be TRUE):
  1. Each flywheel has objective, budget, metric, stop rule, thrash detection, regression control; a test proves a fictional result cannot be promoted.
  2. The completeness dimensions are wired into the existing design/web done-gate (or its router) so a new web build triggers them; global-surface changes listed as Owner items if HR-001 forbids them.
  3. Fresh-Agent Test: a fresh `claude -p` (or subagent with no conversation context) given only "build copy for business X" discovers and runs the capability; transcript evidence recorded.
**Plans**: TBD

### Phase 10: UKDL, meta-analysis and handoff
**Goal**: The mission's errors become prevention and the next session can resume from files alone.
**Depends on**: Phase 9
**Requirements**: HC-19, HC-20
**Success Criteria** (what must be TRUE):
  1. UKDL entries (HR/PR/Trap) for every non-trivial incident, each with a detector or test where viable.
  2. Meta-analysis per MISSION.md §30 written; final handoff per §31 in `phases/10-*/HANDOFF.md`; the full done-gate command list run with real exit codes.
**Plans**: TBD

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Reality scan and ownership | 0/0 | Not started | - |
| 2. Knowledge acquisition and evidence grading | 0/0 | Not started | - |
| 3. Business reality and claim-evidence contract | 0/0 | Not started | - |
| 4. Customer, trust, objection and angle intelligence | 0/0 | Not started | - |
| 5. Narrative generation and the autonomy guard | 0/0 | Not started | - |
| 6. Humanistic Copy Score and PSDR | 0/0 | Not started | - |
| 7. Active knowledge delivery and demand/SEO/GEO/AEO | 0/0 | Not started | - |
| 8. Benchmark, adversarial, Production Reality | 0/0 | Not started | - |
| 9. Flywheels, baseline ratchet, inheritance | 0/0 | Not started | - |
| 10. UKDL, meta-analysis, handoff | 0/0 | Not started | - |
