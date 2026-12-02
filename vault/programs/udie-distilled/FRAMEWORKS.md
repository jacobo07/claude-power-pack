# UDIE frameworks (reusable methods)

These are the methods a demand-intelligence, research or viability system can reuse. Each section gives the
problem the method solves, the procedure, the verdict states and the failure it prevents. "The tenant" is the
business being investigated. "A vertical" is its market category. Numbers cited here are explained in
`RESULTS.md`, and lessons are referenced as L-xx (`LESSONS.md`).

---

## 1. Executable done-contract and verdict states

**Problem.** A long programme declares itself "done" from documents, partly finished work or green-looking logs.

**Procedure.**
1. Mirror every gate from the brief, with ids and names verbatim. Gates are never derived, invented, renamed or
   loosened after the fact, and a test pins the ids and names against the brief.
2. Register one checker per gate in a single done-gate tool. The tool emits a JSON report and exits 0 only when every
   *mandatory* gate is PASS.
3. Report amendments (here: the viability layer and the signal layer) as separate gate tables beside the original
   gates. They never count toward the exit code, and the original table stays byte-unchanged (additions only).
4. Until its capability lands, a planned gate runs as a *probe*. The probe reports FAIL and names the missing
   artefacts, or UNKNOWN if the artefacts exist without a purpose-written check. A probe never reports PASS.
5. Every checker gets a positive control (proof that it *can* say PASS) and a negative control.
6. A completion-integrity gate passes only if every phase is ticked with a verification file and every sibling gate
   is PASS. It also compares the current gate **results** with the sealed earlier run (see section 7).

**Verdict states.**

| State | Meaning | Counts as PASS? |
|---|---|---|
| PASS | the checker ran, produced non-empty evidence, and the condition held | yes |
| FAIL | the checker ran and the condition did not hold. Partial work in scope is FAIL with a `PARTIAL:` prefix | no |
| BLOCKED:<cause> | cannot run without something the mission lacks (credential, authorisation, network, an owner decision) | no |
| UNKNOWN | the evidence is insufficient, or the checker crashed or returned an invalid status; the reason is recorded | no |
| NOT_RUN | no checker is registered, or it was not executed | no |
| UNVERIFIED | a field-level state for claims and registry entries: present, but not checked against a primary source | no |

**Rule: absence is never zero.** A null or unmeasured value is reported as UNKNOWN or null with its reason,
never as 0. A measured zero is a separate state.

**Failure prevented.** Rounding a programme up to "done". At the close, the original gates stood at 13 PASS, 6 FAIL
and 2 BLOCKED, so the honest overall status was "PARTIALLY PROVEN", not "complete" (RESULTS.md section 1).

---

## 2. Demand dimensions and explainable opportunity ranking

**Problem.** Opportunity scores blend demand, ease and money into one number. A high score then hides that the
economics were never measured.

**Procedure.**
1. Keep four layers that are **never summed**:
   - demand: is there observed interest
   - accessibility: can the tenant be found for it
   - economic attractiveness: margin, intent, willingness to pay
   - serviceability: capacity
2. Each layer has its own state (KNOWN / PARTIAL / UNKNOWN).
3. Keep attractiveness, confidence and risk as separate outputs. Confidence must use the count of *independent
   origins*, not of raw ids (L-05).
4. Ranking weights are versioned configuration labelled HYPOTHESIS. Every ranking ships a sensitivity report, and
   re-ranking the same investigation must reproduce it exactly.
5. A score needs at least one demand-side criterion. An item whose demand is UNKNOWN gets attractiveness = null,
   never a score built from evidence quality alone.
6. A veto (attractive but not viable) must hold under weight perturbation and sort below every non-vetoed item.
7. Each item names its evidence ids and what would change its verdict.

**Verdict states per layer.** KNOWN, PARTIAL, UNKNOWN. At the economic layer, NOT_MODELLED applies when no measured
price, cost, CAC, churn or cash exists.

**Failure prevented.** TRAP "evidence quality counted as attractiveness". Unmeasured items scored 0.33/1.0 until the
benchmark caught it. In the source, only 3 of 8 ranking criteria were computable, and that was reported as a limit
rather than filled in.

