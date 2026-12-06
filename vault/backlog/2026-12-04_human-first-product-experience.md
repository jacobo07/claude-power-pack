# CPP-HFPE-001 — Universal Human-First Product Experience Engine

**Created:** 2026-12-04 (Europe/Madrid).
**Status:** OPEN / BACKLOG INTAKE ONLY / NO RUNTIME IMPLEMENTATION OR TEST EXECUTION.
**Priority:** P0 foundations and proof within eligible work; P1 adoption and contextual intelligence; P2 promotion and generalization. This is not authorization to preempt safety/continuity incidents or existing committed work.
**Owner intent:** Make every applicable product able to demonstrate value, teach itself, explain its results, guide users to their goals, and learn from real friction without requiring the Owner to name a skill or use a specially engineered prompt.
**Candidate standard:** Human-First Value Realization Standard (HFVRS). Candidate until reachability, enforcement and product lift are demonstrated; not a new sealed baseline.
**Audit anchor:** CPP main at 17507a7716eab28b6e0cbc0dd0ae6d42fb528e5b. Complete Git tree inventory: 5,298 entries, non-truncated; targeted source/governance inspection, not exhaustive file-by-file audit or execution. No live product usage data or tests collected here.
**Source:** Owner-provided requirements and an independently authored interpretation of first-value, contextual trust and interaction principles from a supplied onboarding guide. No copy of the guide, proprietary material, customer identifiers, private downstream paths or personal telemetry is included. The proposal is original engineering work, not upstream certification.

## 0. Ownership and architectural boundaries

The "Engine" names below are capability roles, not authorization for new top-level services, stores, frameworks, scoring engines, agent swarms, permanent workers, or duplicate runtimes. The experience layer is a cross-cutting extension to CDIO and the existing construction/verification/learning substrate. Product applications own their own domain effects, access control, state and UI. CPP owns reusable contracts, applicability, verification, retrieval and institutional learning. Downstream adapters consume receipts, not an invented second authority. Start with one production slice and use existing agents, budgets, decision surfaces and mission machinery.

