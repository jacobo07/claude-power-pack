# PLAN-ARC: Atomic Reconstruction Compiler (strengthening of milestone C)

Owner directive, 2026-12-05, pane c42b7aea, session c42b7aea-431d-4c5c-9e5d-27d2b785ed6f:
"GSD X Reconstruction Factory: atomic reconstruction, scientific intelligence and computational ascension".
Verbatim copy: `DIRECTIVE-ARC-2026-12-05.md` (147,381 chars, sha256 `9e70a65f4bd44f1af770f8f9b1125246917643a2843f76b98cf4feaa9b725b76`).
Status: **APPROVED 2026-12-05.** Owner answers:
- **Q1:** a dedicated ARC mission.
- **Q2:** a NEW 200M grant, not the re-scope.
- **Q3:** the Guardian finishes on its residual.

Because of Q2, milestone C keeps its 600M base intact. ARC owns and delivers C Ph24, Ph25 and Ph27, and C consumes those results; their C budgets stay unspent unless ARC's gates fail. The same capability is never financed twice. The ARC roadmap has 8 phases (E is folded into Phase 1): 8 + 22 + 20 + 25 + 30 + 45 + 25 + 15 = 190M, plus a 10M reserve.

## 1. Wave-0 reality (measured 2026-12-05 15:33Z on GEX44 unless stated)

**Host.**
- Load 42/40/38 on 20 cores; vmstat run queue 25, CPU idle 5 %, iowait 6 %.
- Memory: 45 of 62 GiB available. Disk: 178 G free (90 % used).
- CPU by process group (top 40): `claude` workers about 1,121 % (about 11 cores), python 188 %, node 124 %.
- So the contention comes from the agent sessions themselves, not from compiles.
- Consequence: no Agent Teams fan-out. At most 2 ARC workers or subagents run at once, and every new campaign worker is a direct CPU cost.

**Missions and authority (`mission_spend.lineage_spend`).**

| Lineage | Authority | Processed | Remaining | State |
|---|---|---|---|---|
| Autonomy (root m-3f5bf8f0cb97, live m-87776f4c8041, renewal 5) | 1,730 M | 1,082.2 M | 647.8 M | Running phase 12 (KSR canary, plan 12-06), iteration 11 of 12 |
| Guardian (m-28a0cda214db, then m-07ecd350d02b) | 60 M | 60.13 M | **exhausted** | G0 (Phase 1) committed in about 4 h. The renewal runs on a 5.9 M residual; the next halt cannot renew |

Open nominal phase budgets on the autonomy lineage:
- A: Ph 9-13 open; Ph 9 4/6, Ph 10 5/9, Ph 11 6/6 without verification, Ph 12 5/8.
- B: Ph 14-18, about 300 M, not started.
- C: Ph 20-30, about 530 M, not started; Ph 19 done.

That sum exceeds the 647.8 M remaining. Per-milestone accounting does not exist: the receipts carry `spent_at_set` but no milestone ledger. **This is a finding, not a premise** (directive section 7).

**Roadmap.** The autonomy `STATE.md` header is stale (it says phase 5). Milestone C phases 19-30 are not in the autonomy `ROADMAP.md`. The improver is serial: C starts only after A (Ph 12, 13) and all of B. This is the "improver bottleneck" of directive section 52, measured.

**Fabric consumption.**
- The deployed `autopilot.py` and `evolve.py` import no `recon_fabric` module (only `evolve`).
- `t1/campaign` holds 122 `recon_fabric` modules; the autonomy branch holds 2.
- Autonomy tools that name `recon_fabric`: `ascension_recon_reconcile`, `ascension_ksr_residual` and two tests.
- Directive section 10 is confirmed: the scientific assets are dormant with respect to ordinary lane execution.

**Audit findings, source level (deployed `autopilot.py`, md5 f51fe06e).**

