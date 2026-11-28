---
covers: [ccr-next, ccr-n0, ccr-n1, ccr-n2, ccr-n3, ccr-floor-diet, ccr-compat-autowiden]
status: AWAITING OWNER APPROVAL (2026-10-24). Nothing armed, nothing released.
mode: PLAN + EXECUTION. No ULTRA-PLAN: the reality scan found no unresolved foundational ownership conflict.
---

# CCR-NEXT: Master Plan (Reality Delta 2026-10-24)

## 0. Verdict
Three premises of the brief are false on the installed host. The plan is built on what is true:
1. **CCR controls almost nothing this week.** 186 of 238 CCR starts since 2026-10-18 (78%) ran with `compatible=false`, so every surface was in shadow. The host auto-updated 2.1.302 -> 2.1.310 in 7 days. `COMPAT=['2.1.296','2.1.302']`. This is the third time (10-16, 10-17, now), so it is CLASS 0 (recurrent).
2. **Main sessions are in shadow by design** (`DEFAULT_MODES.main='shadow'`, no `modes.json`). Main sessions = 84% of laptop spend. Even with compat fixed, CCR as built cannot move most of the bill.
3. **The largest measured resident rent is our own content, not host internals**: instruction files ~90 KB/session, skill listing ~30 KB, agent listing ~27 KB, all carried on every call.

So the first slice is a durable fix for compat drift plus a canary of the "resident floor diet". The JIT, Work IR, superoptimizer, CoW and semantic cache are deferred, because nothing measured today justifies them.

## A. Measured reality

1. **Claude Code version:** 2.1.310 on the laptop (binary 2026-10-23 23:42) and on GEX44.
2. **Mod API fingerprint:** a string scan of `claude.exe` found 104 names. Relevant ones: `prompt.{attachment,compose,context,section,submit}`, `session.{append,compact,measure,usage,messages,send,receive,model,turns}`, `tool.{call,check,describe,list,output,register}`, `skill.prompt`, `agent.{offer,spawn,list,register}`, `turn.{start,step,complete,abort}`, `model.{complete,classify,fork}`, `ui.{status,panes,ask,render,...}`, `telemetry.*`. **Existence is not power:** CCR only uses the ones listed in §9-11. The rest are UNKNOWN until N1 probes them.
3. **Managed security:** not scanned in this delta (no managed policy file was read). UNKNOWN; this is part of N1.
4. **Host modes:** CCR loads in interactive and headless (`--bg`) mode on the laptop (238 starts ≈ 240 sessions). On GEX44, `~/.claude/ccr` is empty, so CCR is not active there (8.7% of the week). Team agents and forks: no probe. UNKNOWN.
5. **CCR architecture today:** a mod `cpp-cognitive-runtime` (release `0.1.0-f79e3c46`, 2026-10-17), released with `tools/ccr_release.py`. Python kernel in PP (goal ledger, capital packets, missions, rollover capsule). Work in `ccr/v5` (HEAD `f1645aae`, 45 dirty files, chain parked by UEK).
6. **CCR-H today:** `register.ts` + `policy.ts` (~55 KB TS).
7. **CCR-K today:** `tools/mission_spend.py` (goal `ccr`: 305.1M settled, programme 653M, lease L30 cap 70.7M, used 15.6M, **55.2M remaining**), `state/capital-authority`, `gsd_mission.py`, `kclear/kresume` capsules, economic-incident ledger.
8. **Provider-boundary coverage:** `turn.step` observes every main and subagent step where the mod loads: ~91% of the week's spend observed (laptop), 0% on GEX44. **Hard control (deny/route): 0%.** No probe shows that `turn.step` can deny or change the model. UNKNOWN.
9. **Agent coverage:** `agent.spawn` observe-only (receipt). Subagent attachments rewritten (DIRECTLY_ENFORCED only when compatible, so 22% of starts this week). `agent.offer` exists, unprobed.
10. **Tool coverage:** `tool.describe` -> `isDeferred` only in Work Units. `tool.call` Bash/PowerShell -> output projection (units/project). Main: shadow.
11. **Session coverage:** `session.append` observe-only. `session.compact` replaceable (opt-in `CCR_PIXEL_GC`). Row rewrite: UNKNOWN.
12. **Context composition (main, receipts since 10-18, medians):** instructions 89.8 KB (~22K tok), skill_listing 30.1 KB (~7.5K), agent_listing 27.3 KB (~6.8K), system sections 7.4 KB (~1.9K: memory 2.1 KB, lean_body 2.0 KB, bg-session 2.0 KB), SessionStart hooks 6.6 KB (~1.6K), MCP instr 2.1 KB, env 1.6 KB. **~41K attributed of a ~107K first call. ~66K unattributed** (host base prompt + schemas of 142 offered tools + first prompt). Tool schemas are not receipted.
13. **Successor boot:** median 112K (vs 107K fresh, so the `/kresume` body + capsule ≈ 5K). The 7% of chain cost spent on boot is the arrival cost. The real cost is the **floor riding all ~300-700 calls of each successor**.
14. **Tool/skill/agent residency:** 142 tools offered (some deferred), >300 skills and >90 agents listed in full on every call. The `page` tool (paging skills/agents/mcp/file) exists and works, but nothing withholds the listings in main.
15. **Row growth (main, chars since 10-18):** engine-injected rows 57.0M, assistant text+thinking 20.0M, **Read 19.4M**, **PowerShell 9.1M**, hook rows 6.9M (192K rows), Grep 3.3M, Skill 1.0M.
16. **Cache rebuild causes (audit 10-24):** 12.7% of the week. >60 min idle 5.4%, first call 4.9%, <5 min same model 2.0% (cause UNKNOWN; model-switch hypothesis falsified 136/137). New testable hypothesis: `deferred_tools_delta` (887 events) and `mcp_instructions_delta` (552) mid-session, from MCP servers connecting late, change the tool prefix.
17. **Status model tax:** not measured. Mission `status` and goal-status are already providerless. UNKNOWN, low priority.
18. **Fork economics:** subagents = 12.7% of spend (laptop 7.6%, GEX44 5.1%). No measurement of fork vs clean. DEFERRED.
19. **kresume/ASER economics:** 61 successors = 56% of spend, median 112K -> 452K, 43% of their cost above 300K, 60% Opus. CCR's `rotate_advice` (break-even) exists, but it is observe-only and no main driver obeys it.
20. **Weekly hotspots (measured today, not inherited):** 30,877 calls, 240 sessions, cache read 64%, write 24% (101 of 138M at 1h TTL), output 12%. Concurrency avg 6.2, peak 19. 15 mission records RUNNING + 6 BLOCKED (liveness not verified, status reports CODE DRIFT on 26). 4 MISSION_AUTHORITY incidents on 10-22/23 (e.g. m-ce2bacd4cbb0 83.8M against 45M authority).
21. **Overlap with existing systems:**
    - PRODUCTION-in-shadow: mod CCR, linkers, `page`, `rotate_advice`, PGO class models.
    - PARTIAL: `ccr_compat_gate.py` (check works, gives UNCOVERED today; reprobe needs `--confirm`; no automatic path).
    - OPT-IN: pixel GC, main-lean canary.
    - PRODUCTION: Economic Kernel / missions / capsules.
    - UEK: plan awaiting approval, lease exhausted.
    - UCVM, UCRE, UCRL, SSM, Cognitive Memory Fabric, Work IR, JIT: **UNVERIFIED in this delta**, not "missing". N2 inventories them before anything new is built.

