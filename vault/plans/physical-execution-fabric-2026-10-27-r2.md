# Physical Execution Fabric -- Plan revision r2 (addendum integrated), 2026-10-27

Supersedes nothing: r1 (`physical-execution-fabric-2026-10-27.md`, sha256 prefix `ecc50aefa1ed8c2f`) stays as the evidence record. r2 amends its section 3 (REJECTED), its phase table, budgets and canary order. Status: PROPOSED. Nothing has been killed, reloaded, disabled or capped.

## 0. Reconciliation (read-only, done for r2)
- Commits since r1 touching modules/cognitive_os, hibernation_daemon.ps1, run_hibernation.py: NONE. r1 evidence stands; no measurement is invalidated.
- Ownership conclusion holds, with one addition: the "admission / reservation" layer already has a live owner in the mission tooling. `tools/test_arm_preflight.py` (7 hits), `tools/test_mission_launch_gate.py` and 61 occurrences across 24 files show `CPP_ARM_PREFLIGHT` and `CPP_RESOURCE_ADMISSION` gates with a ~3,000 MB free-RAM floor on arm and launch (memory `feedback_lifecycle_suites_read_host_ram`). Layer 4 (Host Scheduler: admission) EXTENDS that; it does not get a second admission path.
- Host now: 1,611 MB free, 13 claude.exe (was 11 at r1). Launcher floor still unmet.
- The UKDL path in the prompt (`knowledge-vault/UKDL/universal-knowledge.md`) does not exist. The live file is `vault/knowledge_base/ukdl-universal.md`. No rule in it is named for RAM or process residency, so none of the addendum's rule candidates duplicates an existing one. They stay candidates until production proof.
- NOT re-read this turn: Goal Runtime / ASER state machine. Whether it can already express FROZEN/WARM/COLD/GHOST is UNKNOWN and is step A3b below.

## 1. REJECTED -> REPLACED / ESCALATION_ONLY / FAILSAFE_ONLY

| Old mechanism | Property it wanted | Why it fails | Status | Replacement (canonical owner) | Regression test |
|---|---|---|---|---|---|
| Heap snapshots as diagnosis | Find what retains memory | Costly, privacy-sensitive, answers "what" not "why now" | ESCALATION_ONLY | Causal Memory Diagnostics Ladder L0-L5 + Retention Differential Analysis (PF-1 PMU feeds it) | ladder refuses L5 unless L0-L4 are recorded and inconclusive |
| Estate-wide auto-rotate | Return stale RAM | Restart stampede, overlap spike | REPLACED | Rolling Reclamation Compiler + paced Rolling RAM GC + Semantic Preemption (extends process_governor) | at most 1 reclaim in flight; overlap reserved before start |
| Universal RSS threshold | Flag abnormal processes | Ignores Work Class; working set is trimmed every 5 min (r1) | REPLACED | Work-Class Resource Envelopes + 4 breakers (velocity, retention, replication, rehydration-thrash) | envelope with UNKNOWN stays UNKNOWN, never defaults to a number |
| Governor Agent | Decide reclaim | Model cost on a deterministic problem | REPLACED | Deterministic event-driven Host Resource Kernel + Resource Interrupt Fabric | known classes decided with 0 model calls; cognitive tax counted |
| OS swap as suspension | Park idle work | Page-fault thrash, no semantic seal | REPLACED | Application-level residency HOT/FROZEN/WARM/COLD/GHOST (staged, see A3b) | no residency state without a sealed durable frontier |
| Hard OS caps as routine | Bound blast radius | Kills without sealing state | FAILSAFE_ONLY | Predictive admission + envelopes + headroom reserve; Job Object only as last ceiling | cap never fires in a normal-path test |
| Manual PID recycle | Pick a victim | PID is not the semantic unit; 7 of 11 panes expose no session id (r1) | REPLACED | Semantic-domain Reclaimability Compiler (PF-2/PF-3 feed it) | decision keyed by domain, PID only as metadata |
| Restart after OOM | Recover | Rebuilds the same state | REPLACED | Crash-Loop Breaker + Minimum Safe Rematerialization (Minimum Physical Successor reuses the proven /clear -> /kresume capsule path) | second identical failure enters safe profile |

Still REJECTED outright (no replacement needed, no desired property): the governor-agent role itself, estate-wide flip of PP-Hibernation to live without C4-C6.

## 2. PF integration (only what changes)
- PF-0: add the 4-way diagnosis of PP-Hibernation `0/0` (no candidate / scanner failure / process-kind mismatch / ownership gap). 15,286 ticks, never acted.
- PF-1: PMU becomes the source of envelopes, runway, velocity and retention breakers. Event-driven where a boundary exists, 5-min anti-entropy otherwise (the current 5-min poll is polling; the Interrupt Fabric is staged, not built).
- PF-2/PF-3: output semantic reclamation domains, not PIDs.
- PF-5: add Dormant, Coordinator, Frontend and Capability residency taxes as rent views over the same series (no new collector).
- PF-6: first PREVENT-ALLOCATION primitive; its repeat workload (1/5/20) doubles as the Ladder L2 leak test.
- PF-8: first Semantic Preemption canary. PF-9: first WARM/GHOST canary (conditional). PF-11: capability residency tax + duplicate-service rent. PF-12: renderer reclamation evidence.
- PF-13..16, 18, 19: conditional, as in r1; they feed Workspace Materialization Compiler inputs only if the Pareto shows Cursor domains.
- PF-17 IPC: DEFERRED (no payload-amplification evidence). PF-20..27: consume the above; PF-21 planner = Reclamation Portfolio; PF-22 cross-host = deferred.
- Physical Common Store / ODR / Singleflight, Causal Experiment Planner, Scheduler Fairness, Rehydration Budget: DEFERRED until PF data shows duplication or contention.

