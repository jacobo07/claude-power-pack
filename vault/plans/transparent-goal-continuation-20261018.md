---
covers: [transparent-goal-continuation, goal-generation, workspace-association, economic-execution-binding, lease-rotation, ccr-l19]
status: PROPOSED (awaiting single Owner approval)
scanned: 2026-10-18, read-only, partial (see section 0)
---
# Transparent Goal Continuation -- Master Plan (backup of the inline plan)

## 0. Scan coverage (honest)
Read: tools/econ_plane.py status(), hooks/lib/goal_binding.js (resolver), goal-budget index entry + ledger fold for `ccr`, recent goal-binding records.
NOT yet read (done in G0 after approval, providerless): ccr_release.py, ccr_epoch_econ.py, rollover_econ.py, mission_spend.py CAS paths, AMR, Goal Liveness, UCVM, Mod API, UWCP, E3 worktree dirt, 39/39 receipt, compat probe state. `git` is not on PowerShell PATH here; repo/worktree state not yet read.

## 1. Facts verified
- Goal `ccr`: roots = [.claude/worktrees/ccr-v5]; since 2026-10-11; programme 253,000,000. Leases L16-L18 closed, L19 open (reserves 500,000).
- Fold now: cap 3,000,000; used 2,582,047; open 2,546,398; exhausted_now=False; tombs = 2 sessions (cfc0032e, b0a278b4).
- DISCREPANCY: prompt says reserved ~1,188,500 / settled ~1,393,547; fold says open 2,546,398. Not reconciled yet -- G0 item 1.
- "SUCCESSOR AVAILABLE" is a string in econ_plane.status() (line 80) and hooks/econ_admission.js (134), computed as programme - settled - open - other-lease reserves > 0. It is a DERIVED number, not a prepared lease: no L20 exists. It tells the Owner to `/clear`.
- Generations already exist, but per SESSION BINDING (goal-binding/<sid>.g<N>.json, 'wx' = write-once CAS, with fenced[]), not per Goal. "gen 1" in the incident is the session-binding generation, not a Goal Generation.
- cwd binding (goal_binding.js 236-246): with no record, no env, no registry claim, cwd under a goal root, and a MUTATING call -> writeBinding(sid, goal, 'cwd'). Read-only calls and observe mode do not write. Quarantine (WS-C) blocks this only when goalExhausted(goal) is true.

## 2. Root-cause matrix
| symptom | cause | evidence |
|---|---|---|
| cwd bound session to ccr and spent L19 | cwd fallback writes a durable billable record on first mutating call; quarantine keys on `exhausted_now`, which was False at entry | goal_binding.js:242, :239 |
| Owner must `/clear` | successor is derived text, never materialized; no active-generation pointer; econ_admission only prints advice | econ_plane.py:80 |
| TOMBSTONED as rollover | only session-level terminal state exists (tombs list) | ledger fold |
| stranded E3 | continuation = prose handoff; no Continuation Object carrying proof receipts | to verify in G4 |

## 3. Model
Goal (durable) > Goal Generation (NEW: goal, n, lease, epoch, state, predecessor, fingerprint) > Lease > Epoch > Session > Pane.
Session binding stays as the per-session record but gains `goal_gen` and is refused when it is not the active generation.
- Workspace Association: new read-only table path -> candidate goal. Never writes billing state.
- Economic Execution Binding: existing goal-binding record, extended with goal_gen, lease, mission/WU/attempt; written only by explicit paths (launcher, explicit, mission worker, active-generation resolution), never by source 'cwd'.
- Precedence: mission/WU > active Goal Generation pointer > durable continuation binding > association (candidate only, providerless).