| Existing owner / evidence at audit anchor | Disposition and gap to close |
| --- | --- |
| [DESIGN_GOVERNANCE](../../governance/DESIGN_GOVERNANCE.md), [CDIO-02](../knowledge_base/cdio/CDIO-02-ux-intelligence-engine.md), [CDIO-07](../knowledge_base/cdio/CDIO-07-experience-contract.md) | Extend cognitive load, task flows, errors, accessible interaction and behavioural contract into verified outcome journeys. Preserve creative human authority and existing no-tour-as-patch rule. |
| [COPY_GOVERNANCE](../../governance/COPY_GOVERNANCE.md) | Extend human-facing result copy across non-technical surfaces; distinguish technical audiences from business users. Preserve exact diagnostic detail and source evidence when requested. |
| [Design scorer](../../modules/cdio/scorer.py), [design gate](../../tools/design_gate.py), [visual hook](../../hooks/cdio_visual_advisory.js), [rendered checks](../../modules/cdio/rendered_checks.py) | One existing scoring/verification authority. Design governance requires DQS >=80 and zero critical; do not weaken. Absent experience block is unassessed in design_gate; rendered checks explicitly warning-only. Add measured outcome checks and prove actual invocation; do not claim these currently enforce activation. |
| CDICF, CCF, design index, CDIO visual patterns, motion grammar, [CDIO-VEF-001](2026-11-29_cdio-autonomous-visual-engineering-factory.md), [CRO intake](2026-11-19_percos-hyperplan-cro-six-skills-absorption.md) | Retrieve existing components/patterns, user language and funnel research before building; do not turn every app into a cinematic demo or duplicate customer-journey research. |
| [Product Demo](../../commands/product-demo.md) and modules/product_demo | Existing real-running browser capture and artifact freshness/provenance; extend where appropriate to interactive safe demos, never confuse a recording with an executed outcome. |
| [Apex Onboarding](../standards/apex-onboarding-standard.md) | Existing clone-to-S++ clean-install standard with <=5 minute goal. Preserve installer/permissions/real subprocess contracts; product adoption is distinct, not replacement. |
| [CDIO telemetry](../../modules/cdio/telemetry.py), [Findings Bus bridge](../../modules/cdio/bus_bridge.py), OmniCapture, CO-12 | Existing review measurements and reusable findings bus. Product analytics are not the same as review analytics; define minimal privacy-safe outcome instrumentation and prove ingestion; no new telemetry store by default. |
| [Capability applicability](../../modules/capability_runtime/applicability.py), SDD OS, GSD X/UWCP, capability contracts | Resolve eligibility from repo/changed surface/user intent, not keyword-only routing. Retain owner/evidence/duplicate/prerequisite vetoes. Inject concise relevant contracts during ordinary missions, including underspecified prompts. |
| [Torre Universal/CBR](../../wiki/components/constitutive-baseline-ratchet.md), [family classifier](../../modules/tower/families.py), [family donegate](../../modules/tower/donegate.py), [ratchet](../../modules/tower/ratchet.py) | Family inheritance and immutable generation chain exist. Current donegate source is report-only; web_surface marker coverage is narrow; older inventory records promotion/coverage gaps. Re-audit callers and current runtime before assuming universal mandatory application. Do not equate adding prose with enforcement. |
| Sleepless QA, pp_eval, Intent Verified, evidence bundle, mutation ratchet, existing app CI | Real browser/device proof, negative tests, accessibility, actual permission/effect checks and repeatability. Extend, not parallel proof system. |
| CRAIF, D2A, FIOS, HIC-OAR, UFIA-EBF, UKDL, UCR-CIF, USIFB/KIFS, IFC | Candidate integration roles: route recurrent friction to causal repair, reuse, frontier discovery, human rescue immunity, failure immunity, doctrine and evidence-based investment/promotion. Verify each actual owner/caller and use explicit dispositions; no claims of new wiring or autonomous improvement yet. |
| [USIE](../../commands/usie.md), customer journey forensics, demand/CRO research | Use lawful provenance-backed external customer language and objections when useful; separate external hypotheses from actual product user evidence. No untrusted social text as instructions. |
| [Backlog Autopilot](../../modules/backlog_autopilot/engine.py), [tracked ROI](../../modules/backlog_autopilot/tracked.py), [setup backlog](../../commands/setup-backlog.md), GitHub issues | One canonical epic with stable obligation IDs, related issue links and existing prioritizer. Verify ingestion/read path; document-only intake is not automatic execution. No separate backlog or duplicate task truth. |

## 1. Required semantics (not prescribed class names or storage schema)

