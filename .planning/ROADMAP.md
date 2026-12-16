# Roadmap: UAEF campaign (Universal Async Execution Fabric / Certified Durable Job Primitive)

## Milestones

- 🚧 **auto-2026-12-10** -- Phases 1-9 (in progress)

## Phases

- [x] **Phase 1: W0 Reality scan persisted, baseline benchmark X recorded, mission launche**
- [x] **Phase 2: W1 Certified Durable Job Primitive store with fencing, lifecycle, job cla**
- [x] **Phase 3: W2 CPP integration of durable jobs into obligations, gsd_epoch child hold,**
- [x] **Phase 4: W3 Execution adapters local, claude carrier, Messages API async tools loo**
- [x] **Phase 5: W4 Async router, dependency DAG, invalidation, backpressure, PreToolUse a**
- [x] **Phase 6: W5 Remote GEX44 adapter and Orca X JSON contract**
- [x] **Phase 7: W6 Compounding execution intelligence priors feeding the router with prov**
- [x] **Phase 8: W7 Adversarial certification, historical incident replay, benchmark X-pri**
- [x] **Phase 9: W8 Institutional promotion UKDL, tower constitutive baseline with detecto**

## Phase Details

### Phase 1: W0 Reality scan persisted, baseline benchmark X recorded, mission launche
**Goal**: W0 Reality scan persisted, baseline benchmark X recorded, mission launche -- as the work packet defines it
**Depends on**: Nothing
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 2 plans
- [x] 01-01-PLAN.md: baseline instrument and two-pole gates (wave 1)
- [x] 01-02-PLAN.md: `--check` validator, record baseline X, W0 done-gate evidence (wave 2)

### Phase 2: W1 Certified Durable Job Primitive store with fencing, lifecycle, job cla
**Goal**: W1 Certified Durable Job Primitive store with fencing, lifecycle, job cla -- as the work packet defines it
**Depends on**: Phase 1
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 2 plans (complete; 02-VERIFICATION.md passed)
- [x] 02-01-PLAN.md: fix F1/F2/F3 in place (wave 1)
- [x] 02-02-PLAN.md: durable_job store + tools/job.py, V-DJ gates with mutation drills (wave 1)

### Phase 3: W2 CPP integration of durable jobs into obligations, gsd_epoch child hold,
**Goal**: W2 CPP integration of durable jobs into obligations, gsd_epoch child hold, -- as the work packet defines it
**Depends on**: Phase 2
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans (complete; 03-VERIFICATION.md passed)
- [x] 03-01-PLAN.md: durable_job integration adapter (wave 1)
- [x] 03-02-PLAN.md: wire into obligations, epoch HOLD, card, carrier, verifier (wave 2)
- [x] 03-03-PLAN.md: wall-below-fresh-floor guard, launch finding 2 / D7 (wave 2)

### Phase 4: W3 Execution adapters local, claude carrier, Messages API async tools loo
**Goal**: W3 Execution adapters local, claude carrier, Messages API async tools loo -- as the work packet defines it
**Depends on**: Phase 3
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: TBD

### Phase 5: W4 Async router, dependency DAG, invalidation, backpressure, PreToolUse a
**Goal**: W4 Async router, dependency DAG, invalidation, backpressure, PreToolUse a -- as the work packet defines it
**Depends on**: Phase 4
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans
- [x] 05-01-PLAN.md: router + config + `job.py route` (tracer first), V-DJ-ROUTE router gates, off-switch and min-samples drills (wave 1)
- [x] 05-02-PLAN.md: dependency DAG, transitive invalidation, admission/backpressure, phase timings; cycle/closure/cap drills (wave 2)
- [x] 05-03-PLAN.md: PreToolUse advisory hook, settings_merger registration + diff, real-hook boundary gate, reachability wiring (wave 3)

### Phase 6: W5 Remote GEX44 adapter and Orca X JSON contract
**Goal**: W5 Remote GEX44 adapter and Orca X JSON contract -- as the work packet defines it
**Depends on**: Phase 5
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans
- [x] 06-01-PLAN.md: Orca X JSON contract uaef.job.v1 (tracer first): schema + in-repo checker, status/list/cancel/results --json, JSON error path, V-DJ-CONTRACT negative controls, Orca backlog item (wave 1)
- [x] 06-02-PLAN.md: remote GEX44 adapter over direct ssh, fake-transport V-DJ-REMOTE suite (sha + start_ticks drills), `job.py run --adapter remote`, reachability by name (wave 2)
- [x] 06-03-PLAN.md: certification script gated offline, live GEX44 run, 06-remote-live.json row PASS or UNVERIFIED, full regression (wave 3)

