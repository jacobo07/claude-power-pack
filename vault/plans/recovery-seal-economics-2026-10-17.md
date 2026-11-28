---
covers: [recovery-seal, certified-validation-receipt, minimum-durable-completion-exposure, environment-capability-profile, ccr-compat-gate-seal]
status: PROPOSED 2026-10-17 (awaiting single Owner approval; nothing executed)
tier: SDD T3 (cross-cutting economic + proof + routing layer)
---

# Recovery-Seal Economics: backup of the inline Master Plan

## Reality Delta (measured 2026-10-17, read-only)
- Worktree `.claude/worktrees/ccr-v5`, branch `ccr/v5`, HEAD fc0ea499 (19:24, "widen COMPAT to 2.1.302 after UZ2"). Goal `ccr` root = this worktree.
- Compat-gate path set (all untracked): tools/ccr_compat_gate.py, tools/ccr_compat_probe.py, tools/test_ccr_compat_gate.py,
  mods/ccr-uz-probe/, vault/specs/ccr-compat-gate.md, plus 16 generated docs/{arch,changelog,constitution,prd}/ files for the 4 code paths.
- Foreign (do not touch): M tools/gsd_mission.py, M tools/test_accounting_authority.py, vault/plans/kernel-u*, vault/plans/uz-progress.md,
  vault/programs/ccr/unitzero/*, vault/programs/ccr/v5/WU-E0-*, evidence-E0.md, vault/specs/salvage/.
- File fingerprints now (sha256[:12]): probe 444768DE0B45, gate 6CF4C963B76C, test 0CB2C8F2CBF1, spec EC84FE6D5A1E. Last write 19:50:42.
- Proof carriers are TEMP files: compat_test.txt (19:50:07) PREDATES the last edits (stale); compat_test3.txt (19:55:15) postdates every file
  mtime and holds COMPAT_PASS=21/21. No content hash recorded anywhere => applicability is by mtime only => verdict PARTIALLY_APPLICABLE
  until a receipt binds the hashes above. (Proof-durability defect confirmed.)
- Host: `claude --version` = 2.1.302 at C:\Users\User\.local\bin\claude.exe. `check` = COVERED (policy lists 2.1.302). `plan` = ok:false,
  "no verdict for 2.1.302: run reprobe --confirm" (compat_test2.txt). That is the typed state CONFIRMED_PROBE_REQUIRED, emitted as generic ok:false.
- Git: bare `git` does not resolve in this shell; `C:\Program Files\Git\cmd\git.exe` exists. No durable handle recorded.

## Economic state (spend.journal.jsonl, seq 104-106)
- Lease L18, cap 2,500,000, used 2,277,702 => headroom 222,298.
- Session cfc0032e requested a productive reserve of 324,323 (per_call) => 2,602,025 > cap. Fence tombstoned it (reason budget_spent), then lease "exhausted".
- Therefore the fence worked. The defect is admission: nothing reserved a seal path before mutation began.
- Binding model observed: goal-binding/<sid>.json carries {goal, source, pid}. cfc0032e -> ccr (17:50). Newest record b2534d11 -> ql-exec.
  Session attribution (per sid) and lease/tombstone (per lease L18, per root) are already separate stores; the CLI answer "not bound" is
  consistent with a tombstoned session. Missing: ONE status view that prints session=UNBOUND + workspace=FENCED(L18 exhausted).
- Not read: lease/closeout/recovery reserve internals, Proof Graph/PCC (counts of those identifiers in this tree: only mission_spend.py,
  provider_routing/ledger.py, two tests). Proof Graph/PCC likely live in the pp-gsdx-pcc / pp-cpp-evc-evc5-pcc worktrees; owner map is R0 work.

## Stages (EXECUTION unless stated)
R0 Reality closeout + owner map (find canonical Proof Graph/PCC/econ owners; no duplicate system).
R1 Certified Validation Receipt (PLAN->EXEC only if schema owner unclear): subject paths+sha256, test fp, runner, host ver, exit, artifact, invalidators.
   Session/executor/pane change are NOT invalidators. States VALID_REUSE / INVALIDATED / PARTIALLY_APPLICABLE / UNKNOWN (UNKNOWN never PASS).
R2 Minimum Durable Completion Exposure + sub-reservations PRODUCTIVE/VALIDATION/SEAL/RECOVERY/CLOSEOUT inside one lease (PLAN->EXEC).
R3 Recovery Seal: OWNED_VALIDATED_PENDING_COMMIT + deterministic pathspec commit from SEAL authority. No post-cap bypass.
R4 Binding split: explicit status line; detach settles attribution only (PLAN->EXEC).
R5 Environment Capability Profile: Git/Python/Claude handles, PowerShell-native route, Bash-bridge ban; route compiler stops proposing it; guard stays.
R6 Typed compat states (CONFIRMED_PROBE_REQUIRED etc.) + Actionable Frontier hook.
R7 Residual Capital Compiler + AMBER/RED preemptive seal (PLAN->EXEC).
R8 Boundary Context for the recovery successor (receipt + HEAD + state + next obligation only).
R9 Self-host: seal compat gate, reprobe --confirm on 2.1.302 (~1.5M processed-token probe guard), persist verdict, recompute v5 frontier.
R10 Fault-injection matrix (20 tests from the brief). R11 Vault / FIOS / UKDL / CBR.

## Budget (processed tokens; judgement estimates, not measurements)
| Env | Lower | P50 | P80 | P95 | Hard | Notes |
|---|---|---|---|---|---|---|
| R0 | 0.15M | 0.3M | 0.5M | 0.8M | 0.8M | |
| R1 | 0.3M | 0.6M | 1.0M | 1.5M | 1.5M | |
| R2 | 0.4M | 0.8M | 1.4M | 2.0M | 2.0M | |
| R3 | 0.3M | 0.6M | 1.0M | 1.5M | 1.5M | |
| R4 | 0.2M | 0.4M | 0.7M | 1.0M | 1.0M | |
| R5 | 0.2M | 0.4M | 0.6M | 0.9M | 0.9M | |
| R6 | 0.2M | 0.4M | 0.6M | 0.9M | 0.9M | |
| R7 | 0.3M | 0.6M | 1.0M | 1.5M | 1.5M | |
| R8 | 0.2M | 0.4M | 0.7M | 1.0M | 1.0M | |
| R9 | 1.7M | 2.0M | 2.4M | 2.9M | 3.0M | dominated by probe guard 1.5M |
| R10 | 0.3M | 0.6M | 1.0M | 1.5M | 1.5M | |
| R11 | 0.1M | 0.2M | 0.4M | 0.6M | 0.6M | |
Infrastructure CAPEX (R0-R8, R10-R11): P50 ~5.3M, P80 ~8.9M, P95 ~12.9M. Seal+reprobe OPEX (R9): P50 2.0M, P80 2.4M.
Self-deflation rule: ship R1+R2+R3+R5 first (the kernel that prevents recurrence, P80 ~3.9M); R4/R6/R7/R8 only if R1-R3 land under P80.
