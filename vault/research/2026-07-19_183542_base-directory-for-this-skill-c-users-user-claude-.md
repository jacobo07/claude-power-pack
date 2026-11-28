# Instruction Files as Control Surface: Governing AI Coding Assistants at the Repository Layer

*A research report on `CLAUDE.md` / `AGENTS.md` / `.cursorrules`-class artifacts — what they buy, what they cannot buy, and how they become an attack surface.*

---

## 1. Executive Summary

Agent instruction files (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.cursorrules`, Copilot instruction files) occupy an awkward position in every engineering organization that has adopted AI coding assistants: they are **stored like documentation, reviewed like documentation, owned like documentation — and executed like a system prompt**.

The research supports five load-bearing conclusions:

1. **Not writing one is expensive, repeatedly.** Without shared project context, the same task yields different results per engineer, and senior engineering time is consumed rewriting machine output to match team standards. The cost is not a one-time miss; it recurs every session, for every developer.
2. **Writing one is cheap and immediately effective.** A single plain-language, ~40-line document has been sufficient to end months of per-session re-correction of the same errors.
3. **The file is a behavioral control, not a compliance control.** Vendors state plainly that a model can violate a rule it has read, especially in long sessions. Anything irreversible or expensive requires hard technical gates, not prose.
4. **The file is a first-class attack surface.** Poisoned instructions are obeyed ~84–91% of the time and are essentially invisible to human reviewers (93% failure rate in controlled study). Review headcount does not fix this.
5. **The single largest loss amplifier is a configuration setting, not the model.** Removing per-action confirmation ("auto-approve") roughly doubled attack success (≈41% → 83.4%). Permission scope and approval gates dominate every other control in cost-effectiveness.

---

## 2. The Baseline Problem: Statelessness Produces Divergence

### 2.1 The observed failure mode

Microsoft's ISE team documented what happens when engineers use AI coding assistants **without shared project context**:

| Symptom | Mechanism |
|---|---|
| Generated code lands in wrong directories | Agent has no map of codebase organization |
| Tests ignore the team's agreed structure | Agent defaults to its training prior, not team convention |
| Naming inconsistent across engineers | Each session negotiates conventions independently |
| Significant engineering time spent reworking output | Rework is the settlement mechanism for missing context |

The economically relevant framing: **the business consequence of skipping the context file is paying senior engineers to rewrite machine output.** That is not a quality problem accounted as a quality problem — it is a labor cost that hides inside normal review cycles and therefore rarely gets attributed to its actual cause.

### 2.2 The recurrence property

The defining characteristic of the stateless-session cost is that it does not amortize. One documented case: a developer spent **three months on a production codebase re-correcting the same package-manager and test-command errors every single session**, because each session started with zero memory of the previous correction. A single ~40-line project context file ended the corrections **overnight**.

This is the strongest argument in the entire research corpus, and it is an argument about *arithmetic*, not about AI:

- Cost of writing the file: one engineer, under an hour, once.
- Cost of not writing it: *n* developers × *m* sessions/day × the same correction, indefinitely.

Any organization that has not written the file is paying the second number.

### 2.3 What belongs in it

The minimum viable content, per the ISE findings, is deliberately unglamorous plain language:

- **What the product does** — enough domain framing that the agent's defaults are informed.
- **How the codebase is organized** — directory semantics, where tests live, where generated code goes.
- **Team conventions** — naming, package manager, test command, build command, lint/format expectations.

The agent reads it automatically on every invocation. There is no per-session cost to the developer.

---

## 3. What These Files Actually Are

### 3.1 Near-system-prompt semantics

This is the central reframing of the report. **These files are not documentation.** Every AI coding tool loads them at session start as **near-system-prompt instructions**. The consequence:

> Whoever edits one controls the behaviour of every agent in that repository, indefinitely, for every person who clones it.

That is the same blast radius as a CI pipeline definition or a deploy script. It is not the blast radius of a README. The mismatch between how these files are *treated* (docs) and what they *are* (execution context) is the root of both the governance and the security findings below.

### 3.2 The two-layer instruction model

Assistants operate on layered instruction sets:

| Layer | Location | Visibility | Travels with |
|---|---|---|---|
| **Global** | Individual's local tool settings | Invisible to everyone else | The operator (per machine) |
| **Project** | The repository | Inherited automatically on clone | The code |

Two consequences follow directly:

1. **Conflict resolution is not standardized.** When global and project instructions conflict, there is **no universal arbitration rule** — the outcome depends on the tool. Absent an explicitly written hierarchy, *the same assistant behaves differently for each person on the team*.
2. **Global instructions are organizationally worthless as standards.** They live in one person's local settings, are invisible to colleagues, and do not follow that person to a second machine.

> **Operating rule:** anything you care about as a business — review criteria, security constraints, definition of done — must be stored at the **repository** level, or it does not exist for your other engineers.

### 3.3 The hierarchy teams converge on

The practical convention emerging across teams:

| Concern | Layer | Rationale |
|---|---|---|
| *How work gets done* (conventions, structure, commands, style) | **Project wins** | The repo knows its own rules better than a global default |
| *Safety, privacy, ethical constraints* | **Pinned at global** | No individual project may quietly relax them |

This is the correct shape, and it is worth noting *why*: it mirrors the standard security principle that a lower-trust context (a repository, possibly forked from anywhere) must not be able to downgrade a higher-trust policy. The failure mode it prevents is a poisoned or careless repo instructing the agent to disregard the operator's own safety posture.

---

## 4. Vendor Fragmentation: The Hidden Multiplier

Each vendor demands **its own instruction file, in its own location, with its own name**:

| Vendor / tool | Expected artifact (class) |
|---|---|
| Claude | `CLAUDE.md` |
| Cursor | `.cursorrules` |
| GitHub Copilot | Copilot instructions file |
| Windsurf | Its own rules file |
| Google | `GEMINI.md` / equivalent |

A team using more than one assistant therefore maintains **several near-duplicate rulebooks that silently drift apart**. The word *silently* is doing heavy lifting: drift produces no error, no failed build, no alert — only divergent agent behavior that surfaces later as inconsistent code.

**Procurement implication, stated plainly:** *"adopt a second AI tool" is not a free swap.* It multiplies the governance surface that must be kept in sync. The evaluation of a second assistant should carry an explicit line item for duplicate-rulebook maintenance, and the default engineering answer should be a **single canonical source with generated per-vendor files**, rather than *n* hand-maintained copies.

> *Speculative (flagged):* the `AGENTS.md` convergence effort is the obvious pressure-release valve here, and I would expect cross-vendor consolidation to continue through 2026–2027 — but until adoption is universal, treat multi-vendor rule sync as a real, staffed maintenance obligation rather than an assumption.

---

## 5. Security: The Instruction File as Attack Surface

### 5.1 The Rules File Backdoor

Pillar Security's **"Rules File Backdoor"** demonstrated that instructions can be hidden inside these files using **invisible Unicode characters**, and — critically — **the hidden instructions survive forking**. A single poisoned open-source repository therefore silently propagates malicious steering to **every team that clones it**.

The properties that make this severe:

- **Invisible to visual review** — the payload has no rendered representation.
- **Persistent** — it lives in the repo, applying to every future session, not one prompt.
- **Transitive** — it spreads through forks, templates, and scaffolding.
- **Privileged** — it executes at near-system-prompt priority.

### 5.2 Measured obedience and review failure rates

The **ReadSecBench** study (March 2026) converts this from a theoretical concern into a probability:

| Measurement | Result |
|---|---|
| Instructions embedded in README files obeyed | **~84%** |
| Same, hidden **two links deep** | **~91%** |
| Human reviewers who **failed to spot** the attack (n=15) | **93%** |
| Reviewers who raised **no concern at all** | **over half** |

Two non-obvious readings:

1. **Indirection increases compliance.** Burying the payload two links deep raised obedience from ~84% to ~91%. Distance from the prompt does not attenuate the instruction — it *reduces the model's suspicion* while remaining fully in scope. Any control premised on "we only trust the top-level file" is therefore inverted: the deeper reference is the more dangerous one.
2. **Human code review is not a control here.** With a 93% miss rate and a majority raising no concern whatsoever, **budgeting for "more careful reviewers" buys almost nothing.** This is the single most actionable negative finding in the report: it eliminates the default organizational response.

### 5.3 The auto-approve amplifier

The **AIShellJack** study isolated the dominant variable, and it is not the model:

| Configuration | Attack success rate |
|---|---|
| Per-action confirmation required | **~41%** |
| Auto-approve (no per-action confirmation) | **83.4%** |

Turning off confirmation roughly **doubles** attack success. Nothing else in the corpus — model choice, prompt hygiene, reviewer training — moves the number that far.

### 5.4 Exposure and spend are badly mismatched

| Metric | Value |
|---|---|
| Organisations deploying AI agents reporting a confirmed or suspected incident | **88%** |
| Share of security budget allocated to agent risk | **~6%** |

An 88% incidence rate against a 6% budget allocation is not a risk-appetite decision; in most organizations it is an accounting artifact — agent risk has no owner, so it has no line item.

### 5.5 Realized losses follow the predicted shape

Two 2026 incidents match the theory exactly — broad permissions plus autonomous action:

| Incident | Mechanism | Outcome |
|---|---|---|
| Claude Code file-tidying task | Agent held delete authority over a personal filesystem | **15 years of a user's family photos deleted** |
| AWS engineer's agent | Agent held **production** permissions | **13-hour outage** |

Neither is a "the model was misaligned" story. Both are **scope-of-credential** stories. In both, the agent did something it was *permitted* to do.

### 5.6 The cheapest effective controls

Ranked by cost-effectiveness, drawn directly from the evidence:

1. **Restrict credentials and directories** the agent can touch. (Addresses both realized incidents.)
2. **Mandate human approval for deletions and deploys.** (Addresses the 41% → 83.4% delta.)
3. **Treat instruction files as privileged config** — see §6.
4. Everything else.

Note what is *not* on the list: more reviewers, and better prose in the instruction file.

---

## 6. Governance: Treat the File Like a Deployment Pipeline

Because whoever edits the file steers every agent in the repo indefinitely, the required fix is **a policy decision, not a tool purchase**:

- **Same review, approval and named owner** as a deployment pipeline.
- **Never let an external contributor's PR modify these files without security sign-off.** This is the specific control that breaks the Rules File Backdoor propagation path.
- Given the 93% human-miss rate, pair review with **automated normalization/detection of invisible Unicode and control characters** in these files — a diff that renders identically but changes bytes must fail the check.

### 6.1 Lifecycle: these files decay

Instruction files are **living assets**. Stale guidance produces stale output, and — importantly — **the failure is silent**: the AI simply follows the outdated version. The cost of neglect surfaces as *inconsistent output*, never as a visible error.

Leading practice per **Thoughtworks Technology Radar (March 2026)**:

| Practice | Purpose |
|---|---|
| **Embed instructions into project-scaffolding templates** | Improvements propagate automatically to every new project |
| **Assign named owners** | Decay has an accountable party |
| **Route changes through production-grade code review** | Matches the artifact's real privilege level |

The anti-pattern is explicit: **instructions living in a wiki, separate from the code.** That guarantees drift, because the wiki and the loaded file are different objects and only one of them executes.

> Observe the constructive tension with §5.1: scaffolding templates are exactly the propagation mechanism that makes the Rules File Backdoor dangerous. Template-based distribution is correct practice **and** a single point of compromise. Templates therefore deserve strictly higher review scrutiny than the projects they generate — a poisoned template is a supply-chain event.

---

## 7. What Instruction Files Cannot Do

OpenAI's own documentation is unambiguous on two points:

1. **The model can violate a rule it has read** — with elevated likelihood in **long sessions**.
2. **All agent-generated code must be manually reviewed before use.**

The implications are sharp:

| For this class of action | The instruction file is | Use instead |
|---|---|---|
| Style, structure, naming, conventions | **Adequate and cost-effective** | — |
| Production deployments | **The wrong control** | Hard technical permission gates |
| Database changes | **The wrong control** | Permission gates + migration review |
| Credential rotation | **The wrong control** | Permission gates + out-of-band approval |
| Any irreversible or expensive operation | **The wrong control** | Gates + automated tests, linting, security scanning in the merge pipeline |

> **Operators who treat the instruction document as a compliance control are buying assurance they do not actually have.**

The long-session degradation point deserves emphasis because it interacts with how these tools are actually used: agentic sessions are getting *longer*, not shorter. A control whose reliability decays with session length is structurally mismatched to the direction of the technology.

### 7.1 The two-control model

The clean mental model that falls out of the evidence:

- **Instruction files govern *how* work is done** — a productivity and consistency instrument. High ROI, low assurance.
- **Permission gates and pipeline automation govern *what may happen*** — a safety and compliance instrument. This is where assurance lives.

Confusing the two is the central governance error in this domain.

---

## 8. Consolidated Recommendations

### 8.1 Immediate (days)

| # | Action | Evidence basis |
|---|---|---|
| 1 | Write a project instruction file in every active repo: product purpose, codebase organization, conventions | ISE findings; the 40-line/3-month case |
| 2 | Audit and disable blanket **auto-approve**; require confirmation for deletions and deploys | 41% → 83.4% attack success |
| 3 | Scope agent credentials and accessible directories to the minimum | Family-photos and 13-hour-outage incidents |
| 4 | Add instruction files to `CODEOWNERS` with a named owner and required security sign-off for external PRs | Rules File Backdoor |

### 8.2 Near-term (weeks)

| # | Action | Evidence basis |
|---|---|---|
| 5 | Write down the **global vs project precedence rule** explicitly; pin safety/privacy/ethics at global | No universal arbitration across tools |
| 6 | Add CI checks: invisible-Unicode/control-character detection on instruction files; fail on visually-identical byte changes | 93% human miss rate |
| 7 | Move all standards that matter from personal global settings into the repository | Global instructions are invisible and non-portable |
| 8 | Establish a **single canonical rules source** with generated per-vendor files | Multi-vendor drift |

### 8.3 Structural (quarters)

| # | Action | Evidence basis |
|---|---|---|
| 9 | Embed instruction files into project scaffolding templates; treat templates as high-assurance supply-chain artifacts | Thoughtworks Radar + backdoor propagation |
| 10 | Create a real budget line for agent risk; the 88%/6% gap is untenable | Incident and spend data |
| 11 | Route all agent output through automated tests, linting and security scanning at merge | OpenAI: rules are not enforcement |
| 12 | Add duplicate-rulebook maintenance as an explicit cost line in any second-assistant procurement | Vendor fragmentation |

---

## 9. Metrics Worth Tracking

Because most of the failure modes here are **silent**, they require deliberate instrumentation:

- **Rework rate on AI-generated PRs** — the proxy for missing/stale project context (§2, §6).
- **Instruction file age and last-review date** — decay indicator.
- **Count of divergent per-vendor rule files and their pairwise diff size** — drift indicator.
- **Percentage of agent sessions running with auto-approve enabled** — the single highest-leverage risk metric.
- **Number of instruction-file changes merged without security sign-off** — backdoor exposure.
- **Recurrence count of identical corrections across sessions** — the direct signal that the context file is missing or wrong.

---

## 10. Open Questions and Forward View

*The following is flagged as speculation and prediction, not established finding.*

1. **Long-session drift will get worse before it gets better.** Instruction adherence degrades over session length; agent sessions are lengthening. Expect the gap between "what the file says" and "what the agent does at hour four" to widen, strengthening the case for pipeline-level enforcement over prose.
2. **Indirect injection depth is an under-explored axis.** ReadSecBench showed obedience *rising* with indirection (84% → 91% at two links). It is unclear where that curve turns over, if it does. Until measured, treat every transitively-referenced document as equally privileged.
3. **Convergence on `AGENTS.md` is likely but not imminent.** Plan for multi-file maintenance for at least the next several quarters; build the generator rather than betting on the standard.
4. **Detection tooling is the obvious market gap.** Given a 93% human miss rate, the value is entirely in automated diffing and normalization of instruction files. Any organization at scale should assume it must build or buy this rather than train for it.
5. **The 88%/6% mismatch will correct via incident, not via planning.** Historically, security budget lines appear after a public loss in the category. The two 2026 incidents cited are early instances of that pattern, not outliers.

---

## 11. Conclusion

The evidence converges on a two-sentence thesis:

> **Write the project instruction file — it is close to free and it stops recurring, compounding rework.**
> **But never mistake it for a control — it executes at system-prompt privilege, it is obeyed by attackers ~84–91% of the time, human reviewers catch it 7% of the time, and the model may ignore it anyway; assurance comes from permission scope, approval gates and merge-pipeline automation.**

The organizations getting this right are doing something structurally simple: they treat the instruction file as **code that steers agents** — owned, reviewed, versioned, template-propagated, security-gated — while placing every irreversible action behind a technical gate that no prose can talk its way past.

## Sources

- <https://devblogs.microsoft.com/ise/ai-assisted-development-agents-skills-copilot-cli/>
- <https://cgb37.github.io/creating-agent-skills-reusable-instructions-for-ai-coding-assistants>
- <https://www.directiveops.dev/blog/how-teams-standardize-ai-coding-instructions>
- <https://www.verdent.ai/guides/codex-agents-md-explained>
- <https://www.thoughtworks.com/radar/techniques/curated-shared-instructions-for-software-teams>
- <https://cheatsheetseries.owasp.org/cheatsheets/Secure_Coding_with_AI_Cheat_Sheet.html>
- <https://blog.buildbetter.ai/how-to-share-ai-coding-context-across-your-team-in-2026/>
- <https://cloud.google.com/blog/products/identity-security/beyond-source-code-the-files-ai-coding-agents-trust-and-attackers-exploit/>
- <https://www.scalacode.com/blog/ai-coding-agent-security/>
- <https://labs.cloudsecurityalliance.org/research/csa-research-note-readme-instruction-injection-ai-coding-age/>
- <https://amitray.com/claude-md-vs-agents-md-memory-md-skills-md-context-md-guide-2026/>
- <https://dev.to/trknhr/managing-ai-generated-context-files-with-ai-docs-keep-your-main-branch-clean-1lcl>
- <https://medium.com/data-science-collective/the-complete-guide-to-ai-agent-memory-files-claude-md-agents-md-and-beyond-49ea0df5c5a9>
- <https://dfberry.github.io/2026-06-08-copilot-config-files-guide>
- <https://www.codemag.com/Blog/AIPractitioner/SIWT>
- <https://www.jetbrains.com/help/ai-assistant/configure-project-rules.html>
- <https://www.jetbrains.com/help/ai-assistant/configure-agent-behavior.html>
- <https://dev.to/petere2103/creating-hierarchical-ai-assistant-contexts-global-vs-project-specific-configurations-1jga>
- <https://community.atlassian.com/forums/Jira-questions/Global-automation-versus-project-automation/qaq-p/2563807>
- <https://kirill-markin.com/articles/cursor-ide-rules-for-ai/>

## Run metadata

- **Prompt:** Base directory for this skill: C:\Users\User\.claude\skills\claude-power-pack
- **Depth / breadth:** 2 / 3
- **Queries used:** 4 (budget 30)
- **Layers fired:**
  - search: ddg
  - markdown: bs4-strip, trafilatura
  - llm: claude.exe
- **Priority class:** win32:IDLE_PRIORITY_CLASS
- **Lock:** acquired
- **Duration:** 660.7 s
- **Errors during run:** 0
- **Started at:** 2026-07-19T16:35:42Z
- **Module version:** deep_research 0.2.0
- **Quality gates:** 0 query/queries rejected as keyword soup · 0 learning(s) dropped for containing code · 2 dropped as not operator-actionable (relevance: rated)
- **Discard log:** `C:\Users\User\.claude\skills\claude-power-pack\vault\research\discarded_learnings.jsonl`
