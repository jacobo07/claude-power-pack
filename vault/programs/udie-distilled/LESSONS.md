# UDIE lessons (UKDL-style, anonymised)

These are distilled from the three UKDL files of the source programme: core (16 entries), BVSE (17) and SI (21).
Each lesson below has a TRAP (what goes wrong), a RULE (what to do) and EVIDENCE (the result or incident behind it).
Where the source recorded an enforcement status, it is kept: ENFORCED (a test or checker fails on violation),
PARTIAL (only part of the claim is enforced; the gap is stated) or UNENFORCED (guidance only).

Each lesson is tagged with the narrowest scope that has evidence:
- `project`: holds for a system like UDIE only.
- `family`: holds for a family of systems, named in the tag (research, acquisition, economic, learning, evaluation,
  monitoring, knowledge, dependency).
- `universal`: should hold for any project. Note that the source itself promoted nothing to universal; a
  `universal` tag here is this distillation's recommendation, not a promotion that was carried out.

Lesson ids keep the source ids, so each lesson can be traced back to its UKDL entry.

## A. Unknowns, absence and labels

**L-01 Unknown is never a number** (HARD-UDIE-01; extended by HARD-BVSE-02 and TRAP-BVSE-07) `universal`
- TRAP: an unmeasured criterion defaults to 0, or the score is normalised over whichever criteria are known.
- RULE: carry UNKNOWN or null and widen the bounds. A measured zero is a separate state. An uncalibrated score is
  typed as ordinal and is never shown as a probability. Decimal places are not evidence.
- EVIDENCE: the benchmark found items with unknown demand scoring 0.33 to 1.0, on evidence quality alone. This was
  fixed, and only the unmeasured items moved. ENFORCED.

**L-02 No access is not no activity** (HARD-SI-03, TRAP-UDIE-04) `universal`
- TRAP: a source that is blocked, empty, unreachable or returns an unrecognised payload is recorded as "no demand".
- RULE: record BLOCKED, UNREVIEWED or EMPTY with the reason. An unrecognised payload shape raises an error and is
  never parsed to an empty list. An unreachable tenant site means BLOCKED:network; no profile is invented.
- EVIDENCE: SI-INC-001. A single-topic provider payload parsed to zero items. Re-ingesting the stored raw data
  offline recovered 16 items for one tenant. ENFORCED.

**L-03 Generated is never observed** (HARD-UDIE-02, HARD-BVSE-01, HARD-SI-01) `family:research`
- TRAP: synthetic queries, templated text, simulated agents or injected test copies end up beside real signals and
  inflate observed demand.
- RULE: label every item OBSERVED, DERIVED_FROM_OBSERVED, SYNTHETIC, VISIBILITY_PROBE or SIMULATED. Generated items
  contribute 0 to observed demand. Refuse a seed whose source is unknown.
- EVIDENCE: an adversarial case gave every generated text a metric, and the sum still equalled the seed alone.
  PARTIAL for hand-written items that carry a plausible hash.

**L-04 Recommendation, hypothesis and prediction are never evidence** (HARD-UDIE-05, HARD-SI-06) `family:research`
- RULE: a citation matrix decides what may cite what, and a violation is an error. Every commercial conclusion
  carries evidence ids that resolve to stored items, and it states what would change it.
- EVIDENCE: benchmark cases "complaints without willingness to pay" and "unsupported prediction" both hold. ENFORCED.

## B. Independence and corroboration

**L-05 Copies are one voice** (HARD-SI-02, TRAP-UDIE-05, TRAP-SI-03, TRAP-BVSE-02) `universal`
- TRAP: mirrors with different raw ids, or many sources that repeat one story, look like independent
  corroboration. Ranking confidence that counts distinct ids gives full confidence to three mirrors.
- RULE: count independent origins (author, host, near-duplicate cluster), never items or sources. Report the
  independent-origin count beside the source count.
- EVIDENCE: SI-INC-003 (RESULTS.md). PARTIAL: independence is inferred from author, host and text similarity, not
  verified against the real publishing chain. The ledger's independence count was not yet wired into ranking.

**L-06 First-seen wins on conflicting sources** (TRAP-UDIE-02) `family:multi-source`
- TRAP: two sources disagree (for example 100 vs 5000) and the report shows the first value as KNOWN.
- RULE: add a CONFLICTING state. Until it exists, pin today's behaviour in a strict expected-failure test.
- EVIDENCE: 2 of 820 real keys conflicted. Left open as GAP-1.

**L-07 Cross-check a need in complementary source families** (PROC-SI-01) `family:research`
- RULE: before a lead becomes a finding, find it in at least two source families with independent origins.
- EVIDENCE: shown on only three connected families. Two community platforms stayed BLOCKED:credentials. PARTIAL.