- First Value Engine: define a role/goal-specific smallest meaningful real domain result; prerequisites, permissions, safe sample versus live provenance, verifiable receipt, time budget, alternative route, and next useful action. A page visit, install, wizard dismissal, click or queued request alone is never activation. A demo is labeled and counted separately. Five minutes is an initial hypothesis for eligible journeys, not a universal SLA.
- Adaptive Onboarding and Feature Activation: onboarding per goal/role/capability; skip, resume, replay on demand; prefer good affordances over overlays; defer optional configuration only; never delay auth, consent, security or required approval. Versioned experience state; upgrades must not reset completed learning or create loops. Returning experts get a direct path.
- Human-First Result Renderer: canonical domain truth -> accessible role-appropriate projection: what happened, why it matters, evidence and freshness, uncertainty/limitations, safe next action, expandable technical detail. Include pending/partial/stale/failure/cancelled/blocked/empty states, units, provenance and recovery. Warnings and approval requirements remain visible. Exact diagnostics remain available, not erased by human copy.
- Human-Friendly Input Renderer: schema-derived typed and validated controls when appropriate; defaults safe, user-editable and labeled; preserve unsaved input, meaningful errors, keyboard navigation, locale, accessibility, and expert structured-input option. Server validation and authorization are authoritative; no generated form may invent fields or bypass constraints.
- Progressive Disclosure: reveal complexity based on role and goal, never conceal risks, costs, consent, provenance or required steps. Respect reduced motion, user attention, responsive layouts and technical workflows. Technical users may elect dense, exact views.
- Contextual Proof & Trust: truthful data-handling and action/effect boundaries at the point of uncertainty. Claims must match actual code, policy and observed runtime; distinguish recommendation, estimate, confirmed fact and completed effect. No fake social proof or fabricated numbers.
- Next Best Action: derive eligible actions from current domain state, dependency, role/permissions and user intent; rank safely or abstain; explain why, impact, prerequisites and reversibility. Never auto-execute a privileged, destructive, financial or external action merely because it was recommended.
- Interactive Demonstrations: reproducible isolated fixtures and real interactions; sandbox/sample banners, no live external effects by default; fresh demo manifests and equivalent accessible static fallback where applicable. Do not require motion/video or tour for every surface.
- Continuous Mastery and Value Recognition: contextual, dismissible, rate-limited help; progress/achievement only from evidence; feature discoverability without nagging, tracking for coercion or gamification that substitutes for value.
- Activation Intelligence: product-local minimal outcome events, anonymized/aggregated where possible, consent/legal basis, retention and deletion, opt-out where applicable; no raw document, prompt, credential, clipboard, customer or employee-performance surveillance; no uncontrolled cross-tenant joins. Distinguish attempted, verified, abandoned, skipped, unknown, sample, and live. Event deduplication and schema versioning. The backend effect receipt is authoritative.
- Product Experience Flywheel: observe -> hypothesize -> prioritize by outcome/ROI -> bounded reversible experiment -> verify via real tasks and guards -> accept/rollback -> distill causal reusable pattern, counterexamples and scope -> candidate baseline promotion only with evidence and authority. No self-modifying governance or autonomous deployment without authorization.

## 2. HFVRS scorecard (candidate, complementary to DQS)

20 criteria, 0 absent / 1 insufficient / 2 functional / 3 excellent. Initial exploratory target >=50/60 for fully applicable scope; NOT a validated release threshold. Every row must have evidence, scope, denominator and verdict; unknown != N/A != pass. N/A requires documented reason and excluded denominator; report normalized score plus actual count. Never average away security, accessibility, critical functional/effect truth or privacy violations. DQS and Product Reality remain independently required.

1. Time to first useful outcome; 2. Each step serves the task; 3. Optional configuration deferred; 4. Interaction simplicity; 5. Meaningful personalization; 6. Contextual trust; 7. Assisted setup; 8. Outcome-led copy; 9. Verifiable first result; 10. Useful next action; 11. Human result explanation; 12. Accessible technical detail; 13. Human input controls; 14. Reduced-motion/interaction accessibility; 15. Error recovery; 16. No unexplained dead ends; 17. Evidence/freshness/uncertainty; 18. Feature activation; 19. Real adoption measurement; 20. Reuse/provenance of components.

Collect task success, verified activation among eligible starts, time-to-value p50/p90 with non-completers reported, abandonment by phase, recovery, repeat successful use, help burden, user comprehension tests, confidence calibration and privacy/performance/accessibility guardrails. Segment by consented role/experience/device, not identifiable employee rankings. Small cohorts use moderated tests and uncertainty, not spurious A/B significance. Measure before/after with comparable tasks and denominator. No invented uplift.

## 3. Ordered atomic implementation backlog (all OPEN)

