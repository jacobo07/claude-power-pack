# CCR Cognitive Hypervisor - Master Plan (Reality Delta, 2026-10-16)

Status: PLAN ONLY. No mission launched, no lease armed, no capital applied, nothing committed.
Scan was bounded on purpose (weekly quota at 75%). Anything not read is labelled UNVERIFIED, never assumed.

## CORRECTION 2026-10-16 14:10 (supersedes sections 1, 41-43 where they disagree)
The scan read `vault/programs/ccr/RESUMPTION_FILE.md` (v4, last entry 10-14 21:03) and missed the CCR v5 programme (CLASE 2: stale state taken as current). Measured afterwards:
- `mission_spend goal-status --goal ccr`: settled 233,379,193 (not 113.3M); lease L17 cap 13,000,000, used 461,508, remaining 12,538,492 (packet `ccr-v5-kernel-2026-10-15`, scope Envelopes 0-3 only, Envelopes 4-6 excluded).
- v5 plan (`.claude/worktrees/ccr-v5/vault/plans/ccr-v5-economic-kernel-2026-10-15.md`) already covers: floor decomposition (~59K invisible), lean worker launch profile, boundary ledger + call-profile PGO, physical forecast gate, code-map page projection, fresh epoch per plan. Overlaps T1 (floor/carry curves) and part of T2.
- Not covered by v5: the durable weekly spend audit, and interactive main-session carry projection (v5 targets bg GSD workers).
- "4% of one week" is wrong: 233.4M is ~8% of this week's 2,865M processed (same unit assumed).
- MEASURED 2026-10-16 (release 0.1.0-54f1824b `hooks/policy.ts:8` `COMPAT = ['2.1.296']`; `register.ts:110` `compatible = COMPAT.includes(version)`; incompatible forces every non-off mode to shadow): of 71 CCR session-start receipts in the last 30h, 69 ran on host 2.1.299/2.1.300/2.1.301 with `compatible=false` (CCR shadow on ALL surfaces, subagents and units included) and only 2 ran on 2.1.296 with `compatible=true`. CCR enforced almost nowhere during the audit week. Default modes in policy.ts: subagent enforce, main shadow, unit enforce.
- Owner said `approve ccr T1+T2` on these stale numbers. Nothing was armed: no packet created, no lease, no ledger write. Invalidator in v5 packets: ledger drift above 2M from `measured_at_packet`, so a new packet needs fresh measures anyway.

## 0. Reality check (iteracion-avanzada-universal, Fase 1)
- Sources read: `vault/programs/ccr/RESUMPTION_FILE.md`, `CERTIFICATE-v4.md`, `NEGATIVE_KNOWLEDGE.md`, `vault/plans/ccr-mods-backend-2026-10-11.md` (matrix A), `mods/ccr-probe/hooks/register.ts`, `~/.claude/ccr/ACTIVE.json`, memory `project_ccr_runtime_installed`.
- Premise found false: the prompt treats CCR as a context-optimisation mod still to be evolved. CCR already has Stage 1-3 closed, release 0.1.0-54f1824b ACTIVE since 2026-10-14 21:03, 113.3M of 120M programme capital settled, certificate EFFECTIVENESS_PARTIAL. This is CLASE 2 (plan assumed repo state that was false): the plan must extend that state, not restart it.
- Premise found false: "CCR enforces". Subagents are enforced; the main session runs shadow (memory 2026-10-11, RESUMPTION). Whether main enforce is on in 54f1824b: UNKNOWN (A7 receipt `stage3/WU-A7.md` says DONE_WITH_LIMITS, not read in full).

## 1-2. Current reality and host version
- Claude Code installed: **2.1.301** (`claude --version`). Matrix A was pinned on 2.1.296. Drift = 5 releases. No `compat.json` found under `~/.claude/ccr`, so whether the version gate runs is UNVERIFIED.
- Live release 0.1.0-54f1824b; earlier 0d60014c, feaae8b0 kept for rollback (`tools/ccr_release.py rollback`). Receipts: 264 files / 65 MB under `~/.claude/ccr/state/receipts`; 139 files touched 10-13..10-16.

## 3. Mod capability matrix (source: plan A, types-verified on 2.1.296, runtime-probed in M1; NOT re-probed on 2.1.301)
| Surface | Class |
|---|---|
| prompt.compose / prompt.section / prompt.context / prompt.attachment | DIRECT_MUTATION (engine safety sections and Managed tier = PROTECTED_BY_HOST) |
| tool.describe (`isDeferred`) | DIRECT_MUTATION (deferral behind ToolSearch; never deletion) |
| tool.call / tool.check | FILTER_AUTHORITY (cannot weaken a managed or PreToolUse deny) |
| skill.prompt | DIRECT_MUTATION (expanded text) |
| agent.spawn | DIRECT_MUTATION (prompt/type/model) + DENY |
| session.append | DIRECT_MUTATION (rewrites a row before storage: basis of B5 projection) |
| session.compact | DIRECT_MUTATION; hook-driven compact under `-p` never returned (M1) so UNKNOWN for interactive |
| prompt.submit | FILTER_AUTHORITY (zero-model control path) |
| session.measure / usage | OBSERVE_ONLY |
| model.complete / classify | side call only |
| host system prompt core, transcript before a hook ran, managed tiers | PROTECTED_BY_HOST (Tier 4 floor) |
| MCP process lifecycle, transcript eviction of already-resident rows | NOT_EXPOSED / UNKNOWN: do not claim |