| Finding | Location | Verdict |
|---|---|---|
| Capability "improvement" accepts any change, including a degradation | `verify_capability` about line 769: the only direction check is `heldout_before == heldout_after` | CONFIRMED at source level. Whether the independent judge stops it: UNKNOWN (to reproduce) |
| Measurement can revert a concurrent writer | `match_at100` about line 830 runs `git checkout --` on every tracked file dirtied between two snapshots, with no ownership check | CONFIRMED hazard. Exploitation in production: UNKNOWN |
| Certificate admission is structural | `verify_cert` line 714 | UNVERIFIED (adversarial reproduction in P1) |
| Information verification is structural | `verify_information` line 786 | UNVERIFIED (P1) |
| Progress collapses to the first class | `classify_progress` line 895 | CONFIRMED by design; impact to measure (P1) |
| Decision identity by prefix | `gsd_mission.py:1861` compares `text[:1000]`; 1869 stores `text[:1000]` | CONFIRMED (laptop PP and GEX44). Owned by Guardian OPS-G0-6, but the Guardian is out of budget; see Q3 |
| Truncation reached workers | D16, D17, D18, D20 and D21 stored at exactly 1,000 chars; REOS `AP-*` rulings too | CONFIRMED. Mitigated 12-05: FULLTEXT file, `-contN` decisions, D22 |

**Execution-mode findings already handled today.** REOS EnterWorktree block, MKWLIB dead-writer hold, FIFATC +72 h, three stale records closed, D20, D21 and D22 delivered.

## 2. Crosswalk: directive items R01-R19 to existing owners

| R | Existing owner | Classification | ARC role |
|---|---|---|---|
| R01 decision identity | Guardian OPS-G0-6; B Ph 14 | Scheduled, owner out of budget | **ARC E-wave executes it** in canonical PP, with a red mutant; returned to GSD X |
| R02 proof integrity | A Ph 10 (immutable evidence), B Ph 17 | Stronger acceptance criterion | ARC P1: adversarial corpus and admission fixes, prepared in isolation and deployed by the autopilot owner (D4) |
| R03 metrology | autonomy D4 contract; `ascension_done_gate` | Stronger acceptance criterion | ARC P1 |
| R04, R05 work identity and reuse | C Ph 24 (Capability Exchange); KWB mission m-99f85cdc1f31 (status unverified) | Partly scheduled | ARC P2 (absorbs the KWB scope if that mission is dead) |
| R06 Fabric consumption | C Ph 24 | Scheduled, not started | **ARC P3 replaces C Ph 24** (its done-gate kept as the minimum) |
| R07 fixtures | none | New | ARC P1 and P3 |
| R08 C++ proof candidate | C Ph 27 | Scheduled | ARC P4 (candidate profile; certification authority unchanged) |
| R09, R10 residuals and structure | C Ph 27 | Scheduled | ARC P4 |
| R11 large functions | none | **New** | ARC P5 |
| R12 operator acquisition | C Ph 27; A Ph 12 canary | Partly | ARC P6 (KSR 34 to 36 of 400 paired analysis first) |
| R13 atomic compile farm | C Ph 23 (progressive evidence) | Partly | ARC P3, minimal: only what the vertical slice needs |
| R14 context compiler | none | New | ARC P4 (measure first) |
| R15 dataset and learned policy | none | New | ARC P6 (first calibrated policy only) |
| R16 modifiability | C Ph 25 | Scheduled | **ARC P7 replaces C Ph 25** |
| R17 cross-domain | C Ph 21-24 | Scheduled | Stays with autonomy (C Ph 21-23); ARC supplies Wii-side capability |
| R18 discovery challenge | none | New | ARC P6 exit gate |
| R19 inheritance | C Ph 30 | Scheduled | ARC P7 for its own outputs |
| Section 52 improver bottleneck | none | **New, structural** | The vehicle decision (Q1) |
| Section 53 stop-path coverage | D20, D21 (autonomy) | Scheduled | No ARC work: autonomy owns it |
| Section 29 interrupted arming | B Ph 15 | Scheduled | No ARC work |

## 3. Vehicle (Q1, recommended)

- **A dedicated ARC mission** runs the scientific core of milestone C in parallel with autonomy, which stays on A and B and on C Ph 20-23, 26 and 28-30.
- **Where:** GEX44, worktree branch `arc/main` of the GSD X repo, cut from `mission/ascension-autonomy`.
- **Single mutation authority, kept:**
  - The live autopilots (`~/agora/ascension-autopilot`, REOS) stay mutated only by the autonomy mission under D4.
  - ARC prepares each autopilot change as a tested, red-mutant-backed patch on `arc/*`. It reaches autonomy through a full-text file plus a short hash-bound decision, under a new priority class: *ready external patch, apply before the next plan step*.
  - ARC owns, and deploys itself, the code that is not the live autopilot: `recon_fabric` activation, the work registry, fixtures, lane-side science tools, the canonical PP `gsd_mission` fix.