## B. Target architecture

22. **CCR-H / CCR-K:** already split de facto. H = the TS mod (version-specific, no canonical truth). K = the PP Python state and ledgers. It is formalized with a one-page ownership doc and a test that fails if `register.ts` writes canonical state outside `ccr/state`. No extraction. That is not ULTRA-PLAN.
23. **Boundary Context Compiler:** its minimum version is the "floor diet" of §31-33/49/60, applied by the existing linkers in **main canary** mode. A per-boundary compiler is not built until N1 proves `prompt.*` can rewrite main every turn.
24. **Model Necessity Gate:** DEFERRED. There is no proven surface that denies a model call. Building it on observation would be a fantasy guarantee.
25. **Boundary DVFS:** DEFERRED, same reason (`session.model` unprobed). Available today: model per mission/agent at launch.
26. **Session Row Virtualizer:** extend `projectShell` (already real in units) to the main canary for PowerShell/Bash. For Read (19.4M chars), `tool.output` is probed first.
27. **Semantic GC:** only pixel GC exists. The general version is DEFERRED until row rewrite is proven (N1).
28. **Context Object Leases:** DEFERRED (depends on 26-27).
29. **Minimum CWS Certificates:** DEFERRED. A canary needs a baseline before it can be certified.
30. **Context Superoptimizer:** DEFERRED.
31. **Tool demand paging:** after the N3 flamegraph. If tool schemas are a large part of the 66K, extend `tool.describe` deferral to the main canary.
32. **Skill demand paging:** the main canary withholds `skill_listing` (~7.5K tok/call) behind `page kind=skills`, with a keyword whitelist (always-on skills).
33. **Agent definition paging:** same with `agent_listing_delta` (~6.8K tok/call).
34. **Capability Linker:** the `page` tool already is one. Not extended.
35. **Agent admission:** observe + receipt (exists). Deny: DEFERRED until `agent.spawn`/`agent.offer` are probed.
36. **Fork economics:** DEFERRED (18).
37. **Semantic CoW:** DEFERRED, no ROI.
38. **Workspace binding:** already exists in K (AMCR `binding`). Agent cwd: probe in N1.
39. **Cognitive transport:** DEFERRED.
40. **Cognitive DMA:** DEFERRED. Missions already settle without a model (sweep).
41. **Model sidecars:** `model.complete`/`classify`/`fork` exist. **Not used** until there is an economic gate. The probe itself charges against the lease (§42).
42. **Recursive admission:** every probe and CCR worker charges against goal `ccr`. No exemption.
43. **Mission Console:** DEFERRED. `ui.status` already shows the CCR mode. Extending it (to show `compatible=false` in red) is part of N1, at ~zero cost.
44. **Cognitive PMU:** already exists as receipts (`call`, `row`, `attach`, `compose`). Only tool-schema bytes and rebuild fingerprints are added.
45. **Context Flamegraph:** N3. A deterministic script over receipts + transcripts: per-source attribution of the first call and of the carry.
46. **Cognitive Profiler:** DEFERRED (needs 45).
47. **Global Semantic Cache:** DEFERRED.
48. **Long Input Compiler:** pasted PRDs = 8% of the week. Cheap solution, outside CCR: "store once + reference". Cataloged as candidate B4. Not built now.
49. **Memory virtualization:** the `memory` section is 2.1 KB (small). MEMORY.md is 21 KB, near its limit. Compact it outside CCR (immediate ROI, no code).
50. **ASER / transparent epoch:** B1 (conditional). `rotate_advice` -> driver that rotates kresume chains by break-even, not by a fixed threshold.
51. **Optimal Epoch Controller:** = B1, using the existing `breakeven` model.
52. **Session reuse optimizer:** B2. After >60 min idle (5.4% of the week): fresh epoch vs rebuild, decided with `rotate_advice`.
53. **Cache fingerprints:** N3b. Join rebuilds with `*_delta` receipts by session/timestamp. Outcome: a confirmed or falsified cause.
54-58. **Cognitive JIT, Work-Class Compiler, PGO, Deopt, Tool/Proof/Agent fusion:** DEFERRED. The PGO class models are stale (10-15) and there is not one Work Class with stable measured profiles. Building a JIT without a profile is the ROI anti-pattern the brief itself forbids.
59. **Constitution Compiler:** DEFERRED. Only §60 is done.
60. **Instruction elimination:** the linker already measures it.
    - `unlinked` = 21.6 KB/session (~5.4K tok) droppable today.
    - `untriaged` = 19.8 KB/session (triage in A4).
    - `always` = 52.6 KB/session: global + PP + project CLAUDE.md files and rules. **Retiring "always" doctrine is an Owner decision.** A4 produces the per-file candidate list with estate rent, and changes nothing without approval.
