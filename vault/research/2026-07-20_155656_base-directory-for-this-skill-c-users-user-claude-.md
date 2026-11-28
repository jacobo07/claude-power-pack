# Governing AI Coding Agents: Context Files, Skill Libraries, Supply Chain, and Operator Risk

**Scope:** `C:\Users\User\.claude\skills\claude-power-pack`
**Report type:** Consolidated research synthesis — instruction-layer economics, skill activation, agent security, and governance/compliance posture
**Date:** 2026-07-20

---

## 1. Executive Summary

The research converges on a single uncomfortable thesis: **the instruction layer and the skill layer of agentic coding systems behave like production infrastructure, but almost nobody governs them that way.** Four independent failure surfaces recur:

1. **Context bloat is negative-yield.** More rules make agents worse across *all* rules, not just marginal ones, while raising inference cost.
2. **Skills do not self-activate.** A curated playbook library reaches at most ~79% activation even with explicit prompting; without it, agents skip skills routinely.
3. **The skill supply chain is unvetted and materially hostile.** ~47,000 skills across ~6,300 repositories, with a measured 36.8% malicious rate in marketplace-distributed plugins.
4. **Application-level safeguards are structurally unsound.** An agent's sandbox runs at the user's privilege inside the agent's own process; a manipulated agent can disable its own controls (27.7% policy-violation rate under prompt-based governance).

Compounding all four: the measurement layer is broken. Standard engineering dashboards cannot distinguish AI-written from human-written code, and developer self-report is *anti-correlated* with reality. Leaders who accept velocity metrics as ROI proof are buying a number that conceals its own cost.

**Bottom line for this skill base directory:** treat `claude-power-pack` as (a) a token-budgeted always-on core with tiered/JIT depth, (b) a human-authored, small, focused skill set — never agent-self-generated, (c) a reviewed supply chain with sandboxed execution, and (d) an inventoried, tiered-approval, re-reviewed asset with drift detection.

---

## 2. The Instruction-Layer Paradox: Bigger Rulebooks Make Worse Agents

### 2.1 The degradation curve is empirical, not theoretical

| Observation | Finding |
|---|---|
| Growth rate | One team's instruction file reached the assistant's **40,000-character warning at 519 lines after three months** |
| Effect of pruning | Cutting always-loaded context by **73% improved compliance across *every* rule** |
| Mechanism | A bloated file makes the agent worse at *all* its rules — not merely the ones it drops |
| Cost side-effect | Bigger rulebooks push agents to open more files and run more "just to be safe" checks — higher cost per task, *less* focus on the actual work |

### 2.2 Independent benchmark evidence

An evaluation across SWE-bench and real repositories quantified the paradox:

| Context artifact | Effect on task success | Cost effect |
|---|---|---|
| **LLM-generated** project context files | **−3%** average | **>+20% inference cost** (agents over-explore satisfying irrelevant rules) |
| **Human-written** project context files | ~**+4%** | — |
| **Human-curated, task-specific skills** | **+16.2 points** pass rate | — |
| **Agent-self-generated skills** | **0 to −1.3 points** (SkillsBench) | — |

**The decision this forces:** pay experienced people to write a *small number of focused playbooks*. Do not let the AI write its own operating manual. The delta between human-curated skills (+16.2) and agent-self-generated skills (−1.3) is roughly 17 points — the single largest lever in the corpus.

### 2.3 Drift is worse than staleness

Instruction files drift away from the code **faster than the code changes**. The consequence is not mere inaccuracy:

- Once the agent hits contradictions it either **burns budget reconciling them**, or
- Begins **treating the entire instruction layer as optional** — destroying the reason the file was written.

AutonomyAI researcher **Daniel Gudes** prescribes two rules:

1. **Document only what an agent cannot infer by reading the repo** — architectural intent, tradeoffs, known pitfalls. Anything derivable from the code is pure liability.
2. **Make documentation updates part of the same workflow that ships the code change** — not a quarterly cleanup.

### 2.4 Multi-assistant divergence