- **Why not append to autonomy:** measured serial order; C would start after about 300 M of B work, and the decision-truncation fix has no funded owner today.

## 4. Phases, budget and done-gates (200 M, no new grant: Q2)

- **Source:** re-scope inside the already-approved milestone C 600 M base. C Ph 24 (80 M), Ph 25 (25 M) and Ph 27 (90 M) are transferred whole to ARC, with their done-gates as minima, plus 5 M from Ph 30.
- **Total:** 200 M. No conditional top-up is drawn. Ph 26 already lost 60 M to the Guardian (D18), so it keeps 10 M.
- **Caveat:** the lineage-level headroom (647.8 M) is below the open nominal phases. ARC's authority is set as its own lineage of 200 M and is reported against C. P1 builds per-milestone accounting so that this stops being a caveat.

| Phase | Content | Budget | Done-gate (Production Reality Gate in each) |
|---|---|---|---|
| E | Execution-mode corrections: full-content decision identity in canonical PP (store whole, refuse loudly above a stated cap, prefix-distinct decisions, card points to full text, worker acknowledgement by hash), plus the GEX44 copy | inside P1 | A 2,500-char decision round-trips by sha256 to a live worker; two decisions sharing 1,000 chars stay distinct; red mutant fails on truncation |
| P1 | Proof integrity and metrology | 25 M | See below |
| P2 | Canonical work registry and mandatory reuse | 20 M | See below |
| P3 | Fabric activation and the first vertical slice | 25 M | See below |
| P4 | Structure, compiler world, context, C++ candidate | 30 M | See below |
| P5 | Large-function intelligence | 45 M | See below |
| P6 | Operator acquisition, compiler science, discovery challenge | 25 M | See below |
| P7 | Product integration, modifiability, evaluation, inheritance | 20 M | See below |
| R | Protected recovery and closure reserve | 10 M | Not spent without a recorded incident |

**P1, proof integrity and metrology (25 M).**
- Wave-0 capability-to-consumer map for the 122 Fabric modules.
- Adversarial proof corpus F0-F3 for `verify_cert`, `verify_capability`, `verify_information`, `match_at100` and `classify_progress`.
- Fixes prepared for D4: direction-aware capability contract; measurement in an isolated worktree, never `checkout --` in the product tree; multidimensional progress record with a compatibility projection.
- Typed fail-open policy per work class.
- Per-obligation and per-milestone token accounting.
- **Done-gate:**
  - every audit finding is reproduced, disproven or dispositioned with evidence;
  - each fix has an admitting pole, a refusing pole and a red mutant;
  - the autopilot owner deploys it under D4 and a live tick shows it;
  - no historical certificate is reclassified without provenance.

**P2, canonical work registry and mandatory reuse (20 M).**
- Target, unit, action, proof, integration and question identities, extending the existing Action ID/CAS/WROS.
- Same-binary census: KSR/WSR, MKW/MKWLIB, FIFA/FIFATC, with the FIFATC blind contract enforced by a refusing test.
- Pre-dispatch reuse check in lane planning.
- **Done-gate:**
  - a live generation skips at least one obligation already satisfied elsewhere, measured as avoided work;
  - a planted FIFATC donor transfer is refused;
  - provisional matches are never counted as certified.

**P3, Fabric activation and the first vertical slice (25 M).**
- Activate `hotpath` + `regime_router` + family generators (from `t1/campaign`, by controlled integration, never a blind merge) as the ordinary pre-dispatch route of one KSR lane obligation class.
- Atomic obligation records with checkpoints for that class.
- **Vertical slice:** unresolved KSR obligation → identity → existing capability → deterministic candidate → compile → compare → the current certifier → durable evidence → cost attribution.
- **Done-gate:**
  - a live KSR generation produces at least one unit certified by the existing certifier through the Fabric route, with zero model calls on that route;
  - an interruption test resumes the obligation without redoing completed actions;
  - C Ph 24's gate is met for the Wii side.