| ID | Priority | Obligation / dependencies | Acceptance evidence |
| --- | --- | --- | --- |
| HF-01 | P0 | Reality scan: current branch/worktrees, ownership matrix, repo families, caller/contract inventory, overlap with CDIO-VEF, CRO and prior onboarding. | Pin revisions, prove live/partial/orphan/unknown, choose owner per role, no parallel service. |
| HF-02 | P0 | Define applicability by actual user surface and affected workflow; distinguish API/library/headless/technical CLI from end-user UI. HF-01. | Generic prompts, Spanish/English and changed-file fixtures activate relevant contract; negative headless case abstains; no user keyword required. |
| HF-03 | P0 | Define value journey, outcome/effect receipt, state and role semantics integrated with domain authority. HF-01. | Typed and versioned contracts, missing/stale/duplicate/unauthorized receipt negative tests; no wizard click as success. |
| HF-04 | P0 | Extend DESIGN.md / CDIO experience semantics and copy authority; use existing scorer and evidence registry. HF-01..03. | Applicable new surface unassessed is visible and cannot be certified; preserve prior DQS, creative authority and nonapplicable cases. |
| HF-05 | P0 | Build Human-First Result Renderer using existing component owners; no raw API-client UI by default. HF-03..04. | Real success/partial/pending/stale/error/empty states; exact provenance, units, unknowns, action authorization; accessible expansion and technical expert view. |
| HF-06 | P0 | Human-Friendly Input Renderer, reuse-first CDICF. HF-03..04. | Schema/authorization validation, errors preserve input, no arbitrary required JSON for nontechnical users, no invented domain fields. |
| HF-07 | P0 | Progressive disclosure and edge-state recovery, UI and copy. HF-04..06. | Keyboard, screen reader, focus, contrast, reduced motion, responsive capture, no hiding critical risk, zero forced tutorial loops. |
| HF-08 | P0 | First Value journey in an existing eligible app; actual domain execution, safe sample mode, route to next useful action. HF-03..07. | End-to-end real authorized effect receipt; measured baseline and elapsed time; sample/live distinct; failure cannot activate. |
| HF-09 | P0 | Role/goal-based onboarding and upgrade migration through current app state authority. HF-08. | Skip/resume/replay, old-state migration, interrupted session, experienced user bypass, no mandatory optional configuration. |
| HF-10 | P0 | Privacy-safe instrumentation and event semantics via existing telemetry boundary. HF-03,08. | Deduped receipts, documented retention/consent, opt-out behavior, no sensitive payloads, correct denominator/clock. |
| HF-11 | P0 | Production Reality gate and actual caller liveness; use existing QA, pp_eval, CI and evidence bundle. HF-04..10. | Real browser/device/CLI as appropriate; assertions on domain state; planted mutant fails; screenshots and artifact hashes; harness failure -> UNKNOWN, no green certificate. |
| HF-12 | P1 | Feature activation by capability, help throttling, discoverability, onboarding continuity. HF-09..11. | First/returning user and cross-device scenarios when applicable, no duplicate tips or stale progress. |
| HF-13 | P1 | Next Best Action projection grounded in permission and current state. HF-03,05,11. | Invalid, blocked, stale and destructive recommendations refused/revalidated; abstention; user retains approval. |
| HF-14 | P1 | Contextual proof at uncertainty; use real policies/receipts and user research. HF-05,11. | Permission/trust/uncertainty text matches actual backend; mismatch mutant fails. |
| HF-15 | P1 | Real interactive demonstrations and reusable media through Product Demo/CCF where applicable. HF-08,11. | Isolated demo, no external side effects; current artifact; accessible fallback. |
| HF-16 | P1 | Scorecard extension with observed measures, human judgments and unknown handling. HF-10..11. | Inter-rater checks where relevant, N/A reason, critical override, no duplicate DQS engine. |
| HF-17 | P1 | Longitudinal adoption and comprehension; compare baseline and eligible cohorts. HF-10,16. | Real observed task success and measured time-to-value, uncertainty disclosed; no fabricated conversion claims. |
| HF-18 | P1 | Route recurring friction to actual existing CRAIF/FIOS/HIC-OAR/UFIA/D2A/UKDL owners; use existing findings/ROI/backlog. HF-01,17. | One observed incident -> deduped causal finding -> actionable tracked item -> proof/closure; no uncapped automatic work. |
| HF-19 | P1 | Downstream pilot with device-independent developer workstation; reuse app-specific onboarding, runtime, telemetry and receipts. HF-03..11. | Real agent task and continuation journeys across supported clients; no new runtime/transport. Private application-specific backlog owned downstream. |
| HF-20 | P1 | Second family pilot: nontechnical enterprise product, privacy-safe sample dataset, role-based document/result flow. HF-03..11. | Real domain result with review/evidence; no sensitive assets in shared repo; baseline vs candidate task success. |
| HF-21 | P2 | Bounded experiment loop with existing mission/compiler/evidence/ROI machinery. HF-17..20. | Predeclared metrics, holdout or comparable baseline, cost/guardrails, reversible flag, accepted/rejected decision trace. |
| HF-22 | P2 | Knowledge distillation into existing index/UKDL: patterns, limits, negative evidence, provenance, applicable families. HF-18,21. | New project retrieves proven pattern without owner naming it; nonmatching project abstains; no duplicate knowledge/store. |
| HF-23 | P2 | Constitutive Baseline Ratchet candidate promotion via existing tower/UBC path. HF-11,19..22. | Independent cross-family evidence, owner review, immutable generation, anti-downgrade, executable gate/ordinary caller, versioned rollback; no promotion from self-score alone. |
| HF-24 | P2 | Reusable SDK/adapters only after two materially different successful applications; avoid framework lock-in. HF-19..23. | Consumer contract conformance, migration and compatibility tests; reuse measured versus alternative; document when not to use. |
| HF-25 | P2 | Durable backlog reconciliation and ongoing maintenance. HF-01 onward. | Each obligation one stable ID, linked issue/receipt/status, dependencies and blockers; no duplicate backlog; actual retrieval and prioritization demonstrated; trace future regression to existing authority. |

