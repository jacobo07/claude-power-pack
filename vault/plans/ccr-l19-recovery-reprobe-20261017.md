---
covers: [ccr-l19-recovery, reservation-reconciler, side-effect-free-introspection, owner-recovery-decision, multi-plane-econ-status, governed-reprobe-2.1.302]
status: PLAN-AWAITING-OWNER-APPROVAL
date: 2026-10-17
sdd_tier: T2
---

# CCR L19 recovery + governed 2.1.302 reprobe -- Reality Delta and Master Plan

No ledger, probe, goal-budget or worktree state was mutated producing this plan. Scan used read-only folds and reads only.

## 1. Reality Delta (measured, with source)

| Fact | Value | Source |
|---|---|---|
| ccr-v5 worktree HEAD | 528186f8 on ccr/v5 | `git worktree list` |
| Goal ccr, lease L19 | cap 3,000,000; used 2,432,047; settled 1,393,547; open 1,038,500; reserves closeout 150,000 + recovery 350,000; succession `ccr:seal-compat-gate-2026-10-17`; NOT closed | GoalLedger fold, 113 rows |
| Programme | 253,000,000; executable headroom 11,063,549 | `econ_plane status` |
| L19 productive headroom | 3,000,000 - 2,432,047 - 500,000 protected = 67,953 | computed from the above (not read from code) |
| Open reservation tree of L19 | exactly ONE: `ccr:c43643a2...:3`, 1,038,500, base 1,393,547, per_call 207,700, written seq 113 | ledger row 113 |
| Owner of that reservation | bound session c43643a2 (the session that ran the incident), NOT the stray probe | row 113 `sid` |
| Stray probe sessions 23bff4a3 / 3cbaa0ff | ZERO ledger rows, no marks, no transcript found by `find_transcript` | fold + `ms.find_transcript` |
| probe-results.json `spent` | 349,436 = 180,952 + 168,484 (the two `total_processed` values) | arithmetic on the artifact |
| Process table | no claude/python process whose command line names c43643a2, ccr_compat or the stray sessions. Absence on a command-line match only; liveness of c43643a2 stays UNKNOWN until checked by session id | CIM query |
| Stray artifact | S1a PASS (sub_processed 34,022); S1b FAIL ratio 0.61 vs max 0.60 (20,625/34,022); only 2 cases present; host "2.1.302 (Claude Code)"; written by the ungoverned run | probe-results.json |
| Why `--help` ran the probe | `ccr_compat_probe.py` `main()` parses only `--selftest --cases --fresh --results` by `sys.argv` membership; no argparse, no `--help`; `__main__` calls main() | tools/ccr_compat_probe.py:26-220 |
| Gate is correct but bypassable | `ccr_compat_gate.py reprobe` refuses without `--confirm` (rc 2); the raw script has no equivalent guard | tools/ccr_compat_gate.py:113-119 |
| Econ plane verbs | `econ_plane.py` has ONLY `status` and `detach`. No settle / reconcile / release / successor / owner-decision verb exists | tools/econ_plane.py:133-153 |
| Status text defects | (a) line 77 prints "Admitted: the goal still holds at least one call" while productive headroom is 67,953 after protected reserves; (b) the same screen mixes scopes: "used 2,432,047 of cap 3,000,000" is L19, but "settled 239,040,053, reserved 2,396,398" are goal-wide across all leases; (c) one value for four authority planes | econ_plane.py:77, 99-100; live output |
| Prior claim to correct | The incident report says "multiple reservations"; the ledger shows one open reservation, owned by the model session, with the stray 349K entirely UNBOOKED | fold |
| Owner Option 1 durability | No typed recovery-decision store exists in econ_plane. OWNER_QUEUE files matched a loose grep on 'L19/reprobe/option' (2 hits); matched lines NOT yet read, so durability is UNVERIFIED, treated as not durable | grep |

## 2. Root-cause set (collapsed)

1. **R1 Introspection falls through to execution.** Raw probe lacks any pre-setup argument contract. Fix class: contract, not patch.
2. **R2 No kernel verbs for known recovery.** Settle-measured, release-orphan, close-lease, open-successor, and owner-decision do not exist providerless, so the only reachable path ran through a model that is (correctly) denied goal-budget mutation. This also explains the wrong "use detach" advice: detach is the only verb.
3. **R3 Spend not attributable at the boundary.** Child sessions of the probe never reach the ledger (no binding, no rows), so killed/finished probe spend is invisible. Not a reservation leak; a booking gap. Unknown is not zero.
4. **R4 Status collapses planes and scopes.** One "admitted" and mixed lease/goal figures.
5. **R5 Successor sizing ignores seal cost.** L19 gave 350K recovery + 150K closeout, nothing for verdict persistence between execution and settlement.

Items from the brief that the scan did NOT support as separate causes: a leaked reservation from the killed processes (they held none); a model touching goal-budget successfully (the guard refused it, as designed).

## 3. Design (reuse first, nothing rebuilt)

Reuse: GoalLedger (`mission_spend._goal_ledger`), `econ_plane` fold, `settle_stopped`/`tombstone`, `ccr_compat_gate`, certified validation receipt (not re-run: no invalidator exists), AMR recovery compiler, environment profile.