**P4, structure, compiler world, context, C++ candidate (30 M).**
- Residual causal classes.
- Shared-type and compilation-unit propagation with consumer discovery and regression checks.
- Compiler-world inference with UNDERDETERMINED kept.
- Context-compiler measurement (actual processed tokens per obligation before and after).
- The C++ candidate profile reuses the `cert_cxx` mechanisms in isolation (22 of 43 S1172K claim, to verify); the certification contract is unchanged without authority.
- **Done-gate:**
  - one verified shared structural fact unblocks at least 2 obligations, with measured certified units;
  - the C++ profile passes its symbol, relocation, data and extent controls on fixtures;
  - promotion is requested through the proof authority, never self-applied.

**P5, large-function intelligence (45 M).**
- Census reconciliation: the reported 11,683 of 35,260 functions and 6.7 % of bytes, with denominators verified.
- Stratified frozen development, validation and held-out sets by size and complexity, with family-aware splits.
- Hierarchical decomposition and compiler-aware search on the development set.
- **Done-gate:**
  - an independent held-out evaluation reports certified bytes, functions, cost and confidence intervals against the strongest baseline;
  - a negative result is reported as such.

**P6, operator acquisition, compiler science and the discovery challenge (25 M).**
- Paired identity-level analysis of the KSR canary (34 vs 36 of 400) before any spend.
- Operator coverage from residuals.
- One acquired operator through the full lifecycle.
- A first calibrated route policy from trajectories, with censored cases kept.
- **Done-gate (R18):**
  - one constraint is not handed to the resolver as a task: detected, experimented, acquired, held-out evaluated and consumed;
  - the next constraint is named by the machine;
  - the Phase 12 gate (at least 50 of 4,000) is unchanged.

**P7, product integration, modifiability, evaluation and inheritance (20 M).**
- C Ph 25 slice: one source change rebuilt, booted in headless Dolphin on GEX44, observed; the reverted build equals sha1 7752caae.
- Integration-frontier metric.
- UKDL hard rules, process rules and traps from every confirmed finding.
- Baseline-ratchet laws promoted only at their justified level.
- A fresh-agent resume test.
- **Done-gate:** a new consumer observes the inherited guarantees without this prompt.

**Order and parallelism.**
- E and P1 first.
- P2 and P3 next, at most 2 workers.
- P4 to P6 after the vertical slice works.
- P7 last.
- Agent Teams: at most 2 concurrent agents, because the host has no CPU headroom.

## 5. Continuation envelope

- One mission: authority 200 M, top-ups 0, `max-hours` 96, `max-cycles` 120.
- Each turn continuation counts as a cycle: measured on the Guardian, 12 cycles in about 3.5 h.
- The Guardian spent about 15 M/hour, so 200 M is about 13-15 worker-hours. The cycle and hour caps only stop a runaway; the token authority is the binding limit.
- Breaker and wall defaults are unchanged.

## 6. Delivery of the directive (directive section 5)

- The verbatim directive file and this plan go to `.planning/owner-decisions/` in the ARC worktree, with a sha256 manifest.
- The launch decision (under 1,000 chars) binds the sha256 and requires a first commit, `ARC-ACK.md`, that quotes the sha256 the worker computed and lists the directive sections mapped to its ROADMAP phases.
- No acknowledgement within the first epoch = delivery defect, surfaced, and the mission does not proceed.

## 7. Rollback

- Every ARC change lives on `arc/*` branches.
- Autopilot changes reach production only through autonomy's D4 (backup, CAS, rollback).
- Canonical PP changes: a pre-change tag and the existing test suites.
- The ARC mission can be held or closed without touching autonomy or the lanes.

## 8. Not in scope

- New grants, certifier contract changes, cross-domain transfer of REOS-protected material, and FIFATC donor use.
- Any push other than the existing audit mirror; the audit branch is an observation surface, not a development line.

## 9. Owner decisions

- **Q1. Vehicle.** A dedicated ARC mission in parallel, with autopilot deploys kept with autonomy under D4 (recommended); or append ARC to the serial autonomy roadmap.
- **Q2. Money.** 200 M re-scoped from the already-approved milestone C (Ph 24 + 25 + 27 + 5 M of Ph 30), no new grant (recommended); or a new 200 M grant on top of C.
- **Q3. Guardian.**
  - (a) Recommended: let it finish on its 5.9 M residual. Its R01 work moves to ARC phase E. Top up only after its cost per phase is reviewed: G0 alone cost about 60 M.
  - (b) A 30 M top-up now, for G1 (bounded waits, the REOS-VM hang class).