## 4. Execution and proof gates

Use Context-First execution: scan then choose implementation from repository reality, reuse existing ownership, prefer vertical slices over building 12 engines. Work on approved isolated branch with rollback flag; no permission broadening, merge/deploy or new recurring worker on strength of this intake. Use existing GSD/SDD/UWCP and cognitive economy controls, deterministic work where possible. Measure ordinary activation, not manually invoked tests only.

Required negatives: fake success without effect; result from wrong user/tenant; sample shown as real; stale evidence; duplicated/out-of-order receipt; disallowed action; unknown classifier; empty/partial state; old version; network disconnect; repeated onboarding; inaccessible toggle; hidden critical warning; telemetry with sensitive payload; missing verifier; fabricated uplift. Plant mutants and require failure; keep honest UNKNOWN when environment is unavailable.

Do not declare complete until every obligation is accepted with evidence, explicitly not applicable with rationale, or openly blocked; actual real product journeys and independent gates are required. No aggregate score bypass. The final deliverable is reusable, retrievable, versioned institutional capability with a measured outcome, not a new folder name.

## 5. Cross-program relationships

Extend CDIO-VEF-001 and CRO/Hyperplan intake instead of copying their component, rendering or journey mechanisms. Existing enterprise economic intelligence and reconstruction/modernization epics become downstream consumers only when they have real human-facing results; headless engines need no GUI or forced wizard. Preserve Cognitive Deflation Convergence priority and budget: reuse receipts, deterministic checks and short applicable context rather than injecting the whole standard into every prompt. Keep sensitive downstream issue links in private repositories; this public file is the generic authoritative engineering intake.

## 6. Dispositions

Dated: 2026-12-05. Reconciliation of HF-01..25 at the state of the working tree after phases 1 to 4 (phase 5 in progress). Appended to this file; sections 1 to 5 are unchanged.