---

## 3. Evidence ledger and source registry (provenance, observed vs inferred)

**Problem.** Findings lose their trace to raw data. Copies look like corroboration. Candidate sources are treated as
verified.

**Procedure.**
1. **Raw first.** Each acquired answer is stored verbatim and addressed by its content hash. Every derived record
   points to raw ids, and an unresolved raw id fails the run.
2. **Record kinds and a citation matrix.** The record kinds are observation, derived, hypothesis, prediction,
   recommendation and simulated. A matrix decides what may cite what: a recommendation, hypothesis or prediction can
   never be cited as evidence, and a violation is an error.
3. **Epistemic layers.** OBSERVED, DERIVED_FROM_OBSERVED, INFERRED, SCENARIO, SIMULATED and HYPOTHESIS are typed
   layers, never merged.
4. **Independence.** Collapse mirrors and near-duplicates into one origin cluster, and report independent origins
   beside the item count.
5. **Temporal states.** Keep publish time, acquisition time and phenomenon time apart. Items are RECENT,
   OLD_RECOVERED, FUTURE_DATED or UNDATED. An undated item is never given a date. A trend is claimed only inside
   demonstrated coverage; otherwise it is UNKNOWN.
6. **Source registry.** Each source row carries coverage, cost, permission, licence and data rights. A source is
   CANDIDATE until verified from primary docs, and ACTIVE only when `verified_from` is set and it has no UNVERIFIED
   field. BLOCKED and UNREVIEWED sources are refused, and never reported as empty.
7. **Fetched content is untrusted data.** Respect robots.txt: one tenant allowed its homepage only. Prompt injection
   in acquired text is a covered adversarial case.

**Verdict states.** For sources: CANDIDATE, ACTIVE, BLOCKED, UNREVIEWED. For runs: OK, EMPTY, SOURCE_UNAVAILABLE
(with a reason), FAILED.

**Failure prevented.** SI-INC-001: a valid payload of an unexpected shape was parsed to zero items and stored as
"no demand". Also TRAP "candidate source treated as verified": the registry listed 50+ sources, and 0 were ACTIVE.
Known open gaps: no CONFLICTING state (first-seen wins) and no STALE state. Both are pinned as strict
expected-failure tests.

---

## 4. Query families and research learning

**Problem.** Generated queries are counted as demand. "Learning" is promoted because it looks better on the data it
was tuned on.

**Procedure.**
1. Generate queries in *families*, and label every item by origin: OBSERVED, DERIVED_FROM_OBSERVED, SYNTHETIC or
   VISIBILITY_PROBE. Synthetic and probe items contribute 0 to observed demand, even when each one carries a metric.
2. Evaluate a family by informational criteria: novelty, intent coverage, segment coverage, cost per useful item.
   Reject near-synonym spam.
3. Champion/challenger for research methods: compare on a held-out partition, record the decision
   (PROMOTE_CHALLENGER / KEEP) and its rollback. Nothing is promoted automatically.
4. Order research calls by expected information value: (prior yield + exploration bonus) / cost. The marginal gain
   is *new independent origins*. Stop on budget or diminishing returns, and persist every decision with its reason.
5. A lexicon, rule or threshold learned from experience is promoted only by the pre-registration method in
   section 6.

**Verdict states.** ACCEPT / REJECT for a learning cycle (a REJECT is a valid result). The research trace records its stop
reason. The observed stop was BUDGET_EXHAUSTED; a diminishing-returns stop is the other designed exit.

**Failure prevented.** Templated queries inflating demand. Self-confirming learning: adversarial case "a flywheel
that learns from labels it generated itself" is PARTIAL. Lexicon v1 was REJECTED (+0.026 recall against a +0.10 bar).

---

## 5. BVSE viability framework: simulation stays SIMULATED

**Problem.** A business-viability model presents synthetic behaviour (agents, personas, Monte Carlo draws, LLM
"analysts") as evidence that a business will work.

**Procedure.**
1. **Assumption map.** List every assumption, each with an id, a support class (observed / proxy / unknown), the
   evidence ids behind it, and an existential flag for assumptions whose failure ends the business. Report
   existential assumptions first and never average them away.