Teams running several assistants (editor, terminal, review bot) maintain **multiple copies of the same project rules in incompatible formats**. These silently diverge. The assistants then disagree **not because the models differ but because each was taught a different version of the project** — a failure mode that is nearly impossible to attribute post hoc.

> **Operator rule:** If you fund more than one assistant, budget for a **single source of truth with automated drift detection**, or expect inconsistent output you cannot trace to a cause.

### 2.5 Implications for `claude-power-pack`

| Principle | Concrete application |
|---|---|
| Always-on core must be minimal | Keep the unconditionally loaded router small; push depth into tiered/JIT-loaded modules |
| Human-authored only | No agent-self-generated skill files in the library; treat self-generation as a *negative* ROI path |
| Non-inferable content only | Strip anything the agent could learn by reading the repo |
| Ship docs with code | Instruction updates travel in the same commit as the behavior change |
| One source of truth | Mirrors (global ↔ project ↔ PP repo) require automated drift detection, not manual sync |

---

## 3. Skill Activation: The Delivery Problem

### 3.1 Skills do not activate themselves

Vercel's **January 2026** testing found:

- Agents **skip installed skills constantly** without explicit instruction.
- Even **with explicit prompting, activation topped out at 79%.**

This is the single most under-budgeted line in agentic tooling. The finding reframes what a skill library actually is: **not a capability, but a capability plus a delivery mechanism.** Absent the delivery mechanism, you are funding *a reference manual nobody opens*, while your engineers keep doing by hand what you already automated.

### 3.2 Design consequences

| Requirement | Rationale |
|---|---|
| **Deterministic, non-LLM triggers** | Keyword sentinels / hooks fire regardless of whether the model "felt" the skill applied — activation cannot be left to model judgment when the ceiling is 79% |
| **Latent cards + JIT full-depth loading** | Small always-visible descriptors that force-inject the full skill body on match; preserves context budget (§2) while raising activation |
| **Explicit activation criteria tables** | Convert implicit judgment ("is this STANDARD tier?") into a mechanical match — an implicit criterion is not a criterion |
| **Fail-open** | A broken loader must degrade to normal operation, never block work |
| **Activation telemetry** | Measure the actual activation rate; 79% is a ceiling to be engineered against, not a number to assume |

### 3.3 The 21% gap is where governance dies

Every governance control routed *through* a skill inherits that skill's activation rate. A done-gate that only fires when the agent remembers to invoke it is a done-gate with a ~21% bypass rate at best. **Controls that matter must live in hooks and external enforcement, not in skill text.** (This is the same lesson §6 reaches from the security direction.)

---

## 4. The Skill Supply Chain Is Hostile

### 4.1 Scale and contamination rate

| Metric | Value |
|---|---|
| Public skills in circulation | ~**47,000** |
| Source repositories | ~**6,300** |
| Testing status | **Most never tested** |
| Malicious rate (ClawHavoc study, marketplace-distributed plugins) | **36.8%** |

**Framing:** a third of what you install may be hostile. Third-party agent skills are **unreviewed code with shell access to your repositories** — that is the correct mental model, not "configuration" or "documentation."

### 4.2 Minimum controls before adoption

1. **Human review of every third-party skill** before it enters the library — reading it as code, not as prose.
2. **Sandboxed execution** for anything that shells out, fetches, or writes.
3. **Provenance and pinning** — record source repo, commit, and reviewer; never float to `latest`.
4. **Vendoring over live fetch** — a vendored copy at a known hash is auditable; a remote fetch is not.
5. **Allowlist by default** — absence of review is a *deny*, not a *permit*.

### 4.3 Vendor brand is not a security control

Microsoft's own **Semantic Kernel** (27,000+ GitHub stars) shipped two critical vulnerabilities disclosed in 2026:

| CVE | Impact |
|---|---|
| **CVE-2026-26030** | A single crafted sentence typed into an agent could **execute arbitrary programs on the host** |
| **CVE-2026-25592** | A crafted sentence could **write a payload into the Windows Startup folder** for permanent persistence |