- **E1 Owner decision.** New verb `econ_plane decide --goal ccr --type RECONCILE_AND_REPROBE --by owner` appending a typed, hash-chained row to the goal ledger (write-ahead intent: lease L19, stray session ids, evidence file sha256, successor obligation). Reachable from hooks/econ_admission.js as an exact-match Owner message; never interpreted by a model.
- **E2 Reservation state machine.** Fold-derived states RESERVED / IN_FLIGHT / COMPLETED_UNSETTLED / SETTLED / KILLED_UNRECONCILED / ORPHANED / RELEASED / UNKNOWN, derived from the existing `state` field plus owner liveness by session id. UNKNOWN owner is never released. Sweep is anti-entropy only.
- **E3 Introspection + live admission.** argparse in the raw probe; `--help/--version/--describe/--dry-run` return before any setup. Live run requires a gate-issued one-shot execution descriptor (sha256 of host+cases+cap, expiry); absence refuses before process spawn. Simplest mechanism that holds the invariant: the gate passes a descriptor path via env; the raw script verifies it.
- **E4 Kernel transaction `SETTLE_MEASURED_AND_PREPARE_SUCCESSOR`.** Two-phase: PREPARE (read evidence, compute settlement, compute successor, write after-state to WAL) then COMMIT (settle, release, close/normalize L19, open successor, wake frontier). Refuses unless E1 decision exists; model callers refused (existing guard preserved, not weakened).
- **E5 Multi-plane status.** Seven lines: provider cognition / workspace mutation / economic-control mutation / productive execution / recovery actions / owner control / resource admission, with lease-scoped and goal-scoped figures labelled. Binding and fence reported as separate facts; detach never reports "unlocked".
- **E6 Partial evidence + Recovery Compiler.** Typed `PROBE_PARTIAL_UNCONFIRMED` sidecar for the stray artifact (file kept, sha256 recorded, never deleted); new strategy `SIDE_EFFECTING_INTROSPECTION_ACCIDENT`. Economic ledger and proof ledger recorded independently.
- **E7 Successor sizing.** Cap = execution forecast + VERDICT_SEAL + RECOVERY + CLOSEOUT, forecast from measured per-case cost (stray: ~175K processed per case, 2 cases = 349,436) times the number of cases the probe defines (not yet counted; E0 reads the case list). Not the 1.5M historical guard. Lease refused if seal/recovery do not fit.
- **E8 Fault matrix.** The 19 tests named in the brief, each driven from both poles; `--help` test asserts zero spawned processes and zero ledger rows.
- **Process receipts.** Governed probe records pid tree, exit code, termination reason, boundary ids, result path; descendants are tracked and terminated on cancel.

## 4. Mode by workstream

Reality delta EXECUTION (done). Owner decision EXECUTION. Reservation reconciler PLAN->EXECUTION (ownership is clear: GoalLedger; no ULTRA needed). CLI introspection EXECUTION. Probe admission PLAN->EXECUTION. Kernel transaction PLAN->EXECUTION. Multi-plane status EXECUTION. Session/workspace split PLAN->EXECUTION. Partial evidence EXECUTION. Recovery strategy EXECUTION. Successor sizing PLAN->EXECUTION. L19 canary EXECUTION. Reprobe EXECUTION. v5 continuation EXECUTION. No genuine foundational ownership conflict was found, so no ULTRA-PLAN.

## 5. Staged budget (ESTIMATES -- no measured basis yet except the probe spend; confidence low)

| Env | Scope | Model boundaries | P50 | P95 |
|---|---|---|---|---|
| E0 | rest of reality delta (probe case list, OWNER_QUEUE lines, session liveness) | ~6 | 0.4M | 0.8M |
| E1-E2 | decision verb + state machine + reconciler | ~25 | 1.5M | 3M |
| E3 | introspection + live admission | ~12 | 0.8M | 1.5M |
| E4 | kernel transaction + receipt | ~25 | 1.8M | 3.5M |
| E5-E6 | status planes + partial evidence + compiler | ~25 | 1.5M | 3M |
| E7-E8 | sizing + fault matrix | ~30 | 2M | 4M |
| E9 | L19 settle + successor + governed reprobe (OPEX, not CAPEX) | ~4 | forecast by E7 | -- |
| E10-E11 | v5 continuation, vault/FIOS/UKDL/CBR | ~20 | 1.5M | 3M |

Infrastructure CAPEX total P50 ~9.5M, P95 ~19M (estimate). The universal repair stays separate from CCR programme OPEX.

## 6. Authority and approval surface

- L20: programme executable is 11,063,549, so a successor fits inside already-approved programme authority. No new programme capital requested.
- CAPEX for the universal repair: a new infrastructure Goal vs an existing owner was NOT resolved by this scan (I did not enumerate goal-budget/index.json owners). E0 does that first; no duplicate Goal will be created.
- Packets/hashes: NOT prepared. The packet tooling was not exercised in this scan and I will not invent hashes. The only hash I can give is of this plan file, below.

## 7. Conditions for returning to the Owner

A new capital ceiling; a security-boundary change (the model goal-budget fence stays as is); an irreversible action beyond the one transaction described; a product decision; or an external/host limitation evidence cannot resolve. A confirmed near-threshold S1b is a measurement question first, not an Owner question.

## 8. Not yet done

Nothing was settled, released, opened, probed or deleted. Pending: arming the Ralph mission (`gsd_mission.py arm`) after approval, committing this plan, and the packets.