### Phase 7: W6 Compounding execution intelligence priors feeding the router with prov
**Goal**: W6 Compounding execution intelligence priors feeding the router with prov -- as the work packet defines it
**Depends on**: Phase 6
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans
- [x] 07-01-PLAN.md: D0 carry-ins (tracer first): router classes anchored to a command segment head (REGEX-PARITY negatives, CONFIG-SYNC), inline `remote:` worker refused with exit 2 + V-DJ-REMOTE-NO-LOCAL-SLOT inline pole and drill (wave 1)
- [x] 07-02-PLAN.md: duration priors (tracer first): transcript + store telemetry, versioned immutable prior table with provenance, temporal 70/30 held-out eval, router precedence measured > BETTER prior > static, `job.py priors build|show|eval|rollback`, off switch, V-DJ-PRIOR suite with MUT-SHUFFLE and MUT-PROMOTION (wave 2)
- [x] 07-03-PLAN.md: resource priors (peak RSS, p90, only-tightens + MUT-LOOSEN, CPU/RAM pins), real run over this host's transcripts -> 07-heldout.json with honesty gate, reachability, full regression (wave 3)

### Phase 8: W7 Adversarial certification, historical incident replay, benchmark X-pri
**Goal**: W7 Adversarial certification, historical incident replay, benchmark X-pri -- as the work packet defines it
**Depends on**: Phase 7
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans (complete; 08-VERIFICATION.md passed 29/29)
- [x] 08-01-PLAN.md: V-DJ-ADV tracer + faults 1-3, D0 carry-ins (wave 1)
- [x] 08-02-PLAN.md: faults 4-13 with drills, wall guard, liveness detector, historical replay report (wave 2)
- [x] 08-03-PLAN.md: router chooser, X-prime record, X-prime vs X comparison (wave 3)

### Phase 9: W8 Institutional promotion UKDL, tower constitutive baseline with detecto
**Goal**: W8 Institutional promotion UKDL, tower constitutive baseline with detecto -- as the work packet defines it
**Depends on**: Phase 8
**Requirements**: C:\Users\User\.claude\skills\claude-power-pack\.claude\worktrees\uaef\vault\plans\uaef-campaign-20261210.md
**Success Criteria** (what must be TRUE):
  1. The packet's acceptance for this phase holds, with evidence committed
**Plans**: 3 plans
- [x] 09-01-PLAN.md: tools/uaef_donegate.py tracer (one suite, one row, two-pole control), every row, reconciliation, negative controls (wave 1)
- [x] 09-02-PLAN.md: UKDL entries (tracer: one entry end to end), CLAUDE.md pointer, state-layer detector with both poles (wave 2)
- [x] 09-03-PLAN.md: recorded fresh-agent run, persistent_state B2 with ratchet control, ADV hardening, handoff, final donegate run and committed table (wave 3)

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. W0 Reality scan persisted, baseline benchmark X recorded, mission launche | 2/2 | Complete | 2026-12-10 |
| 2. W1 Certified Durable Job Primitive store with fencing, lifecycle, job cla | 2/2 | Complete | 2026-12-10 |
| 3. W2 CPP integration of durable jobs into obligations, gsd_epoch child hold, | 3/3 | Complete | 2026-12-10 |
| 4. W3 Execution adapters local, claude carrier, Messages API async tools loo | 2/2 | Complete | 2026-12-11 |
| 5. W4 Async router, dependency DAG, invalidation, backpressure, PreToolUse a | 3/3 | Complete | 2026-12-11 |
| 6. W5 Remote GEX44 adapter and Orca X JSON contract | 3/3 | Complete | 2026-12-11 |
| 7. W6 Compounding execution intelligence priors feeding the router with prov | 3/3 | Complete | 2026-12-11 |
| 8. W7 Adversarial certification, historical incident replay, benchmark X-pri | 3/3 | Complete | 2026-12-11 |
| 9. W8 Institutional promotion UKDL, tower constitutive baseline with detecto | 3/3 | Complete | 2026-12-11 |