61. **Prompt Rule Debt:** metric = `always` bytes × main calls/week. Baseline today ≈ 52.6 KB × 27.6K calls ≈ 1.45 GB of carried text/week.
62. **Performance CI:** minimal version in A4: a test that fails if the canary floor goes up >5% without a waiver. The full version is DEFERRED.
63. **Self-evolution mining:** DEFERRED. The weekly audit (scripts from 10-24) becomes `tools/ccr_weekly_loss.py` (A1, deterministic).
64. **Optimization payback:** every canary reports predicted vs realized. If A4 realizes <1% of the weekly in its first week, the programme stops (breaker).
65. **Platform tax:** goal `ccr` = 305M settled ≈ 4.7% of one week's processed tokens (~6.5B). Each new tranche needs a measured canary before the next one is funded.
66. **Host upgrade compat (P0, A0):** turn the manual remedy into a pipeline:
    - `check` on every SessionStart (cheap, no model);
    - `reprobe` (haiku, guard 1.5M) when the version is new;
    - automatic release only if S1b/S2/S3/S4 PASS and the Owner pre-authorizes it (Q2);
    - otherwise a red `ui.status` + a notice.
67. **Provider sovereignty:** K does not import anything from Claude. H stays a driver. Unchanged.

## C. Execution

68. **Mode per workstream:**

| Stage | Mode |
|---|---|
| A0 compat pipeline | EXECUTION (spec exists, DRAFT 10-17) |
| A1 coverage census + weekly loss tool | EXECUTION |
| A2 flamegraph + tool-schema receipts | EXECUTION |
| A3 rebuild fingerprint | EXECUTION |
| A4 floor-diet canary on `/kresume` successors | PLAN (1 page) then EXECUTION |
| A5 main-canary row projection | EXECUTION (extends `projectShell`) |
| B1-B4 | PLAN, only if A meets its gate |
| Everything else | DEFERRED |

ULTRA-PLAN: none.