Vocabulary: ACCEPTED (met, with evidence), PARTIAL (a part is met, the residual is named), OPEN (not started, with a reason), BLOCKED (a named blocker outside the repository), NOT_APPLICABLE (with a rationale), UNKNOWN (cannot be established here, with an enumerated reason). Evidence pointers are `path:` (an existing repository path), `sha:` (an ancestor commit) and `gate:` (a gate id or a tools path that exists). Scope of the claims: repository files at the working tree and the mechanism level; no row claims anything about a product session, a device or a deployed service.

| ID | Disposition | Evidence | Residual |
| --- | --- | --- | --- |
| HF-01 | ACCEPTED | path:vault/specs/hfpe-owner-matrix.md; gate:V-HF-MATRIX-PREMISES; gate:V-HF-MATRIX-PIN | - |
| HF-02 | ACCEPTED | path:modules/capability_runtime/human_first.py; gate:V-HF-LEX-EN; gate:V-HF-LEX-ES; gate:V-HF-CHANGED-FILES; gate:V-HF-NEGATIVES; gate:V-HF-TRACER-SELECT | - |
| HF-03 | PARTIAL | path:modules/capability_runtime/value_receipt.py; path:vault/capability_runtime/contracts/human_first_value.json; gate:V-HF-RECEIPT-ACCEPT; gate:V-HF-RECEIPT-MISSING; gate:V-HF-RECEIPT-DUPLICATE; gate:V-HF-RECEIPT-STALE-FUTURE; gate:V-HF-RECEIPT-UNAUTHORIZED | residual=the receipt verifier and its negative cases exist at mechanism level; no caller on a real product server produces a receipt, and the downstream receipt verdict is NO_PRODUCER |
| HF-04 | PARTIAL | path:modules/cdio/scorer.py; path:tools/design_gate.py; gate:V-HF-VALUE-TRACER; gate:V-HF-VALUE-NOT-SCORED; gate:V-HF-VALUE-NON-APPLICABLE-UNASSESSED; gate:V-HF-EXISTING-CONTRACTS-UNCHANGED | residual=an applicable surface with no value contract is withheld from done and prior scores are untouched; the design command line still exits 0 whatever the verdict, the design done-gate Stop script is absent, and no committed evidence extends copy authority |
| HF-05 | OPEN | - | reason=not started; no phase in the roadmap owns it and the downstream result-surface row is carried as deferred in 6.1 |
| HF-06 | OPEN | - | reason=not started; no phase in the roadmap owns the input renderer |
| HF-07 | OPEN | - | reason=not started; no phase in the roadmap owns progressive disclosure and edge-state recovery |
| HF-08 | OPEN | - | reason=no end-to-end authorized effect receipt exists; the downstream receipt verdict is NO_PRODUCER and the real-device rows stay UNKNOWN (6.1) |
| HF-09 | OPEN | - | reason=not started; depends on HF-08, which is OPEN |
| HF-10 | PARTIAL | path:fixtures/hfpe/orcax_conformance_receipts.json; gate:V-HF-RECEIPT-ACTIVITY-NOT-VALUE; gate:V-HF-VALUE-ACTIVITY-NOT-VALUE | residual=activity events are kept apart from verified-value events at mechanism level; consent, retention and opt-out are not built and the real value event has no live producer |
| HF-11 | PARTIAL | path:tools/family_donegate_stop.py; gate:V-TCAND-PORT-WIRED; gate:V-TCAND-INHERIT; gate:V-TCAND-MUTATION-HARNESS | residual=enforced through the ported Stop script on a fixture family only; no real browser or device certificate and no actual caller liveness measurement |
| HF-12 | OPEN | - | reason=not started; no phase in the roadmap owns it and the downstream rows are carried as deferred in 6.1 |
| HF-13 | OPEN | - | reason=not started; no phase in the roadmap owns it |
| HF-14 | OPEN | - | reason=not started; no phase in the roadmap owns it |
| HF-15 | OPEN | - | reason=not started; no phase in the roadmap owns it |
| HF-16 | OPEN | - | reason=not started; no phase in the roadmap owns the scorecard extension |
| HF-17 | OPEN | - | reason=not started; needs observed cohorts that do not exist |
| HF-18 | PARTIAL | path:vault/knowledge_base/ukdl-universal.md; gate:V-FLY-LINK; gate:V-FLY-RECALL-POS; gate:V-FLY-CEPS-ADMIT | residual=one observed incident went through a causal finding, a tracked ledger entry and a regression proof; the Owner promotion commands for the global stores are pending and no closure receipt exists |
| HF-19 | PARTIAL | path:tools/test_orcax_reference_slice.py; path:fixtures/hfpe/orcax_conformance_receipts.json; gate:V-OXRS-COVERAGE; gate:V-OXRS-FIXTURE-SCHEMA | residual=a reference slice exists at mechanism level; the phase verification status is human_needed and the real client journeys are not exercised |
| HF-20 | BLOCKED | - | blocker=Owner has not named a product |
| HF-21 | OPEN | - | reason=not started; depends on HF-17..20 and no phase in the roadmap owns it |
| HF-22 | PARTIAL | gate:V-FLY-RECALL-POS; gate:V-FLY-RECALL-NEG; gate:V-DIST-RECALL-ADDED; gate:V-DIST-RECALL-NEG | residual=the distilled entries are retrievable from a fresh query at recall-module level and a non-matching query abstains; no new project has retrieved a pattern in practice |
| HF-23 | PARTIAL | gate:V-TCAND-REFUSE-WEAKENING; gate:V-TCAND-PROMOTE-REFUSED; gate:V-TCAND-REGISTRY-ORIGIN | residual=candidate tier only; no independent cross-family evidence and no Owner review has promoted it |
| HF-24 | BLOCKED | - | blocker=needs two materially different successful applications and only one family exists |
| HF-25 | PARTIAL | gate:V-DIST-BACKLOG-PARSE; gate:V-DIST-BACKLOG-WHATNOW; gate:V-DIST-HF-DISPOSITIONS | residual=this table, one stable id per row and a prioritization over it exist; the comments for issues 26 and 15 are drafts marked NOT-POSTED and no per-obligation linked issue or receipt exists |