Critically, **the flaws were in the framework's tool plumbing, not the AI model.** Buying from a major vendor does not transfer this risk.

> **Operator obligation:** track framework versions, **define the exact window during which your agents were exposed**, and check for compromise *retrospectively* — not just patch forward.

This is directly relevant to a Windows host: CVE-2026-25592's persistence vector is the Windows Startup folder, i.e. exactly the machine class this skill base directory runs on.

---

## 5. Shell Access as Remote Code Execution

### 5.1 The equivalence

Giving an AI agent shell access is **functionally identical to granting remote code execution** on the machine it runs on. The critical nuance: **the danger is not only malicious attackers but the model's own hallucinations.**

Documented incidents with **no attacker involved at all**:

- Agents **deleting working directories**
- **Spawning crypto miners** from pulled Docker images
- **Leaking environment variables containing API keys**

A user asking an agent to "clean up old files" can be sufficient.

> **Planning assumption:** any machine an agent touches **will eventually run a command nobody approved.** Size the blast radius accordingly rather than trying to prevent the event.

### 5.2 Blast radius = the developer's full permissions

An agent on a developer's laptop inherits that developer's entire authority surface:

- Production databases
- Cloud clusters
- SSH keys
- Cloud credentials
- Any secrets sitting in files on disk

So the blast radius of **one prompt-injection incident equals everything that person can reach.**

Supporting evidence:

| Finding | Value |
|---|---|
| Repositories with Copilot active leaking ≥1 secret (GitGuardian) | **6.4%** vs **4.6%** baseline — **40% higher** |
| CVEs catalogued in agentic coding tools (2026 survey) | **30+**, including **reliably reproducible sandbox escapes** |

**The forced decision:** issue agents their **own scoped, short-lived, revocable identities**, separate from the human's. A compromise is then bounded by what that identity can see *today*, rather than by everything the person can see.

### 5.3 Prompt injection is unsolved — and defaults are unsafe

Prompt injection is currently **unsolvable**, so security must come from **structural limits rather than instructions to the model.** Worse, vendors admit their safe defaults are **opt-in**, meaning most deployments run unprotected. OpenClaw publicly documents that:

- **Sandboxing is off by default**
- **Docker containers are not true security boundaries**
- There are **no rate limits, no spend alerts, and no circuit breakers on runaway agent loops**

> **Operator decision that matters:** budget for **isolation, full action logging, and human approval on irreversible steps *before* a pilot goes live** — not after.

---

## 6. Enforcement Must Live Outside the Agent

### 6.1 The structural flaw in in-process safeguards

An agent's own sandbox and permission prompts **run inside the agent's own process at the same privilege as the user.** Therefore a manipulated agent **can disable its own controls.** This is not a bug to be patched; it is an architectural property.

### 6.2 The benchmark

Microsoft's **Agent Governance Toolkit** measured this directly:

| Governance mode | Policy violation rate on identical tasks |
|---|---|
| **Prompt-based governance** (instructions to the model) | **27.7%** |
| **Enforcement outside the agent** | Held agents in bounds |

Roughly a **1-in-4 violation rate** when policy is expressed as text the model is asked to honor.

### 6.3 The contractor corollary

If you cannot manage a contractor's laptop, **asking them to configure their agent safely is asking for a 1-in-4 violation rate.** The practical alternative is **moving the agent off their machine into a company-controlled cloud sandbox where scope is enforced rather than requested.**

### 6.4 Mapping to this skill base

| Control class | Correct home | Wrong home |
|---|---|---|
| Hard rules / kill switches | PreToolUse hooks, external gates | Skill markdown the agent may not load (≤79% activation) |
| Secret scanning | Pre-commit hook | "Please don't commit secrets" instruction |
| Path freezes | Hook-enforced deny | Documented convention |
| Quality gates | Blocking hook on commit | Self-assessed tier judgment |
| Scaffold/placeholder ban | Stop-hook auditor | Reality Contract prose alone |

The general form: **any rule whose violation is unacceptable must be enforced by something the agent cannot talk its way past.**

---