## 4. Mechanism (reuse, no new ledger)
- Active-generation pointer: one file per goal, written with the same 'wx' generation-file CAS already used by supersedeBinding. Expected-predecessor + expected-lease checked inside the lock of the existing goal ledger.
- States: PREPARING, PREPARED, ACTIVE, AMBER, ROTATION_READY, ROTATING, SEALED, SUPERSEDED, TOMBSTONED(exception), INVALIDATED. Readiness split: CANDIDATE (today's "available") -> PREPARED (authority + continuation + CAS base valid) -> ACTIVE.
- PREPARE/SEAL/SWITCH/RESUME in a deterministic coordinator (no model call). Triggers: AMBER forecast, lease closed, session death. Callers (hook, sweep, CLI) all call it; concurrent callers join via CAS.
- Stale fence: every billable boundary (session_budget_guard + econ_admission) compares binding.goal_gen to the pointer; mismatch -> refuse provider work, reroute to the active generation's executor, never charge the old lease.
- Successor lease size = compiled from residual + boundary forecast + closeout/recovery reserve, drawn from programme headroom. Not a copy of 3M.
- Continuation Object = residual only (Goal/Gen, mission/WU/attempt, last certified commit, owned dirty paths, proof receipts incl. E3 39/39 + applicability fingerprint, pending deterministic mutations, frontier, invalidators). Must reuse mission_capsule / AMR residual reader where it already does this.
- Epoch: co-rotate via ccr_epoch_econ when carry rent > rehydration cost; keep logically independent.
- Pane Adapter: host cannot be assumed to swap a session under a pane. Classification will be measured in G7. Fallback is the existing Ralph `claude --bg` successor; the pane stays an observer/console. Claim only "execution continuity", never same-pane swap, unless measured.

## 5. Workstreams, mode, and budget ESTIMATES (not measured; confidence low-medium)
| stage | mode | P50 | P80 | P95 | hard authority |
|---|---|---|---|---|---|
| G0 reality delta remainder (providerless first) | EXEC | 0.4M | 0.7M | 1.0M | 1.2M |
| G1 association vs binding, cwd fix + tests | EXEC | 1.0M | 1.6M | 2.4M | 2.8M |
| G2-G3 generation state, pointer, CAS, lease prep | PLAN->EXEC | 2.2M | 3.4M | 5.0M | 5.8M |
| G4-G5 continuation object, seal, rotation txn | PLAN->EXEC | 2.6M | 4.0M | 6.0M | 7.0M |
| G6-G7 epoch co-rotation, pane adapter | PLAN->EXEC | 1.8M | 3.0M | 4.5M | 5.2M |
| G8-G9 AMR/liveness, fault matrix | EXEC | 2.0M | 3.2M | 4.8M | 5.5M |
| G10-G11 E3 canary + governed probe | EXEC | 0.8M | 1.4M | 2.2M | 2.6M |
| G12 vault/FIOS/UKDL/CBR | EXEC | 0.6M | 1.0M | 1.5M | 1.8M |
Infra CAPEX total: P50 ~11.4M, P80 ~18.3M, P95 ~26.4M, hard ~30M (processed tokens). Per-stage semantic lower bounds, expected boundaries and average CWS to be filled from G0 measurements; I do not have them yet and will not invent them.
CCR OPEX (E3 commit, archive, probe, frontier): drawn from the programme, sized at G10 from the real residual.
Programme headroom claim (~11.4M) is UNVERIFIED; the fold shows programme 253M with settled/open not yet summed. NO NEW CCR PROGRAMME CAPITAL is expected, pending G0 confirmation. If the CAPEX is also drawn from the same programme, headroom must cover CAPEX + OPEX; if it does not, that becomes the one Owner capital question.

## 6. Commits (causal, pathspec-scoped, one per unit)
evidence/incident -> association type -> binding extension + cwd restriction -> generation state + pointer -> stale fence -> coordinator/CAS -> continuation object + seal -> epoch co-rotation -> pane adapter -> liveness/AMR wiring -> fault tests -> E3 canary -> vault/UKDL/CBR.

## 7. Fault matrix (done-gate)
cwd cannot silently bill; PREPARED auto-activates; CANDIDATE does not; old generation cannot spend; two concurrent rotations -> one winner; dirty residual survives; 39/39 reused; no transcript carried; no clear / no new pane; programme exhausted -> WAIT_OWNER_CAPITAL; headroom -> providerless rotation. Each test is driven from both poles (mutant must go red).

## 8. Open risks
- The live guard is loaded in every session, including this one; editing hooks/lib/goal_binding.js changes billing for running sessions. Land behind a kill switch (CPP_GOAL_GENERATIONS=off) and mutation-drill via tools/mutation_drill.py, never on the live file.
- The cwd fix is itself an economic-authority change.
- Do not touch L19 / ccr-v5 / E3 until G10, and only after the Continuation Object compiles from the real state.

## 9. Return-to-Owner conditions
Programme headroom < CAPEX+OPEX; a security boundary; an irreversible action; host limitation not resolvable from evidence.
