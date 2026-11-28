---
covers: [amr-addendum, owner-escalation-gate, config-enforced-topology, capability-preflight, executor-loss-recovery, supervisor-actuation, blocked-state-validity, seo-geo-t1-recovery]
status: APPROVED 2026-10-13 (Owner "y": T3 scope + tokens A 20M / B 45M + SEO mission hours renewal + empty worktree/branch removal + local commits, no push)
tier: T3 (extends the global mission runtime beyond AMR's approved cost-hold scope)
parent: vault/plans/amr-autonomous-mission-recovery-20261013.md (APPROVED, writer session 43d7834b, ACTIVE)
---

# AMR addendum — decision, environment and executor-loss recovery; then SEO+GEO tranche 1

Source: Owner `/cpp-gsd-long` 2026-10-13 (pane 3a07d7a4). Merged INTO AMR, not a second programme.

## 1. Reality delta (measured 2026-10-13 12:06 local)

AMR: plan approved today (A 25M / B 60M, KSP-FUSION as its Obligation B). Writer = session 43d7834b (Core Files),
transcript written 12:00:49. Worktree `C:\Users\User\Apps\pp-amr-wt`, branch `amr/mission-recovery` @ 17e36abf,
0 commits of its own, uncommitted: `tools/mission_recovery.py` (22 KB), `tools/test_mission_recovery.py` (61/61 per
its transcript), `hooks/amr_fence.js`, edits to `tools/gsd_mission.py` (308 KB) + 2 hold tests. State: ACTIVE, PARTIAL.
Scope: holds of `kind=cost` only (`eligible`, `classify_failure` on hold_reason). No path for a host-BLOCKED or dead worker.

SEO mission `m-5cd1a041bc0f`: state BLOCKED, epoch 1, owner sid 1659fc31, pid 49584 GONE, no claude.exe carries the
sid; sweep logs `surface_blocked: host lists session blocked (no waitingFor)` on every pass since 10-12 14:23.
Idle 21 h 43 min. Caps 12 cycles / 24 h from 10-12 14:03 → wall-time expires 10-13 14:03.
kobicraft-web: main 5f4e1a5 (= my two local commits), origin/main d8ce79f, no push. Worktree
`.claude/worktrees/gsd-seo-geo-t1` on `gsd/seo-geo-t1` @ 5f4e1a5: 0 unique commits, `status --ignored` empty, no stash.
`.planning/config.json` `workflow.use_worktrees: false`. STATE.md unchanged since 10-12.
git: `C:\Program Files\Git\cmd\git.exe` exists; NOT on Machine or User PATH (only GitHub CLI dirs are).

## 2. Root causes

| Class | Verdict | Evidence |
|---|---|---|
| AUTHORITATIVE_CONFIG_NOT_ENFORCED / CONFIG_AVAILABLE_BUT_NOT_CONTROL_PLANE | CONFIRMED | `gsd_mission.py` never reads `.planning/config.json`; L785-792 pre-approve EnterWorktree/ExitWorktree for every worker |
| WORKTREE_POLICY_VIOLATION | CONFIRMED | worker's 1st mutating call = EnterWorktree, then manual `git worktree add` |
| ENVIRONMENT_PREFLIGHT_MISSING | CONFIRMED | `arm` probes trust only; no capability probe |
| TOOL_CAPABILITY_PATH_FAILURE | CONFIRMED, machine-wide | git absent from PATH; every estate script uses the absolute path, EnterWorktree cannot |
| OWNER_ESCALATION_FOR_LOCAL_DECISION | CONFIRMED | final turn: "Decision for you: worktree by absolute path or `! cd`?" |
| OWNER_ESCALATION_GATE_MISSING | CONFIRMED | only prose (memory feedback-unattended-run-accepts-recommended); nothing machine-checks a bg worker's question |
| SAFE_FALLBACK_NOT_COMPILED | CONFIRMED | worker improvised a second worktree |
| EXECUTOR_LOST_WITH_OPEN_GOAL | CONFIRMED | pid gone; GSD roadmap 0/8 phases |
| SUPERVISOR_OBSERVES_WITHOUT_RECOVERING / REPEATED_BLOCKED_STATUS_WITHOUT_TRANSITION | CONFIRMED | `1b27fbf6` (09-28) made "host-blocked parks BLOCKED, never relayed" a rule — right for a LIVE permission prompt, wrong once `waitingFor` is empty and the pid is gone |
| BLOCKED_STATE_WITHOUT_VALID_WAIT | CONFIRMED | `no waitingFor` + dead pid + no successor + no Owner packet |
| MISSION_STALLED_ON_REVERSIBLE_DECISION | CONFIRMED | 21 h 43 min |
| SUCCESSOR_EXECUTOR_NOT_LAUNCHED | CONFIRMED | ledger has no launch after epoch 1 |

Q1 why a worktree: the runtime itself advertises worktrees (pre-approved tools, M6 worktree-following code) and the
model chose isolation; nothing compiled topology from config. Exact model trigger: UNKNOWN (not needed for the fix).

## 3. Owner map

| Capability | State | Action |
|---|---|---|
| AMR state machine, residual, strategy id, lease pricing, PGO, fence hook | ACTIVE (43d7834b) | EXTEND after it lands: new trigger classes reuse it |
| Supervisor `plan_next`/`supervise` + sweep | ACTIVE | EXTEND: BLOCKED is classified, never parked untyped |
| Executor liveness (host listing + pid) | PARTIAL | CONNECT: `no waitingFor` + pid gone + no sid process → EXECUTOR_DEAD |
| Policy resolver / config loader | ABSENT | IMPLEMENT `tools/mission_policy.py` (pure): Owner > constitution > repo `.planning/config.json` > mission plan > runtime default > model |
| Topology admission (EnterWorktree, `git worktree add`) | ABSENT | IMPLEMENT: `use_worktrees:false` → tools not pre-approved + PreToolUse deny for mission workers, with provenance |
| Owner Escalation Gate | ABSENT | IMPLEMENT: Stop-time classifier on a mission worker's final turn; questions not in the admitted classes → RESOLVE_BY_POLICY/DEFAULT and the turn continues |
| Capability health registry + preflight | ABSENT | IMPLEMENT minimal: probes only for capabilities the compiled topology uses (git, EnterWorktree when worktrees allowed) |
| Fallback topology compiler | ABSENT | IMPLEMENT table: worktree → main tree when policy forbids or capability unhealthy |
| Programme authority / lease | PARTIAL (AMR) | CONNECT |
| UWCP, CCR, Agent teams | — | NO_WORK (single host; card ≤ 2.5 KB via AMR ContextImage) |
| KV / FIOS / UKDL / CBR | ACTIVE | EXTEND at close |

## 4. Contracts

Owner Escalation Gate — reaches the Owner ONLY: HR-04/deploy/live write, security/credential, irreversible or
destructive beyond mission-owned recoverable state, product/scope decision absent from plan, external
property/credential (e.g. GA4), Programme Authority exhausted, UNCLASSIFIED after bounded diagnosis.
Everything else: RESOLVE_BY_POLICY → RESOLVE_BY_EVIDENCE → RESOLVE_BY_DEFAULT (recommended option) →
RECOVER_LOCALLY → DURABLE_WAIT / EXTERNAL_WAIT. A real boundary emits a typed receipt to `vault/OWNER_QUEUE.md`
and the worker continues independent obligations (partial-blocker law).

Supervisor recovery authority (typed, nothing else): settle + fence a dead executor (AMR fence hook);
remove a mission-OWNED artifact only when proven empty (0 unique commits, clean `status --ignored`, no stash,
no live process cwd inside, created by the failed sid per its transcript) — otherwise QUARANTINE (rename, keep);
compile residual; price lease within authority; launch ONE successor via `launch_worker`; record PGO.
Never: push, deploy, live write, delete unproven state, raise authority.

Blocked-state validity: every non-terminal mission ∈ {active, successor_compiling, successor_ready, durable_wait,
external_wait, owner_boundary}. BLOCKED with empty `waitingFor` and dead pid → EXECUTOR_DEAD immediately
(semantic, no wall clock). Same observation twice without transition → `liveness_incident`, suppressed restatement.

Recovery transaction: CAS on the record (AMR `transition`), old sid fenced before launch, one pending launch max,
recursion cap 2 per unit with a different strategy id each, kill switch `CPP_MISSION_RECOVERY=off`.

## 5. Fault-injection matrix (deterministic fixtures, no waiting)

Config forbids topology · tool missing from PATH · tool unhealthy optional · unhealthy required · fallback exists ·
no fallback · reversible question · genuine Owner question · genuine external wait · dies before progress · dies after
partial progress · supervisor sees dead worker · supervisor restarts mid-recovery · stale BLOCKED · empty manual
worktree · worktree with dirty valuable file · worktree with unique commit · two writers · authority exhausted ·
launcher fails · successor dies at once · same strategy repeated · recovery controller crash. Each refusal paired with
an admitted control. Plus the SEO/GEO incident regression replayed from its real transcript/record shapes.

## 6. Sequencing with the active AMR writer

No edit to `pp-amr-wt` or `tools/gsd_mission.py` while 43d7834b is writing. Phase A0 (now-safe): new files only in a
new worktree `C:\Users\User\Apps\pp-amr-x-wt` (`mission_policy.py`, capability probe, gate, tests, incident fixture).
Phase A1 (integration into `gsd_mission.py`/supervisor): starts when AMR's branch carries its commit (machine check:
`amr/mission-recovery` ahead of main and its tree clean), rebased on it. If AMR stalls > 2 h with no transcript write,
integrate on top of its last commit, never its dirty tree.