## 4. Owner map (no duplicates)
CCR plugin: `mods/cpp-cognitive-runtime`. Reuse: `tools/ccr_pgo.py`, `tools/ccr_release.py`, `tools/context_floor_census.py`, `modules/capability_runtime`, ASER/rotation, `gsd_mission`, `mission_spend`, capital-authority packets. UCVM/UTVM/SSM/UCWSM, Estate/Resource Governor, Technical Capital Allocator, Goal liveness, FIOS: UNVERIFIED this scan; Tranche 1 classifies them (PRODUCTION/PARTIAL/SHADOW/SPEC_ONLY/UNREACHABLE/DUPLICATED/MISSING) before any build.

## 5. Weekly audit reproduction (Epoch Zero, measured 2026-10-16)
Window 2026-10-14 17:00Z -> now; dedupe (message.id, requestId), junctions skipped, subagents included. 13,394 calls, 124 sessions, cache read 2,803.3M, cache write 62.1M, output 9.3M. Arithmetic checked: 2,803.3M / 13,394 = 209.3K cache-read per call (prompt figure confirmed).
Equivalent cost uses an ASSUMED Opus-class rate (5/25/6.25/0.5 per M); proportions only. Total 1,793 = 75% -> ~2,390 per 100%; last week hit 100% at 2,489.
Opus 80.9% (main 76.2%, subagent 4.7%); Sonnet 19.1%. Main 86.1%, subagents 13.9%. Context per call: >400K 15.1%, 200-400K 47.2%, 100-200K 33.1%, <100K 4.5%. First tool PowerShell 39.5%, Read 14.5%, Edit 9.0%, Grep 8.7%, Write 7.4%, MCP 7%. Full cache rebuilds 76 calls = 4.7%. Sessions/hour avg 11.1, peak 23.
Tooling status: scratchpad scripts only (`audit.py`, `drill.py`); not durable. Making it durable is Tranche 1 (`tools/token_ground_truth.py` already dedupes by the same key; extend it instead of a new tool).

## 6-8. Cache hit vs CWS; host floor vs CPP floor; launch-floor gap
- Cache hit = 97.8% (2803/(2803+62)). Not the lever. CRA (actual / minimum useful cache read) is UNKNOWN: no minimum-CWS estimate exists yet. Never report it as a number before Tranche 1 defines the proxy.
- Measured floors (RESUMPTION/evidence): default ~74-78K; CCR lean 21K (V1, haiku bounded lookup, tool schemas are most of that 21K, A2); real GSD workers 100-215K per call. Previous audit: session-start floor median 128K -> 116K.
- Gap hypothesis, supported by existing evidence: real workers are large because of CARRY, not launch floor. B3: carried thinking blocks = 40.8% of carry; B5: shell tool output carry -77% at answer parity (haiku canary). Controlled 10-16K workers never accumulated a transcript. To test in Tranche 1 from transcripts: per-session context growth curve (call index vs context).
- **Key diagnosis:** CCR's enforced savings land on subagents (13.9% of the week) and bounded lookups. Main sessions (86.1%) run shadow, so CCR as deployed cannot have reduced this week's main-session spend. The programme's own result on the real PlayerB driver was -0.2%.

## 9-38. Design: reuse, shadow first
Cognitive IR, five necessity gates, context compiler, page model, escape analysis, register allocation/spilling, semantic CSE, continuation object, resume amplification, tool/skill/memory/constitution linkers, model necessity and tier router, agent hypervisor, fork economics, tool execution compiler, lifetime governor, estate plane, bandwidth pressure, concurrency admission, deopt, hotspot profiler, workflow miner/JIT/AOT, institutional compiler, counterfactual receipts: all stay as the prompt specifies, with these evidence-driven amendments:
1. No new IR framework until a measured hotspot needs it (prompt: "no giant platform build without measured hotspot").
2. Order by weekly addressable spend: main-session carry (PowerShell/Read/Grep output rent) first, then resume amplification (>=15% of spend in the top-10 alone, lower bound), then Opus necessity for loop calls, then concurrency admission.
3. Known dead ends, do not retry: epoch rotation on PlayerB (-0.2%), One-Read (2.4% < 3% bar), docs-reset elasticity hypothesis, haiku harness without a ~1.5M guard (NEGATIVE_KNOWLEDGE.md).
4. Model routing: Opus loop calls (PowerShell/Read/Edit/Grep as first tool of the call) are the investigation target; do NOT downgrade blindly. Proof of necessity first, shadow route second.
5. Concurrency: use an economic/resource admission decision, no fixed Opus-session cap. Evidence to collect: productivity per session-hour vs concurrent sessions, from receipts + transcripts.
6. Compat kernel: add or verify a version gate pinned to 2.1.301 and re-probe the matrix before any promotion (the pin is 2.1.296).