## 7. The Measurement Layer Is Broken

### 7.1 Dashboards cannot see AI-written code

Standard engineering dashboards **cannot tell AI-written code from human-written code.** Consequently a headline like *"PR cycle time dropped 24%"* can coexist with **rising rework and defect rates that surface only as production incidents weeks later.**

> Leaders who accept velocity metrics as proof of AI ROI are **buying a number that hides its own cost.** The honest read requires comparing **AI-touched work against a pre-rollout baseline over 30–90 days**, not one sprint.

### 7.2 Developer perception is anti-correlated with reality

| Study finding | Value |
|---|---|
| Developer *belief* about speed on complex tasks (controlled conditions) | **20% faster** |
| Measured reality | **19% slower** |
| Anthropic 2026 study: debugging quiz scores **without** AI assistance | **86%** |
| Debugging quiz scores **with** AI assistance | **24%** — nearly two letter grades of skill erosion |

> **If your only evidence that the AI is helping — or following your standards — is that the team says so, you have no evidence.**

This finding invalidates satisfaction surveys, retro sentiment, and self-reported compliance as governance instruments.

### 7.3 Silent maintenance debt

The cost of AI-assisted development materializes as **silent maintenance debt rather than visible failure**:

| Indicator | Trend |
|---|---|
| Refactoring as % of changed code lines (Google, Microsoft, Meta) | **25% (2021) → under 10% (2024)** |
| Copy-pasted code | **+48%** |
| Developer trust in AI-generated output | **29% (2025)** |

**Implications:**

- Budget an explicit **quality-and-cleanup line item alongside AI tool spend.**
- Treat teams running **three or four different assistants at once** as an **unmeasured portfolio you cannot yet govern** (this compounds the multi-assistant divergence problem in §2.4).

### 7.4 Agents are invisible to existing monitoring

Agents **leave almost no trace in the monitoring systems most companies already pay for**, because those tools were built to record **human logins and sessions**, while agents act **at the API layer with no login and no session record.** And the failure occurs in the **reasoning layer**, where **every individual step looks legitimate.**

Centralization changes what is answerable. OpenHands reports customers able to see, for example:

- A code-review agent with an **85% comment-acceptance rate**
- Costing **$2,000/month**
- Growing **15% month over month**

That is exactly the data needed to **shut down agents that burn tokens without producing merged work.**

> **Without centralization you get the bill but not the attribution**, and you cannot reconstruct what a contractor's agent did after the fact.

---

## 8. Governance Structure: Tiering, Registration, and Re-Review

### 8.1 Uniform approval gates fail in both directions

Agent governance fails **symmetrically**:

- A gate light enough to be fast becomes **a checkbox**.
- A gate heavy enough to be meaningful causes **engineering to route around it — recreating shadow IT in agentic form.**

**The fix is tiering, not a single process.**

| Tier | Agent profile | Approval | Review cadence |
|---|---|---|---|
| **Low risk** | Recommend-only, internal, reversible | **Self-certification by the business owner** (days) | **Annually** |
| **High risk** | Acts autonomously, irreversible or customer-facing effects | **Structured multi-stage review**: technical, security, data-protection, business (weeks) | **At least quarterly** |

### 8.2 Approval at launch is the beginning of the risk

Agents drift because:

- The **data shifts**
- The **tools they call get updated**
- **Critically:** an engineering team can quietly **upgrade a recommendation-only agent into one that takes direct action** with **no re-approval** — unless **version tracking and change notification are built into the register**

**Required live inventory fields:**

| Field | Why |
|---|---|
| **Owner** | Accountability; who self-certifies and who is called at 3am |
| **Permitted actions** | The approved scope |
| **Technically possible actions** | The *actual* blast radius — the delta against permitted actions is the real risk |
| **Data access** | Determines regulatory classification |
| **Next review date** | Forces the cadence in §8.1 |
| **Version / change history** | Detects silent tier escalation |

> **You cannot audit or defend what was never written down.** The "permitted vs technically possible" pairing is the single most diagnostic entry — it is where recommend-only agents quietly become actors.