## 7. SEO+GEO recovery (Obligation B), through the new runtime

dead worker fenced → policy says no worktree → manual worktree + branch proven empty (§1) → removed (else quarantined)
→ residual compiled from ROADMAP/STATE → lease (hours renewed, tokens from §8) → ONE successor on the main tree,
card: no EnterWorktree, absolute git path, local commits, no push, gate active → continue.
Residual: Ph1 SC3 SERP (10 families), SC4 intent→owner map with SG-IDs, URL inspection of money pages; Ph2 facts +
claims gate; Ph3 claim fixes; Ph4 /play hub + 3 landings + comparativa; Ph5 events code (receipt = EXTERNAL_WAIT GA4);
Ph6 GEO panel (depends only on Ph1 → runs in parallel); Ph7 = OWNER_BOUNDARY HR-04; Ph8 ratchet + 60-day backlog.

## 8. Budget (processed tokens)

A (addendum): semantic lower 4M · lower 7M · P50 12M · P80 17M · P95 26M · hard authority 20M (MEDIUM).
P50: delta 0.6 (spent) · fixture 0.5 · policy+config 1.2 · gate 1.5 · preflight+health 1.0 · env classifier 0.4 ·
fallback 0.6 · executor-loss 0.8 · supervisor actuation 1.5 · validity 0.6 · fencing 0.5 · PGO 0.3 · fault injection 1.8
· self-host 0.8 · KV/UKDL/CBR 0.8 · reserve 1.5 · meta tax 0.5 (≈ 15 at P80 shape).
B (SEO+GEO): semantic lower 12M · lower 20M · P50 30M · P80 40M · P95 55M · hard authority 45M (LOW-MEDIUM).
P50: recovery 0.6 · Ph1 3 · Ph2 3 · Ph3 2.5 · Ph4 8 · Ph5 2 · Ph6 3 · Ph8 2 · verification 2 · reserve 3 · closeout 1.
Existing authority: AMR's 25M/60M is sized and bound to cost-hold + KSP; the SEO mission has caps only (12 cycles /
24 h, expiring 14:03 today) and no token authority. Resources: one writer per tree; no Agent teams; at most one
read-only auditor on the gate + supervisor transition.

## 9. Returns to the Owner

This approval only. Afterwards: HR-04 per push/deploy, GA4 property + `NEXT_PUBLIC_GA_ID`, and any certified
Decision Packet. MOTD rename and KCOO P0-RED stay outside this tranche.