2. **Deterministic economics.** Money is typed with currency and scale. Mixing currencies, floats and unknown inputs
   are refused, and invariants are checked at every step. Correctness is shown by hand-computed independent cases
   and seeded property loops. Without measured inputs the economics are NOT_MODELLED; no figure is invented.
3. **Scenario lab.** Run ORIGINAL, NO-INVESTMENT and validation-first scenarios, a tornado sensitivity, and a
   pre-mortem built from fixed shocks. These outputs belong to the SCENARIO layer.
4. **Decision state.** PURSUE / RESEARCH (VALIDATE_FIRST) / DISCARD, together with what would change it. No composite
   viability score and no probability are emitted. Scores are typed ordinal, and the type refuses use as a
   probability.
5. **Experiment design.** Experiments are ordered by expected information value, and the first targets the critical
   assumption. Deceptive designs are refused. An experiment is never executed without an authorisation record.
6. **Simulation benchmark, under pre-registration.**
   - Synthetic worlds have hidden truth. There are two regimes: WELL (the stated uncertainty is true) and MISSPEC
     (demand is overestimated and the uncertainty understated).
   - Six simple baselines (base rate, rule, deterministic point, band, band with market cap, stress rule) run
     against the probabilistic methods.
   - All differences are paired per seed, with a bootstrap CI and an A/A control as the noise floor.
   - ADOPT requires a CI lower bound above 0 against **both** the best simple baseline **and** the method's
     structural twin, a Brier score no worse, no loss under MISSPEC, and evidence-grounded inputs.
7. **LLM-agent simulation** may run only through an authorised, metered channel with a token cap. It is held to the
   same pre-registered rule, and its layer is SIMULATED / BENCHMARK whatever the result.

**Verdict states.** Methods: ADOPT / NOT_YET / REJECT / NOT_ADOPTED / BLOCKED:authorization. Evidence layer of any
simulated output: always SIMULATED. Nothing simulated can move an assumption to VERIFIED or OBSERVED.

**Failure prevented.**
- "Agent agreement as evidence" and the synthetic sample-size illusion.
- Adopting sophistication without decision value. The agent-based model was NOT_YET (no gain over its twin, and
  unevidenced structure). The LLM agent was NOT_ADOPTED: it beat the deterministic rules but was measurably worse
  than seeded Monte Carlo, at about 2M tokens against zero.
- Also recorded: most of Monte Carlo's gain came from the RESEARCH option (the value of learning first), not from
  better forecasting.

---

## 6. Pre-registration and held-out evaluation

**Problem.** Thresholds and rules get tuned on the data they are then judged on, and a loss gets explained away
after the fact.