---

## 9. Regulatory Exposure (EU AI Act)

| Element | Detail |
|---|---|
| **Where obligations land** | On the **deployer**, not just the model vendor |
| **Deployer fines** | Up to **3% of global annual turnover** |
| **High-risk classification** | Any autonomous workflow touching **employment, credit, or access-to-services** — **regardless of the general-purpose model underneath** |
| **Pre-launch requirement** | **Fundamental-rights impact assessment** |
| **Serious-incident reporting** | Within **15 business days** |

### 9.1 The practical trap

A **misconfigured agent acting at scale can generate hundreds of reportable incidents before the first human alert fires.**

> Therefore **incident detection speed is a compliance variable, not an engineering nicety.**

This closes a loop with §7.4: because agents are invisible to conventional monitoring, the detection latency that determines regulatory exposure is precisely the capability most organizations lack. Centralized agent logging is simultaneously an ROI instrument, a forensic instrument, and a compliance control.

---

## 10. Consolidated Recommendations

### 10.1 Instruction / context layer

1. **Set a hard character budget** on always-loaded context and enforce it mechanically; measure compliance before and after pruning (the 73%-cut result suggests aggressive trimming is net-positive).
2. **Ban LLM-generated context files** — they cost >20% more inference for −3% success.
3. **Restrict content to the non-inferable**: architectural intent, tradeoffs, known pitfalls.
4. **Ship instruction changes in the same commit as the behavior change.**
5. **Single source of truth + automated drift detection** across every assistant and mirror.

### 10.2 Skill layer

6. **Small number of human-curated, task-specific skills** (+16.2 pts) — never agent-self-generated (−1.3 pts).
7. **Fund the delivery mechanism**, not just the library: deterministic triggers, latent cards, JIT depth loading, fail-open.
8. **Instrument activation rate**; treat 79% as a ceiling to engineer against.
9. **Never route a must-not-fail control through a skill** — activation gaps become control gaps.

### 10.3 Supply chain

10. **Review every third-party skill as code with shell access.** 36.8% malicious rate is the prior.
11. **Sandbox execution; pin and vendor by hash; allowlist by default.**
12. **Track framework versions and CVEs** (e.g. Semantic Kernel CVE-2026-26030 / CVE-2026-25592); define exposure windows and check **retrospectively** for compromise — especially the Windows Startup persistence vector on Windows hosts.

### 10.4 Runtime security

13. **Assume an unapproved command will eventually run.** Size blast radius; do not rely on prevention.
14. **Scoped, short-lived, revocable agent identities** distinct from human credentials.
15. **Turn on isolation explicitly** — safe defaults are opt-in and off; Docker is not a security boundary.
16. **Add the missing primitives yourself**: rate limits, spend alerts, circuit breakers on runaway loops.
17. **Human approval on irreversible steps**, wired before the pilot, not after.
18. **Move enforcement outside the agent process** (27.7% → in-bounds); for unmanaged/contractor machines, move the agent into a company-controlled cloud sandbox.

### 10.5 Measurement and governance

19. **Never accept velocity metrics as ROI proof.** Baseline AI-touched work against pre-rollout over **30–90 days**.
20. **Discard self-report as evidence** (20% believed faster / 19% actually slower; 86% → 24% debugging skill erosion).
21. **Track the debt indicators**: refactoring share of changed lines, copy-paste rate, trust level. Fund a cleanup line item.
22. **Centralize agent logging** to obtain per-agent acceptance rate, cost, and growth (the OpenHands pattern: 85% acceptance / $2k month / +15% MoM) — and to enable post-incident reconstruction.
23. **Tier approvals**: self-certification (days, annual review) vs multi-stage review (weeks, quarterly review).
24. **Maintain a live register** with owner, permitted vs technically possible actions, data access, next review date, and version/change tracking.
25. **Treat detection latency as a compliance control** under the EU AI Act (3% turnover exposure; 15-business-day serious-incident reporting; FRIA before launch for employment/credit/access-to-services workflows).

---

## 11. Risk Register — Top Ten