## 39. Mode by workstream
Reality scan, matrix re-probe, audit tooling, telemetry: EXECUTION. Main-session carry enforcement: PLAN then EXECUTION. Model necessity/router, agent governor: PLAN then shadow EXECUTION. Epoch/continuation: PLAN then EXECUTION. Estate controller: PLAN. Workflow mining: EXECUTION. Institutional compiler: PLAN then EXECUTION. Canaries: EXECUTION. ULTRA-PLAN: only if a canonical-owner conflict appears (none seen).

## 40. Micro-commit strategy
Pathspec-scoped commits on `ccr/v4` worktree for mod code; `tools/` and `vault/` in the main tree only for files nobody else has dirty (shared tree, 1000+ foreign dirty files). One commit per: version gate, audit tool extension, carry-curve report, main canary patch, receipts. Verify `git log -1 --format=%s` after each.

## 41. Staged budget (unit = processed tokens incl. cache reads, as in the CCR ledger)
Basis: measured Stage 3 units (1.7M-6.4M each, A2 4.3M/51 calls). `ccr_pgo` class forecast is 93% wrong, so these are NOT its output. Confidence LOW except T1.
| Tranche | Scope | Sem. LB | Lower | P50 | P80 | P95 | Hard authority | Conf. |
|---|---|---|---|---|---|---|---|---|
| T0 | reality + matrix (this scan, partly done) | 0.8M | 1M | 2M | 3M | 4M | spent | med |
| T1 | audit tool durable + carry curves + classify owners + 2.1.301 re-probe | 1M | 1.5M | 2.5M | 4M | 6M | 4.5M | med |
| T2 | main-session carry projection: ONE canary class, shadow then enforce on 1 pane | 2M | 3M | 5M | 8M | 12M | 9M | low |
| T3 | model/tool/agent necessity shadows | 3M | 4M | 6M | 10M | 15M | not requested | low |
| T4 | epoch + continuation canary (resume amplification) | 3M | 4M | 6M | 10M | 15M | not requested | low |
| T5 | estate pressure shadow | 2M | 3M | 4M | 7M | 10M | not requested | low |
| T6 | first workflow compiler | 3M | 4M | 6M | 9M | 14M | not requested | low |
| T7 | institutional compiler | 2M | 3M | 5M | 8M | 12M | not requested | low |
| T8 | cross-class canaries + global shadow | 6M | 8M | 12M | 20M | 30M | not requested | low |
| T9 | CBR + longitudinal CI | 2M | 3M | 4M | 6M | 9M | not requested | low |
Capital self-deflation: before each tranche re-forecast from the previous measured spend; T3+ amounts are placeholders for sizing only and carry zero authority.

## 42-43. CAPEX / amortization (projected, not realized)
Blended rate this week: 1,793 equivalent / 2,865M processed = ~0.63 per M. T1+T2 at P80 = 12M = ~7.5 equivalent = 0.42% of one week. Break-even needs a saving of about 0.4% of one week's spend, sustained once. Observed saving: NONE yet; every figure above is projected. Programme to date (113.3M settled) ~= 4% of one week of this account, so the direct CCR bill is small next to the 124-session burn; the lever is what CCR changes in those sessions.
Minimum immediate capital: T1 + T2 only, hard authority 13.5M (4.5M + 9M), from the remaining 6.7M of the 120M envelope plus a raise of ~6.8M the Owner must grant, OR T1 alone (4.5M) inside the remaining envelope.

## 44. Conditions for the next tranche
T2 starts only if T1 shows (a) a carry curve where tool-output rows are >=25% of context at call 30+ in at least 2 of the top-5 projects, and (b) the version gate/re-probe passes on 2.1.301. T3 starts only if T2 shows a measured main-session saving >=15% at answer parity (n>=3 per arm), else CCR closes at PARTIAL and capital returns.

## 45. One-click Owner approval
Phrase: `approve ccr T1` (4.5M hard authority, no raise needed) or `approve ccr T1+T2` (13.5M, needs the raise). Excluded: Stage 4, any global enforce, settings.json, push, LuckyArena Lobby, T3+. On approval the packet is built and armed in ONE call (memory: arm+envelope+admit together); work runs as declared Work Unit workers, never from this pane.