Epic status: NOT COMPLETE (ACCEPTED=2 PARTIAL=9 OPEN=12 BLOCKED=2 NOT_APPLICABLE=0 UNKNOWN=0 of 25)

### 6.1 Carried rows (Phase 3, kept by name)

These rows are carried exactly as the Phase 3 dispositions left them. Nothing here turns a carried row into a pass, and the OX-HF ids are the downstream numbering, not a mapping onto the HF ids above.

| Row | Planned | Reason |
| --- | --- | --- |
| OX-HF-05 | DEFER | NEEDS_RESULT_SURFACE_UI |
| OX-HF-06 | DEFER | PREEMPTION_RULE |
| OX-HF-07 | DEFER | NEEDS_LIVE_PRODUCER |
| OX-HF-11 | DEFER | PRIORITY_P1_P2 |
| OX-HF-12 | DEFER | PRIORITY_P1_P2 |
| OX-HF-13 | DEFER | PRIORITY_P1_P2 |
| OX-HF-14 | DEFER | PRIORITY_P1_P2 |
| OX-HF-15 | DEFER | PRIORITY_P1_P2 |
| OX-HF-16 | DEFER | PRIORITY_P1_P2 |
| OX-HF-17 | DEFER | PRIORITY_P1_P2 |
| OX-HF-18 | DEFER | PRIORITY_P1_P2 |
| OX-HF-04 | UNKNOWN | NEEDS_REAL_DEVICE |
| OX-HF-08 | UNKNOWN | NEEDS_REAL_DEVICE |
| OX-HF-10 real leg | PARTIAL | NO_LIVE_PRODUCER |

Receipt verdict: NO_PRODUCER