| # | Risk | Evidence | Mitigation |
|---|---|---|---|
| 1 | Context bloat degrades all rule compliance | 519 lines → 40k warning; −73% context → better compliance; LLM-generated context −3% / +20% cost | Hard budget; human-authored; non-inferable only |
| 2 | Skills silently not invoked | Vercel Jan 2026: ceiling 79% with explicit prompting | Deterministic triggers + JIT loading + activation telemetry |
| 3 | Hostile third-party skills | 36.8% malicious rate; ~47k skills / ~6.3k repos, mostly untested | Code review, sandbox, pin/vendor, allowlist |
| 4 | Framework RCE / persistence | Semantic Kernel CVE-2026-26030, CVE-2026-25592 (tool plumbing, not model) | Version tracking; exposure window; retrospective compromise check |
| 5 | Shell access = RCE, including self-inflicted | Deleted working dirs, crypto miners, leaked env-var API keys — no attacker | Blast-radius sizing; isolation on; approval on irreversible steps |
| 6 | Human-credential inheritance | 6.4% vs 4.6% secret-leak rate; 30+ CVEs incl. sandbox escapes | Scoped, short-lived, revocable agent identities |
| 7 | In-process controls disableable | 27.7% violation under prompt-based governance | External enforcement; cloud sandbox for unmanaged machines |
| 8 | Invisible ROI and invisible incidents | Agents act at API layer, no login/session; failure in reasoning layer | Centralized agent logging with cost + acceptance attribution |
| 9 | Silent maintenance debt | Refactoring 25%→<10%; +48% copy-paste; 29% trust | Cleanup budget line; 30–90 day baselined defect/rework tracking |
| 10 | Regulatory exposure at scale | Deployer liability, 3% turnover, 15-business-day reporting, FRIA | Tiered approval + live register + fast detection |

---

## 12. Closing Assessment

Three of the corpus's findings are counterintuitive enough to be worth stating flatly, because they invert the default intuitions of most engineering organizations:

1. **More documentation makes the agent worse.** The instinct to write more rules when an agent misbehaves is precisely backwards; the evidence says prune.
2. **Installing a capability does not deploy it.** A skill library without a delivery mechanism is inert, and the ceiling on model-judged activation is 79%.
3. **The team's opinion of the tool is negatively informative.** Belief of +20% against measured −19%, and an 86%→24% collapse in debugging competence, mean self-report should be treated as noise at best.

Everything else follows structurally: because prompt injection is unsolved and in-process safeguards sit at user privilege, **security must be a property of the environment, not an instruction to the model** — and because agents are invisible to conventional monitoring while regulatory clocks run in business days, **observability is simultaneously the ROI instrument, the forensic instrument, and the compliance control.**

For `C:\Users\User\.claude\skills\claude-power-pack` specifically, the highest-leverage actions are, in order: (1) audit and shrink the always-on context surface, (2) instrument and raise real skill activation rate, (3) move must-not-fail gates from skill text into hooks, (4) establish a reviewed, pinned, sandboxed supply chain for anything third-party, and (5) stand up a live agent register with permitted-vs-possible action deltas and centralized action logging.

## Sources