## C. Demand vs economics

**L-08 No favourable economic claim without attribution** (HARD-UDIE-03, PROC-BVSE-04) `universal`
- RULE: an economic gain needs an economic metric and an ATTRIBUTED status, with confounders assessed. Traffic and
  visibility are never economic. CONFOUNDED is never success.
- EVIDENCE: the benchmark accepted "economic + confounded" until it was fixed. 74 real expectations are registered,
  with 0 outcomes observed.

**L-09 Popularity is not demand; engagement is not intent** (TRAP-SI-01, TRAP-SI-02) `family:demand`
- RULE: a need finding requires a need cue in the text. A willingness-to-pay claim requires an explicit purchase
  or budget cue, or an observed transaction.
- EVIDENCE: adversarial cases hold. PARTIAL: prevalence is not estimated, and there is no purchase-intent classifier.

**L-10 An award is not a payment** (HARD-SI-05) `family:economic`
- RULE: budget, tender, award and payment are distinct states. They are never summed, and an award is never reported
  as revenue.
- EVIDENCE: 800 public notices were read. Purchase marks equal awards exactly (342 = 342), and hiring posts are
  never marked as purchases. ENFORCED.

**L-11 Catalogue prices on a white-label site are not the tenant's economics** (TRAP-UDIE-06) `project`
- TRAP: a tenant's site is a template from a wholesale platform. Its catalogue prices could be read as the
  tenant's price or margin.
- RULE: the profile builder never reads prices. Margin, capacity and budget stay UNKNOWN until the owner
  supplies them.
- EVIDENCE: Tenant B's profile was built from its homepage only. Economics stayed NOT_MODELLED.

**L-12 Accounting invariants hold** (HARD-BVSE-04) `family:economic`
- RULE: amounts carry currency and scale. Mixing currencies, floats and unknown inputs are refused, and invariants
  are checked after every step.
- EVIDENCE: hand-computed independent cases, plus 200 seeded invariant checks. ENFORCED.

**L-13 Surface existential assumptions before averaging** (PROC-BVSE-02) `family:economic`
- RULE: an assumption whose failure ends the business is marked existential, reported first, and never folded into
  a mean. ENFORCED.

## D. Evaluation, learning and baselines

**L-14 A newer component is not better by construction** (PROC-SI-05, SI-INC-003) `universal`
- RULE: execute the previous version and a naive baseline on identical data. WORSE needs an open incident. TIED is
  reported as TIED.
- EVIDENCE: the new duplicate-collapse step was WORSE than the old engine until it was re-tuned on a pre-registered
  split.

**L-15 Prove which code the baseline executed** (SI-INC-005) `universal`
- TRAP: an isolated interpreter ignored the module path, and an editable install pointed at the main checkout, so
  the "old version" run was the new code.
- RULE: any comparison against an older version asserts its import origin. An unisolated probe is refused, not
  scored.
- EVIDENCE: the same class of mistake (identity of what actually ran) was already in the vault, and it was not
  recalled in time.

**L-16 Promote learning only by a rule fixed before the result** (PROC-SI-06, PROC-BVSE-05) `family:learning`
- RULE: split train and held-out before labelling, freeze the split by hash, label blind, and decide by a rule
  written beforehand. A learning stays a candidate until held-out evaluation and a bound approval promote it. A
  rejected cycle is still a valid cycle.
- EVIDENCE: lexicon v1 was REJECTED (+0.026 recall against a 0.10 bar). ENFORCED.

**L-17 Adopt a sophisticated method only if it beats simple baselines beyond the noise floor**
(PROC-BVSE-01, TRAP-BVSE-06, TRAP-SI-07, TRAP-SI-05) `family:evaluation`
- RULE: pre-register the comparison, run over many seeds with an A/A control, and adopt only if the confidence
  interval clears the best simple baseline and the method's structural twin. Otherwise record a non-adoption.
- EVIDENCE: the agent-based model was NOT_YET, and the LLM agent was NOT_ADOPTED (worse than Monte Carlo at about
  2M tokens). A keyword baseline tied the cue extractor on recall.

**L-18 Synthetic sample size is an illusion** (TRAP-BVSE-01) `family:evaluation`
- RULE: N simulated agents are not N customers. Effective evidence is the observed layer only. ENFORCED.

**L-19 No future leakage; a historical replay is not prospective accuracy** (HARD-BVSE-03, TRAP-BVSE-05)
`family:predictive`
- RULE: evaluate only with information available before the outcome date, or report UNKNOWN. Label backtests as
  retrospective.
- EVIDENCE: historical evaluation stays UNKNOWN because no legitimate dataset exists. The prediction registry refuses
  an outcome older than its registration. PARTIAL (the protection is abstention).