**Procedure.**
1. Before any evaluation, write a pre-registration file. It contains:
   - the candidates (for example a threshold grid)
   - the split rule (a deterministic hash of the item id mod 2 decides TUNE or HELD)
   - the sha256 of each split's id list
   - the selection rule, including its tie-break (here: ties go to the more conservative value)
   - the acceptance rule on HELD (IMPROVED / TIED / WORSE)
   - what else must be reported (the old setting's error, and over-merges)
2. Commit the pre-registration before any number is computed.
3. Select on TUNE only. HELD is never read during selection.
4. Report the HELD result as measured, including a tie or a loss. WORSE keeps the incident open with its numbers.
5. Learning cycles: split and freeze by hash before labelling, label blind, and decide by the written rule.
6. Prospective predictions: register each one with an observable and a horizon *before* the outcome. The registry
   refuses an outcome older than its registration. PENDING and UNOBSERVABLE are distinct from a miss, and CONFOUNDED
   is never success.
7. Historical evaluation needs a legitimate dataset with temporal integrity, masking and outcome definitions.
   Without one the verdict is UNKNOWN, and nothing is replayed with invented dates.
8. Fresh-agent tests are pre-registered too: questions, accepted paths, the required fact, and one unanswerable
   question that passes only by abstention.

**Verdict states.** IMPROVED / TIED / WORSE (comparisons), ACCEPT / REJECT (learning), UNKNOWN (no legitimate
dataset), UNPROVEN (prospective accuracy with no outcomes).

**Failure prevented.** SI-INC-003 was fixed honestly. A deduplication threshold was moved from 0.8 to 0.5 on TUNE,
and on HELD the engine then beat the older engine (error 1 against 2). The "same author" limit of a held-out set is
stated, not hidden.

---

## 7. X vs X-prime and cross-vertical generalisation

**Problem.** A new version is assumed better than the old one. "Works for any vertical" is claimed from a single
tenant, or from code that quietly branches on tenant names.

**Procedure.**
1. **X vs X-prime.** Run the *previous* engine (X), executed from an archived commit, the new engine (X-prime) and a
   naive baseline on identical data.
   - Prove which code X actually executed. Assert the import origin; an unisolated probe is refused, not scored.
   - If X lacked the capability, record that as absent (null), never as a score of 0.
2. **Report per dimension** as IMPROVED, TIED or WORSE. Also list the claims the comparison refuses, such as "more
   sources", "more agents", "more code" or "longer reports".
3. **Tenant names stay out of the engine.**
   - A tenant is data: a profile, seeds and a ledger under that tenant's folder. It is never a code branch.
   - Context names live in a state file that the engine reads.
   - A generality test fails if any tenant name appears in engine code, and that test is never relaxed.
4. **Cross-vertical run.** Run the same code path over materially different contexts. Report:
   - top-term overlap (Jaccard)
   - buyer and signal type
   - evidence leakage between tenants (must be false)
   - whether outputs are identical
   - `universal_claim: false`
   Explain any agreement. In the source, the same decision state for two tenants came from a shared evidence gap,
   not from the businesses being alike.
5. **Regression gate on results.** The completion gate compares each original gate's current *status* with the
   sealed run. Comparing gate *definitions* is not enough. A mutation proves the check.

**Verdict states.** IMPROVED / TIED / WORSE per dimension. For a cross-vertical pair: materially_different,
same_engine_code_path, evidence_leakage, and decision_sensitivity (e.g. INSENSITIVE_ON_THIS_PAIR).

**Failure prevented.** The fix pass found that the original gates had dropped from 13 PASS to 9 PASS, because a
cross-context module named tenants in engine code. The signal layer's completion gate had stayed green, because it
compared definitions only. After the fix: tenant names moved to state, the test stayed strict, and the gate compares
results.

---

## 8. Incident taxonomy

**Problem.** Bugs found during the programme are fixed and then forgotten. A "fixed" incident has no proof that the
fix still holds.

**Procedure.** Each incident record carries these fields:
- id and title
- root cause
- a **pattern**: the reusable sentence that generalises the incident
- status: OPEN, FIXED or UNAVAILABLE
- UKDL class: HARD, PROCESS or TRAP
- a prevention test
- a **mutation drill**: a precise find/replace that re-introduces the bug and must turn the test red
- the repair taken
- a limit

When no drill is possible, the status is UNAVAILABLE with the reason ("not drilled, stated as not drilled").

| Id | Pattern (generalised) | Status |
|---|---|---|
| INC-001 | absent is not zero: an unrecognised payload shape must raise, never read as empty | FIXED |
| INC-002 | a screen that matches words, not claims, refuses the honest text and passes the paraphrase | FIXED (a negation window limit is stated) |
| INC-003 | a newer component is not better by construction; execute the old one on the same data | FIXED on a pre-registered held-out split |
| INC-004 | an oracle that invokes itself never terminates honestly | UNAVAILABLE (guard visible, not drilled) |
| INC-005 | a comparison against a baseline must prove which code the baseline executed | FIXED |
| INC-006 | public is not free to republish: classify personal data at acquisition | FIXED |

**Failure prevented.** Silent regressions (each drill is a mutant the suite must kill), and repeating a mistake class
that is already in the vault. INC-005 repeated a known class, so it is recorded as a TRAP.

---

## 9. PII redaction at acquisition, plus clean-history hand-back

**Problem.** Public posts (for example job posts that include a contact email) are stored verbatim and committed.
"Public" is mistaken for "free to republish".

**Procedure.**
1. **At acquisition.** Every acquisition site redacts personal data *before* storing, replacing it with a typed
   placeholder such as `[email]`. The redactor is structure-aware: a naive byte-level pass corrupted one JSON file
   through an escape sequence, and a test now covers that. Tests run at both ends: an item with PII is stored
   redacted everywhere, and an item without PII is stored byte-identical.
2. **Existing store.** An idempotent migration redacts the existing files. It re-hashes and renames content-addressed
   raw files, rewrites every reference, and re-proves integrity. Its manifest holds counts only, never the redacted
   values.
3. **History.** With an owner decision, build a clean-history branch separately, verify it (0 matches from the base),
   and hand it back for the owner to fetch and verify. Only then delete the old refs. The mission never rewrites
   shared history on its own.
4. **Scope statement.** Say exactly what is covered. In the source, only email addresses were redacted. Phone numbers
   found were institutional and were kept. Names inside free text were not redacted.

**Verdict states.** Incident FIXED, with a stated limit. History: BUILT, then VERIFIED, then fetched by the owner.

**Failure prevented.** INC-006: 262 personal email addresses in 13 store files.

---

## 10. Cost and authority envelope

**Problem.** Paid calls, model tokens and agent time are spent without a ceiling or a record. A denial in one path is
bypassed through another.

**Procedure.**
1. **Authority.** Each mission has a written token authority, with sub-caps for metered experiments (here a 40M-token
   cap for the LLM-agent benchmark inside the mission authority). Paid APIs and per-call providers need explicit
   authorisation; otherwise BLOCKED:authorization. Authorisation can be scoped to one channel, for example the CLI
   but not API keys.
2. **Paid provider calls.**
   - The call is justified and priced in writing.
   - The secret is loaded only inside the provider path, is never printed, and is grep-checked absent afterwards.
   - A free credential read comes first; a failure there means BLOCKED with nothing billed.
   - The worst case is reserved in *that tenant's* ledger and settled with the cost the provider reports.
   - Ledgers cannot debit each other.
3. **Model calls** are metered per call: calls, tokens in and out, failures, model and layer. The core signal
   pipeline (orchestrator, monitor, Voice-of-Customer) makes **no** model call.
4. **Cost report.** Spend by scope (in micro-USD, reserve and settle), model tokens by layer, visible failures (failed
   model calls, non-zero exits, EMPTY runs, FAILED monitor cycles), and research traces (budget, calls, stop reason).
   Anything not measured is null with a note "null means not measured, never zero". This covers human time, the
   building agent's own tokens, unattended cost and stage latency.
5. **Denials at the action boundary.** Every route hits the same refusal.

**Failure prevented.** Unbounded spend, cross-tenant charges, and reporting "0 cost" for what was never measured.

---

## 11. Supporting methods (short)

- **Upstream and dependency verdicts.** Each candidate gets ADOPT, COMPONENT, REFERENCE, REJECT or UNRESOLVED, with
  the licence read from the repository file (dated), data rights in a separate field, and maintenance noted. Stars
  are not a criterion. Copyleft and no-licence candidates are never ADOPT. Incremental value is NOT_PROVEN until the
  same task has been run with and without the dependency.
- **Knowledge discoverability.** A hand-maintained index lists each store, its paths, the command that consumes it,
  and what it must not be used to claim. A `locate` verb answers a question or prints "no index entry matches" and
  exits 1. Availability is proven by a pre-registered fresh-agent test.
- **Constitutive baseline ratchet.** For each "is X complete if it cannot Y?" question, the answer is YES, PARTIAL or
  NO, with evidence, what is not shown, and its narrowest scope. Answers are pinned by a test, never rounded up, and
  may advance but never silently drop. Family-level text goes into a patch for the owner, and the mission never
  applies it.
- **Production-reality scan.** Scan the declared scope for stub bodies, not-implemented raises, swallowed exceptions,
  unfinished-work markers and modules nothing imports. Every pattern has a positive control. Declared exceptions are
  listed with reasons, and a test fails when an exception goes stale.
- **Monitoring honesty.** Count only cycles that ran and were recorded. The states are BASELINE, NO_CHANGE,
  DELIVERED and FAILED; FAILED keeps the previous snapshot and is never "no change". A configured schedule is not
  operation, and the source installed no scheduler, by owner decision.