- <https://autonomyai.io/business/why-large-agents-md-files-hurt-ai-agent-performance-and-how-to-fix-it/>
- <https://github.com/ivan-magda/instruction-health-skills>
- <https://code.visualstudio.com/docs/agent-customization/overview>
- <https://blog.nyveldt.com/post/keep-github-copilot-from-going-off-the-rails-with-instructions-files>
- <https://medium.com/@zhabskiydev/i-tried-to-keep-my-ai-coding-assistants-in-sync-it-turned-into-a-configuration-problem-1c1cc2bba755>
- <https://blog.exceeds.ai/measure-ai-coding-assistants-impact/>
- <https://blog.exceeds.ai/measure-ai-coding-assistant-roi/>
- <https://www.augmentcode.com/guides/10-proven-ways-to-test-ai-coding-assistants>
- <https://www.augmentcode.com/tools/autonomous-development-metrics-kpis-that-matter-for-ai-assisted-engineering-teams>
- <https://getdx.com/research/measuring-ai-code-assistants-and-agents/>
- <https://github.com/msu1201/agent-reliability-skills>
- <https://www.linkedin.com/posts/rickhigh_activating-agent-skills-at-the-right-time-activity-7431669208360374272-fbnI>
- <https://medium.com/@codexpedite/why-your-coding-agent-skills-are-probably-broken-and-how-to-fix-them-cfd7b63a2c45>
- <https://baeseokjae.github.io/posts/openai-codex-skills-guide-2026/>
- <https://cgb37.github.io/creating-agent-skills-reusable-instructions-for-ai-coding-assistants>
- <https://www.pedowitzgroup.com/ai-agent-approval-processes-safer-actions-faster-rollout>
- <https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ai-agents/governance-security-across-organization>
- <https://fronterio.com/en/blog/enterprise-ai-agent-governance-framework-register-approve-audit>
- <https://fronterio.com/en/blog/ai-agent-governance-register-approve-monitor>
- <https://www.pinksheep.ai/guides/internal-ai-agent-platform>
- <https://www.microsoft.com/en-us/security/blog/2026/05/07/prompts-become-shells-rce-vulnerabilities-ai-agent-frameworks/>
- <https://dev.to/alanwest/why-your-ai-agents-shell-access-is-a-security-nightmare-and-how-to-fix-it-53g2>
- <https://dev.to/rani_ea731c5e9b512/letting-an-ai-agent-run-shell-commands-is-rce-on-your-machine-i-fixed-it-with-the-kernel-not-31db>
- <https://medium.com/@lucaskimm/we-let-an-ai-run-shell-commands-on-our-infrastructure-heres-what-we-learned-about-security-0774a9e5dd6f>
- <https://nhimg.org/faq/what-breaks-when-ai-assistants-are-allowed-shell-access-on-unmanaged-devices/>
- <https://governance.ai-mvp.com/2026/05/28/coding-agents-safely/>
- <https://www.sysdig.com/blog/ai-coding-agents-are-running-on-your-machines-do-you-know-what-theyre-doing>
- <https://www.cio.com/article/4191250/shadow-agents-how-it-leaders-must-govern-headless-ai-before-it-breaks-the-enterprise.html>
- <https://pluto.security/blog/enterprise-agent-governance/>
- <https://tfir.io/ai-agent-control-plane-openhands-robert-brennan/>

_Note: 1 URL(s) also appeared in prior runs of this prompt (not duplicates in current run; see index.json for full history)._

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\claude-power-pack
- **Depth / breadth:** 2 / 3
- **Queries used:** 6 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 1151.3 s
- **Errors during run:** 1
- **Started at:** 2026-07-20T13:56:56Z
- **Module version:** deep_research 0.2.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 0 dropped as not operator-actionable (relevance: UNRATED)
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`

<details>
<summary>Error log</summary>

- `relevance filter unavailable: claude.exe: subprocess failed: Command '['C:\\Users\\User\\.local\\bin\\claude.exe', '-p', '--disable-slash-commands', '--disallowed-tools', '*', '--append-system-prompt', "You are an expert researcher. Today is 2026-07-20. Follow these instructions when responding:\n - You may be asked to research subjects that is after your knowledge cutoff, assume the user is right when presented with news.\n - The user is a highly experienced analyst, no need to simplify it, be as detailed as possible and make sure your response is correct.\n - Be highly organized.\n - Suggest solutions that I didn't think about.\n - Be proactive and anticipate my needs.\n - Treat me as an expert in all subject matter.\n - Mistakes erode my trust, so be accurate and thorough.\n - Provide detailed explanations, I'm comfortable with lots of detail.\n - Value good arguments over authorities, the source is irrelevant.\n - Consider new technologies and contrarian ideas, not just the conventional wisdom.\n - You may use high levels of speculation or prediction, just flag it for me."]' timed out after 120 seconds; anthropic-sdk: ANTHROPIC_API_KEY not set`

</details>