**L-20 Benchmark discipline** (PROC-UDIE-02) `universal`
- RULE: each adversarial case drives the failure pole and a positive control. Run mutants (revert the guard and
  expect red). Pin missing guards as strict expected failures, so the record turns red when the gap is fixed.

**L-21 Order research and experiments by expected information value** (PROC-BVSE-03, PROC-SI-03) `family:research`
- RULE: choose the next call or experiment by (prior yield plus exploration bonus) over cost, never by convenience.
  The first experiment targets the critical assumption. Stop on diminishing returns and persist each decision.
  ENFORCED.

**L-22 Validate a temporal change against a coverage change** (PROC-SI-04) `family:acquisition`
- RULE: compare time windows only inside demonstrated coverage. Insufficient coverage yields UNKNOWN. Never give an
  undated item a date.
- EVIDENCE: a baseline fabricated 235 dates, against 0 for the engine. ENFORCED.

## E. Gates, operations and knowledge

**L-23 A gate passes only through a checker that produced evidence** (PROC-UDIE-01) `universal`
- RULE: PASS needs non-empty evidence. A crash or an invalid status is UNKNOWN. An external block is BLOCKED with
  its cause. Partial work is FAIL with a "PARTIAL:" prefix. Never rename or weaken a gate.

**L-24 A completion gate must compare results, not definitions** (SI fix pass) `universal`
- TRAP: the completion gate stayed green while four original gates regressed, because it only checked that the gate
  definitions were unchanged.
- RULE: compare current gate results against the sealed run, and prove it with a mutation.

**L-25 An oracle that invokes itself never terminates honestly** (SI-INC-004) `universal`
- RULE: a gate that runs the test suite must not be re-entered by tests that run the gate. Stub the recursion at
  test time and state that the guard is not drilled.

**L-26 Configured monitoring is not operating monitoring** (TRAP-SI-08) `family:monitoring`
- RULE: count only the cycles that ran and were recorded, including failures. FAILED is never "no change". A failed
  acquisition keeps the previous snapshot. PARTIAL: no scheduler is installed (an owner decision).

**L-27 Stored knowledge is not available knowledge** (TRAP-SI-09) `family:knowledge`
- RULE: an index entry names the store, the command that consumes it, and what the store must not be used to claim.
  A fresh agent must locate the answer, and an unanswerable question must return NOT_INDEXED.
- EVIDENCE: one fresh-agent run located five of five answerable questions and abstained on the sixth. PARTIAL.

**L-28 A denial is not bypassed through another route** (HARD-BVSE-05) `universal`
- RULE: a refusal (no authorisation, paid model, sensitive attribute) lives at the action boundary, so every route
  hits it. A run that needs it is BLOCKED:authorization.

**L-29 A paid call goes through the tenant's own ledger after a free credential check** (PROC-UDIE-05,
HARD-UDIE-04) `family:acquisition`
- RULE: justify and price the call in writing. Load the secret inside the provider path and never print it. A free
  read proves the credential first. Reserve the worst case in that tenant's ledger, then settle with the cost the
  provider reports. Read the cost back from the ledger. A tenant's evidence and money cannot be reached from
  another tenant.
- EVIDENCE: one paid task, where the cost the provider reported equalled the reserved amount (RESULTS.md).

## F. Dependencies, data rights and privacy

**L-30 A code licence does not grant data rights** (HARD-SI-04) `universal`
- RULE: code licence and data rights are separate fields. Copyleft, no-licence and mixed-licence candidates are
  never ADOPT. ENFORCED.

**L-31 Measure a dependency's incremental value** (PROC-SI-02, TRAP-SI-04, TRAP-BVSE-03) `family:dependency`
- RULE: run the same task with and without the dependency. Without a measurement its value is NOT_PROVEN and it
  stays REFERENCE. Stars and size of a survey are not criteria.
- EVIDENCE: the one adopted acquisition tool remains NOT_PROVEN.

**L-32 Public is not free to republish** (SI-INC-006) `universal`
- RULE: classify personal data at acquisition and redact before storing, at every acquisition site. If personal
  data was already committed, clean the store and hand back a rewritten history on a separate branch.
- EVIDENCE: 262 email addresses in 13 store files were redacted. Only emails are covered; names inside posts are not.

**L-33 More data is not representativeness** (TRAP-SI-06) `family:research`
- RULE: say whom the data cannot speak for. Contexts that differ only in volume are not generalisation.

**L-34 Funding is not market proof** (TRAP-BVSE-04) `family:economic`
- RULE: no assumption reaches observed support from funding or press alone. UNENFORCED, because no funding data is
  ingested.