69. **Micro-commits** (one causal unit each, pathspec-scoped, gate before every commit):
    - `fix(ccr-compat)` reprobe 2.1.310
    - `feat(ccr-compat)` session-start check + red status
    - `feat(ccr-compat)` probe-gated widen (if Q2=auto)
    - `feat(ccr-pmu)` tool-schema byte receipts
    - `tool(ccr)` weekly loss
    - `tool(ccr)` flamegraph
    - `tool(ccr)` rebuild fingerprint
    - `feat(ccr-canary)` listings paging on successors
    - `feat(ccr-canary)` instruction linker enforce on successors
    - `test(ccr)` floor-budget gate
    - `feat(ccr-canary)` shell projection on successors
    - `kb(ccr)` UKDL/vault per bug

    Worktree `.claude/worktrees/ccr-next`, branch `ccr/next` from `ccr/v5@f1645aae`. The 45 dirty files of ccr-v5 are not touched.

70. **Token budget (goal-ledger processed tokens):**

| Stage | Lower bound | Lower | P50 | P80 | P95 | Boundaries | Avg CWS | Deterministic |
|---|---|---|---|---|---|---|---|---|
| A0 compat | 1.5M (probe) | 3M | 5M | 8M | 12M | ~60 | <150K | 70% |
| A1 census | 0.5M | 1.5M | 3M | 5M | 7M | ~30 | <120K | 90% |
| A2 flamegraph | 1M | 3M | 5M | 8M | 11M | ~50 | <150K | 80% |
| A3 fingerprint | 0.5M | 1.5M | 3M | 5M | 7M | ~30 | <120K | 90% |
| A4 floor canary | 3M | 6M | 10M | 16M | 22M | ~120 | <180K | 50% |
| A5 projection | 2M | 4M | 7M | 11M | 15M | ~80 | <160K | 60% |
| **Tranche A** | **8.5M** | **19M** | **33M** | **53M** | **74M** | | | |

    **HARD AUTHORITY = 55M** (remaining in lease L30; no new capital). Above P80 the breaker parks and returns to the Owner. Confidence: medium on A0-A3 (deterministic), low on A4-A5.
    Tranche B (B1 epoch controller ~12M P50, B2 idle reuse ~5M, B3 agent cwd/admission ~6M, B4 long-input ~5M) is **not funded** and requires a new act by the Owner after A's gate.
71. **Expected context savings (API-eq cost of the week, from today's receipts):**

| Lever | Saving |
|---|---|
| Listings paging on successors | -14K tok/call ≈ 3.6% if applied to all main, **≈2% on successors only** |
| Instruction linker `unlinked` | -5.4K tok ≈ 1.5% (0.8% successors only) |
| Triage of `untriaged` | ~0.7% |
| Doctrine retirement (Owner) | ~1.8% |
| Compat fix (restores enforce on subagents/units) | UNMEASURED (subagents = 12.7% of spend) |
| Row projection | P50 ~1-2% |

    **Tranche A, P50 ≈ 3-5% of the week; P80 ≈ 7-8%** if the canary is extended to all main sessions after its gate.
72. **Calls eliminated:** ~0 in Tranche A. Tranche A reduces CWS, not boundaries. The brief's call-elimination promises (Necessity Gate, JIT) depend on surfaces that are not proven.
73. **Payback:** 3% of the week ≈ 195M processed/week against 33M P50 ⇒ payback < 1 week **if realized**. History: the 10-04 optimization spent ~10x what it saved. That is why the gate requires realized saving ≥1% of the week before funding B.
74. **Owner authority required:** Q1-Q4 below.
75. **Hashes / receipts:**
    - PP HEAD `b5101152`; ccr/v5 HEAD `f1645aae`; active release `0.1.0-f79e3c46`; host `2.1.310`; compat gate verdict `UNCOVERED`.
    - goal `ccr` lease L30 (remaining 55,182,168); uek lease L1 exhausted.
    - Plan SHA-256: printed at approval time (this file is the canonical copy).
76. **Approval surface:** see the end of the chat message.
77. **When it returns to the Owner:**
    - spend above P80 of Tranche A (53M);
    - a canary that worsens quality or breaks a gate;
    - a "doctrine retirement" list to approve;
    - Tranche B;
    - a probe that shows a capability that changes the architecture (e.g. `turn.step` can deny);
    - a hook/settings registration (HR-001);
    - any irreversible action.

## D. Owner questions (asked once)
- Q1: Approve Tranche A within lease L30 (hard authority 55M, no new capital)?
- Q2: Compat policy: (auto) release automatically when the 4 required probe cases pass on a new version, or (manual) keep the spec's "never auto-widen" and accept a red status + notice?
- Q3: Canary scope: only `/kresume` successor sessions (56% of spend), or also interactive main sessions?
- Q4: Start: after the weekly reset (~02:00 25/10, recommended) or now (19% of quota left)?