## 3. Five layers (no new controllers)
L1 PMU -> L2 Resource Graph (extend pane_map + window-topology writer, both already scheduled) -> L3 Policy compiler (process_governor.decide extended) -> L4 Host scheduler (existing arm/launch admission + hibernate_runner) -> L5 Evidence + CBR (existing).

## 4. Modes
EXECUTION: A0, A1, A2, A3, A4, A5, A6, A7, A9, A11, A12, A13. PLAN: A3b (residency map vs Goal Runtime), A8 (rotation canary), A10 (Cursor reload), Physical Page Value. ULTRA-PLAN: none; no ownership conflict found.

## 5. Canary order
A0 amend plan + ownership (this file) -> A1 PF-0 diagnosis -> A2 PF-1 PMU -> A3 PF-2/3 mapping -> A3b map HOT/FROZEN/WARM/COLD/GHOST onto existing hibernation + ASER states (read-only; implement only the gap) -> A4 first envelope from observed data -> A5 PF-6 tool-result benchmark -> A6 Ladder L0-L4 on that workload -> A7 Retention Differential on one source -> [TRANCHE B, separate approval] A8 one safe Claude rotation -> A9 record page fault + overlap + reclaim -> A10 one Cursor reload on an isolated workspace -> A11 first Reclamation Frontier entry -> A12 recommendation-only Portfolio -> A13 dry-run Rolling Reclamation Compiler. A14 (one paced Rolling GC action) and A15 (one HOT->WARM/GHOST Goal) need a further approval after A13.

## 6. Budgets
Tranche A = PF-0, 1, 2, 3, 5, 6 + A3b, A4, A6, A7. The 8M authority in r1 is STILL valid: the addendum adds ~0.6-1.0M at P50 (A3b, A4, A6, A7), inside r1's P95 headroom.
- Tranche A: semantic lower bound 0.6M | lower 0.9M | P50 2.7M | P80 4.5M | P95 7.0M | hard authority 8M (unchanged). Model boundaries ~30. Deterministic fraction ~85%. Measurement tax: PMU target <30 MB, <0.5% CPU, measured. Confidence low-medium.
- Tranche B (A8-A13): P50 ~3M, P80 ~5M, P95 ~8M, authority requested later, after A's evidence.
- Deferred architecture: not budgeted.
- Expected reclaim: none claimed. Candidates only: failing-MCP replicas ~300-500 MB (config, Owner), cold-pane rotation 0.5-1.5 GB by private bytes (unmeasured). Payback unmeasurable before A2.

## 7. Physical budget per live canary
| Canary | Production state touched | Temp RAM | Max overlap | Min host headroom | Rollback |
|---|---|---|---|---|---|
| A1-A7 | none (read + `claude -p` fixtures) | <200 MB | none | 1,000 MB | delete new jsonl |
| A8 | ONE cold pane (candidate 27108, transcript idle 59 h) | +0.8-1.3 GB | predecessor + successor ~1.5-2.2 GB (private bytes) | 3,000 MB free before start | predecessor kept until successor certified; wake flag rolled back on failed kill |
| A10 | ONE isolated Cursor workspace, not a production window | renderer regen ~0.8 GB | ~0.8 GB | 3,000 MB | reload restores from workspace state; abort if unsaved state is unknown |

## 8. Micro-commits (pathspec-scoped, verify `git log -1 --format=%s` after each)
1 plan r2 -> 2 PF-0 diagnosis -> 3 PMU sampler + its own RAM metric -> 4 census v2 -> 5 Cursor domain classifier -> 6 rent series + taxes -> 7 envelope store -> 8 tool-result benchmark harness -> 9 ladder + differential -> 10 UKDL/FIOS candidates only after proof. Each commit has its own test; PMU and envelope need a red-branch drill.

## 9. Rollback / recovery
All Tranche A artifacts are additive files. PP-Hibernation stays `-Mode dry`. No config, extension or workspace change. Rotation and reload only inside Tranche B and only under section 7.

## 10. Done-gate additions
Envelope backed by >=N observed runs (N stated in the envelope); a semantic-domain reclaim decision made with no universal threshold; one page fault measured; one Frontier entry; one Portfolio; known policy decided with zero model calls; cognitive tax reported. Net physical economics must be positive, with state, proof and overlap measured, not only RAM falling.

## 11. Owner authority
1. Capital: goal `phys-fabric`, 8M, Tranche A only (unchanged from r1).
2. RAM floor: 1,611 MB free vs the 3,000 MB launch floor. Do not disable `CPP_RESOURCE_ADMISSION`. A0-A5 run inline in this pane (no mission launch needed); a mission is armed only when >=3,000 MB is free (Brave, 8.4 GB, is yours).
3. Later and separate: failing-MCP config removal, PP-Hibernation live, any Cursor reload with unresolved state, Tranche B capital.

## 12. Hashes
r1 plan prefix `ecc50aefa1ed8c2f`. r2 hash: stated in the inline reply (a file cannot carry its own hash). Packets/receipts: none yet.