## v5 FOLD-IN (Owner decision 2026-10-16 14:20, "Fundir en v5"; replaces sections 41-45 funding)
Capital: ZERO new. No packet, no lease, no ceiling change. T1 rides lease L17 (remaining 12,538,492) as a deliverable of v5 Envelope 1/2 under that envelope's own hard cap (Env 1 2.5M, Env 2 2.0M). If T1 does not fit its cap it returns to the Owner; it does not borrow from Env 0/3.
Executor: the packet-bound slim unit v5 already defines (`arm-chain`, lean launch, main thread, no Agent). Never this pane (memory: coordinator pane is the overrun). Arming a unit is a v5 step; this plan arms nothing.

**Epoch Zero, frozen.** Window `2026-10-14T17:00:00Z` -> `2026-10-16T11:32:04.530Z` (the 13,394th call by timestamp). Reproduces exactly: 13,394 calls, 124 sessions, cache read 2,803.3M (measured 2026-10-16 with scratchpad `window.py` over `audit.py`). Later calls (13,881 at 12:11Z) are outside the baseline.

**T1 deliverable (extend `tools/token_ground_truth.py`, no new tool):**
1. `--since/--until` ISO timestamps; dedupe key (message.id, requestId), last copy wins (already the tool's contract); skip junction dirs; include `subagents/`; group by project, session, model, hour, context band (<50K, 50-100K, 100-200K, 200-400K, >400K), first tool, main vs subagent.
2. Per-session context growth curve (context tokens vs call index) and a tool-output-row share estimate, labelled PROXY (transcripts carry usage, not per-row token counts).
3. Output is a deterministic markdown + JSON report; no model call.
4. Gate `tools/test_weekly_audit.py` (V-AUDIT-*): duplicated line counts once; junction not double counted; subagent rows included; empty window returns ABSTAIN, never 0; frozen-window reproduction of the Epoch Zero numbers above within 0.5%; a mutant that drops dedupe must turn the gate red.
5. Cost columns use a stated rate table; shares are the claim, dollars are labelled equivalent.
Done = gate exit 0 on real transcripts, report pasted, committed path-scoped on the ccr/v5 worktree (not the dirty main tree).

**T2 is NOT funded.** v5 excludes Env 4-6 productive work, and v5 targets bg workers while T2 targets interactive main sessions. T2 returns to the Owner as a fresh decision only after: v5 Env 0 is live (so the unit runs under the next-call gate) and T1 shows tool-output rows >= 25% of context at call 30+ in at least 2 of the top-5 projects. Its numbers must be re-forecast from T1's measured curves, not from section 41.

## UNIT ZERO - restore CCR enforcement on the live host (Owner go 2026-10-16, "y"; runs BEFORE T1)
Why: release 0.1.0-54f1824b pins `COMPAT=['2.1.296']` (`hooks/policy.ts:8`); host auto-updated to 2.1.299-2.1.301, so 69 of 71 session starts in 30h had `compatible=false` and every mode ran shadow. A T1 baseline taken in that state would measure CCR-off and call it Epoch Zero for CCR.
Scope (deliverable of v5 Envelope 1, inside its own hard cap, no new capital): 
1. Re-probe the matrix on the exact host (`mods/ccr-probe`, headless `-p --plugin-dir`, haiku, guard ~1.5M per V1 lesson). Per surface record what 2.1.301 does vs plan matrix A (pinned 2.1.296).
2. Gates green on the host being certified: plugin test (38/38 at last release), `tools/test_ccr_release.py` (20/20), `tools/test_ccr_main_shadow.py` (11/11), estate gate rc 0.
3. Widen `COMPAT` only to versions the probe verified (explicit list, no range, no wildcard); unverified versions keep degrading to shadow.
4. Release through `tools/ccr_release.py` from the ccr/v5 worktree with rollback ready; never hand-edit `~/.claude/ccr/releases`. Not mid-PlayerB attempt.
5. Proof: next-day receipts show `compatible=true` on new session starts of the certified version, and subagent attach receipts show `replace` again.
Follow-on (separate unit, v5 Env 1/2): a version gate that re-probes on every host update, so the next auto-update does not silently turn CCR off again.
Stop-loss: probe or any gate red -> do not release, return the finding; unit above 1.5x its envelope P50 twice -> Owner. Kill switch: `python tools/ccr_release.py off`; rollback: `tools/ccr_release.py rollback`.
Order: unit zero, then v5 Env 0 landing as planned, then T1 (its gate reports CCR mode per session so the baseline states what CCR was doing).

## Done-gate reminders (Production Reality)
Cache hit is not small CWS. Hook exists is not enforcement. Shadow saving is not production saving. Lower Opus share is not better economics. A projected figure stays labelled projected.
