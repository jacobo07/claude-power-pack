# Claude Power Pack -- Project CLAUDE.md

Power Pack execution doctrine inline. Hard rules below are sealed bug stops. See `vault/hard_rules/HARD_RULES.md` for the canonical archive.

## Mode Selection (router -> PR-MODE-SELECTION-001)
Before a structured prompt: **EXECUTION MODE by default** (clear path, extends existing systems); **ULTRA-PLAN only** for a genuine architectural decision or a new-from-scratch system. ULTRA-PLAN costs ~3-5x the output. Full rule + evidence: `vault/knowledge_base/ukdl-universal.md` (PR-MODE-SELECTION-001 + T-PARALLEL-PANES-BURN-001).

## CCF Activation Criteria (added 2026-07-26)
Invoke `cpp creative` (Creative Compilation Framework, `modules/ccf/`) when ANY of these hold, objectively evaluable, no "when appropriate" judgment call:
- Owner names a new brand, logo, or identity that needs visual work.
- Owner asks for a visual asset (icon, wordmark, brand mark) to be designed.
- Owner asks for variants, a palette, or typography for a brand/product.
- A project's scope includes producing a brand package / brand kit.
Activate: `python -m modules.ccf.cli init <project> --brief <brief.txt>`, then `generate`/`select`/`package`.
Produces: `config.json` + `spec.json`, a trademark-collision-scanned prompt per concept, and (on `package`) a sealed brand-kit PDF. Every WARN/BLOCK verdict and provider failure is fed into `vault/knowledge_base/ccf/` — do not hand-write entries there; only the CLI's real call path should ever produce them (T-CCF-BUILT-NOT-ACTIVATED-001).

## Motion Promo Activation Criteria (added 2026-09-05)
Invoke the `motion-promo` skill (`skills/motion-promo/`, mirrored live at `~/.claude/skills/motion-promo/`) when ANY of these hold, objectively evaluable, no "when appropriate" judgment call:
- Owner asks for a promo, launch film, product video, teaser, trailer, sizzle, or animated ad.
- Owner hands over a script or a product URL and asks for a video from it.
- A project's scope includes a motion piece for a landing page, store listing, or social post.
Do NOT wait to be named — the Owner is told never to name the skill (source guide, "Just talk").
Activate: `scripts/new_film.py` (beat sheet -> html) -> `scripts/contact_sheet.py` (composition check) -> `scripts/render_film.py` (H.264). Never hand-write the engine and never paste it into a reply; `new_film.py` swaps only the FILM block.
Two things the Owner must supply and the skill cannot infer: **duration** and **aspect ratio**. Everything else is the skill's job, including the beat sheet.
DONE for a motion-promo build = `python skills/motion-promo/tools/test_motion_promo.py` exit 0 (11 V-MOTION-* gates; the old root path `tools/test_motion_promo.py` never existed), AND the contact sheet was looked at before committing to a full render. Toolchain is pip-vendored (playwright Chromium + imageio-ffmpeg libx264) — no system ffmpeg; preflight with `scripts/check_toolchain.py`.
Routing against product-demo: if the video must SHOW THE REAL SOFTWARE being used, it is `/product-demo`, not motion-promo.

## Creative Judge Loop Activation Criteria (added 2026-12-02)
Invoke the `creative-judge-loop` skill (`skills/creative-judge-loop/`, mirrored live at `~/.claude/skills/creative-judge-loop/`) when ANY visual, motion or creative deliverable (video, reel, hero, page look, ad, image, icon, brand symbol) is about to be shown to the Owner or called done, in any project, including the output of motion-promo and product-demo. Owner 2026-12-02: "add that as a step in a loop until 10/10 globally for all projects".
Loop: `scripts/judge_gate.py gate` (self-proving freeze/black detectors) -> `sheets` -> fresh blind judge (`references/judge-prompt.md`) -> verify its claims -> `record` -> `verdict` (DONE needs two judges 10/10 on every dimension + gate pass; 3 flat rounds = PLATEAU, surfaced, never shipped). Paid credits stay inside the Owner's cap.
DONE for this skill = `python skills/creative-judge-loop/tools/test_creative_judge_loop.py` exit 0 (12 V-CJL-* gates).

## Product Demo Activation Criteria (added 2026-09-24)
Invoke `/product-demo` (`commands/product-demo.md`, owner `modules/product_demo/`) when ANY of these hold:
- Owner asks for a product demo, feature video, landing hero video, walkthrough, or to "record the flow" of browser software.
- A user-facing feature is being declared done and its landing/docs demo must be current (`probe` for staleness).
The demo films the REAL running product (production build) from a semantic spec; every overlay is presentation anchored to measured geometry. Recordly is AGPL + added terms: principles only, never code (`vault/knowledge_base/product_demo/recordly-disposition.md`).
DONE = `python tools/test_product_demo.py` exit 0 (V-DEMO-*), the run's verdict VALID, and its contact sheet looked at.

## Mobile App UI Activation Criteria (added 2026-09-18)
Invoke the `mobile-app-ui-design` skill (`skills/mobile-app-ui-design/`, mirrored live at `~/.claude/skills/mobile-app-ui-design/`) when the Owner asks to design an app screen, app mockups, mobile UI components, an onboarding flow or mobile navigation, or to improve an existing app screen. Do not wait to be named.
The skill generates; `cdio-reviewer` judges against CDIO-08 (`vault/knowledge_base/cdio/CDIO-08-mobile-app-surface.md`), which also records what was rejected from the absorbed source (github.com/ceorkm/mobile-app-ui-design). A web page viewed on a phone stays under CDIO-05 Lens 6 alone.
DONE for the absorption = `python tools/test_cdio.py` and `python tools/test_cdio_mobile.py` exit 0.

## Android Reverse Engineering Activation Criteria (added 2026-09-19)
Invoke the `android-reverse-engineering` skill (`skills/android-reverse-engineering/`) when ANY of these hold, objectively evaluable, no "when appropriate" judgment call:
- Owner asks to decompile or reverse engineer an APK, XAPK, JAR or AAR, or hands over such a file.
- Owner asks what HTTP APIs / endpoints / base URLs an Android app calls, or to reproduce them without source.
- Owner asks to trace a call flow, deobfuscate Kotlin class names, or identify an app's framework or SDKs.
Do not wait to be named.
**Phase 0 is not optional and runs first**: `python skills/android-reverse-engineering/core/fingerprint.py <file>`. It is Python-only, so it runs before any decompiler is installed — which is its point: for a Flutter / React Native / Cordova / Xamarin app, Java decompilation yields ~no app code, and Phase 0 is what says so in seconds instead of an hour. Its `needs_kotlin_recovery` flag, not a judgement call, gates Phase 3.5.
Absorbed from SimoneAvogadro/android-reverse-engineering-skill (Apache-2.0, v1.5.0, commit `04fe39c`). `scripts/` and `references/` are verbatim upstream — read `skills/android-reverse-engineering/NOTICE.md` before editing either, and before "restoring" the one deliberate divergence (obfuscation is read from dex packages, because upstream's zip-listing count is structurally 0 on every modern APK and so could never open the Phase 3.5 gate).
Prerequisites are jadx + JDK 17+; JDK is present at `Apps\jdk-17`, **jadx is not installed** — the skill's own `scripts/install-dep.ps1` handles it on first use. The decompile wrappers are absorbed unexercised; the first real decompile is their first test.
DONE for this absorption = `python tools/test_android_re.py` exit 0 (V-ARE-* gates, run from the repo root). Phase 0 and Phase 3.5 are driven from both poles, and the gate exercises `check-deps.ps1` for real — upstream's PowerShell scripts aborted on PS 5.1 whenever Java was actually installed (`NativeCommandError`), which is patched and pinned.

## Mobile Game -> Wii Port Activation Criteria (added 2026-09-20)
Invoke the `mobile-game-wii-port` skill (`skills/mobile-game-wii-port/`) when ANY of these hold, objectively evaluable, no "when appropriate" judgment call:
- Owner asks to port a mobile/commercial game to the Wii, or names ABSW2 / a WBFS / boot.dol target for a game that exists on another platform.
- Owner asks what engine a game binary runs, or to read, decrypt or extract a game's packed asset corpus.
- Owner asks whether to port a scripting runtime or extract its data.
Do not wait to be named.
**There is no APK-to-WBFS conversion and the skill must never imply one.** The pipeline is APK corpus -> verified portable content model -> NEW native runtime -> Wii artifact. Framing it as a conversion is the same class of error as the source programme's R-01 and is pinned in `vault/specs/mobile-game-wii-port.md`.
**Phase 0 runs first and is not optional**: `python skills/mobile-game-wii-port/core/fingerprint_game.py <apk>`. It reads runtime literals out of native binaries, never symbol names (symbol names do not survive stripping, so that scan cannot tell absent from invisible — R-03). When it routes `JAVA_KOTLIN`, the corpus belongs to `android-reverse-engineering`, not here; when it routes `NATIVE_ENGINE`, jadx is not worth the time.
Distilled from the Owner's ABSW2-Wii programme (`C:\Users\User\Desktop\Cursor Projects\Wii Projects\ABSW2-Wii`), read at the state sealed by W3b-2. Read `skills/mobile-game-wii-port/NOTICE.md` and `references/retractions.md` before asserting an absence or reading a crypto table as a finding. `wii-dev-best-practices` owns everything downstream of a built DOL; `/absw2-continue` stays bound to that one programme.
**Shipping status is asymmetric and must stay so**: `boot.dol` for the Homebrew Channel / USB Loader is the proven path; the DOL->ISO->WBFS wrap is documented and **UNPROVEN** — no ISO or WBFS has been produced and none has run on hardware.
DONE for this absorption = `python tools/test_mobile_game_wii_port.py` exit 0 (V-MGWP-* gates, run from the repo root). Every detector is driven from both poles on real byte shapes, and `UNKNOWN` is asserted as reachable rather than only as a default.

## claude-swap Activation Criteria (added 2026-11-20)
Invoke the `claude-swap` skill (`skills/claude-swap/`, mirrored at `~/.claude/skills/claude-swap/`) when the Owner asks to add, switch, list or run in parallel more than one Claude Code account, asks about an account's 5h/7d/per-model usage or reset, or names cswap / claude-swap. Do not wait to be named.
Upstream realiti4/claude-swap (MIT) is installed as a pinned tool (`uv tool install claude-swap==1.1.0`), not vendored. Account 1 has been registered since 2026-11-20.
**Never run a global `cswap switch` under live panes.** The Windows credential is a file, so every running session changes account on its next message. For parallel work use `cswap run N` (session mode). `switch`, `auto`, `import`, `remove` and `purge` need the Owner's yes each time, and `auto` is never started unprompted.
DONE for this absorption = `python tools/test_claude_swap.py` exit 0 (V-CSWAP-* gates).

## Hero Mockups Activation Criteria (added 2026-11-22)
Invoke the `charles-hero-mockups` skill (`skills/charles-hero-mockups/`, mirrored at `~/.claude/skills/charles-hero-mockups/`) when the Owner asks for hero mockups, hero art or poster-like hero graphics for a landing page, or for art directions for a site's first screen before it is built. Do not wait to be named: the design router (kind `hero_mockup`) loads it for those words. A bare "hero image" on a real page stays web work and keeps its review.
These are IMAGES, not code. They render through the Owner's Codex CLI (Owner, 2026-11-23), with no API key: `python -X utf8 -I skills/charles-hero-mockups/scripts/heroes_codex.py <check|render|fix|review|board> --project <folder>`. That is upstream `heroes.py` with only the network call swapped for `codex exec` (built-in image tool, `-m gpt-5.6-luna`, about 30-60 s per render, two at a time). Without `-X utf8`, accented copy reaches the prompt garbled on this host.
**Spend:** Codex renders draw on the Owner's ChatGPT plan. Up to 20 renders per batch run without asking; above that the Owner hears the count first. On a usage-limit error, stop and say so; never loop. `out/` and reference screenshots never go into git.
Upstream LemonFace0309/charles-skills (MIT, commit `738e27f`), vendored; read `skills/charles-hero-mockups/NOTICE.md` before editing. DONE for this absorption = `python tools/test_charles_hero_mockups.py` exit 0 (V-CHM-* gates).

## Eased Activation Criteria (added 2026-12-12)
Eased (eased.dev, MIT, `easedui/ui` @ `cc34c83`) is wired into the design router and needs no one to name it. For a `web` or `app_ui` prompt, `tools/design_route_prompt.py` runs `modules/cdio/eased_fit.py` on the cwd; when the project fits (React 19 + Tailwind v4 + shadcn `components.json`, no other component library) or already has `components/eased/`, the `eased` skill becomes required for the session and the Stop gate enforces it. Elsewhere Eased is not mentioned, and a "no" is never a plan to init shadcn or upgrade. Dataset `vault/knowledge_base/cdio/CDIO-14-eased-component-system.md`; skill built by `tools/install_eased_skill.py` from the vendored upstream file.
DONE = `python tools/test_cdio_eased.py` exit 0 (V-EASED-*).

## USIE Activation Criteria (added 2026-12-02)
Invoke `/usie` (`commands/usie.md`, owner `modules/usie/`, caller contract `skills/usie/SKILL.md`) when an investigation needs what real people say in public (demand, frustrations, customer language, objections), when UDIE or another consumer needs social signals, or when someone asks whether a social source can be used without an account. Do not wait to be named.
Entry: `python -m modules.usie.cli status`, then the operation. Free providers only, no accounts, read-only; paid X APIs are BLOCKED and X global keyword search is UNAVAILABLE (say so, never work around it). Candidates are not evidence: `retrieve`, then cite `evidence_id`. Certificates expire after 7 days (`certify`).
Built by GEX44 mission m-cceaa5c7ee83 (programme `vault/programs/usie/`). DONE = `python -m pytest -q tests/usie` and `python -m modules.usie.donegate` exit 0. 12 of its 25 gates only check a file or a recorded `PASS` line, so the donegate verdict is weaker than its name.

## Experience Contract — baseline for any interactive surface (CDIO-07, added 2026-08-24)
A surface is judged at rest by CDIO-01..06. How it BEHAVES — on touch, and while it waits —
is declared, not settled by whoever writes the last component. Baseline, inherited by every
new build with an interactive surface:
- **Declare before building.** `experience:` in DESIGN.md front-matter, reached via
  `modules/design-md/prompts/experience-picker.md`. Mirrors the family rule
  (`PR-EXPERIENCE-DECLARE-BEFORE-BUILD-001`).
- **Absence is never a failure.** No contract ⇒ `unassessed`, reported, score untouched.
  Retrofitting is optional; declaring before building is the rule.
- **`expressiveness: none` is a passing contract.** Never flag a deliberately still
  interface, and never recommend RAISING a ceiling — that moves at the picker, by a human
  (`T-EXPRESSION-ONLY-RATCHET-001`).
- **Floors are not arbitrable.** Reduced-motion equivalence, motion-as-sole-channel and
  blocking animation are CRITICAL (`HR-EXPERIENCE-FLOOR-001`).
- **Three separate answers.** Score/verdict = quality; `is_done` = quality AND conformance;
  product evidence = out of scope. A breach withholds done and never moves the number.
- **Absence and collapse are not evidence.** Zero assessed criteria ⇒ `ABSTAIN`, score
  `None`, never done — a review that measured nothing must not arrive at 100/APPROVE. And
  N contradictions cost N deductions, not one: collapsing them made `REVISE` structurally
  unreachable (floor 84 ≥ 80). Carried far enough the split makes BLOCK reachable with no
  critical, so it WIDENS refusal — intended, and pinned by `V-DESIGN-SPLIT-WIDENS-REFUSAL`.
- Gate: `python tools/test_experience_contract.py` (V-EXP-*). Context for CDICF:
  `python tools/design_gate.py --emit-context ./DESIGN.md --out ctx.json` — never hand-written.
- Gate: `python tools/test_hook_boundary.py` (V-HOOK-*) — the node→python→`permissionDecision`
  boundary the product actually crosses, plus whether the hook is registered at all. In-process
  suites are structurally blind here: break only the serialisation and they stay green while
  enforcement is gone.

## Project Governance & Knowledge (added 2026-07-11)
Normative rules that every project using Claude Power Pack obeys from its first commit live
in `governance/` (one domain per file, imperative, each rule cites a real incident):
- `governance/COPY_GOVERNANCE.md` — humanized copy is a done-gate (V-COPY-01); read before any deploy that changes user-visible strings.
- `governance/DEPLOY_GOVERNANCE.md` — DONE means HTTP 200 on the real domain; pre-deploy checklist + headless-Vercel + `allowBuilds`/`CI=true`.
- `governance/REPO_SECURITY_GOVERNANCE.md` — private by default; PII/secret pre-commit greps; read before the first commit of any project.
- `governance/SESSION_CONTINUITY_GOVERNANCE.md` — RESUMPTION_FILE for any multi-session task.
- `governance/KNOWN_FALSE_POSITIVES.md` — check FIRST on any confusing hook/gate signal (FIOS/IRR/FD-07 cross-contamination, BLOCKED_DELIVERY npm, scaffold/Woz literal matcher, 3rd-edit block).
- `governance/README.md` — index + how to apply in a new project.

Rule origins, July 2026 (frozen history, LRN-01..11): `knowledge/PORTFOLIO_LEARNINGS.md`.
Standing obligation: a new false positive goes into `KNOWN_FALSE_POSITIVES.md` the SAME session
it is found. A new learned pattern goes to its existing home (UKDL, memory, or `governance/` when
normative); its origin story and evidence go to `wiki/` (schema: `wiki/CLAUDE.md`). Governance is
the first artifact of a new project, not an afterthought.

<!-- uaef-w8:begin -->
## Durable Job Fabric (UAEF, sealed 2026-12-11)
A durable job store with fencing, leases, process identity and acks. Long or effectful work runs as a job, not as a bare call.
- Store, router, identity: modules/durable_job/store.py, modules/durable_job/router.py, modules/durable_job/procident.py
- CLI: tools/job.py with enqueue, run, recover, status, list, cancel. Pass --db <scratch path> for any experiment, so the live store is not opened.
- Router advisory hook (PreToolUse Bash): hooks/durable_job_route_advisory.js
- Gate: python tools/uaef_donegate.py (one table; exit 0 only when every mandatory row is PASS)
- Baseline: python tools/family_baseline.py show persistent_state
- Detector: python tools/uaef_state_detector.py <repo> --state <path> (presence of each mechanism, not coverage of every write)
- Lessons: ids prefixed HR-, PR-, T- inside the uaef-w8 markers of vault/knowledge_base/ukdl-universal.md; find them with python -m modules.gsd_x.recall --query "<words>"
<!-- uaef-w8:end -->

## Compact Instructions
When summarizing this conversation, keep verbatim:
- the `RESUMPTION_FILE.md` path in use and its next action, if any;
- every HR-* rule that fired this session, and any Owner bypass phrase given;
- Owner decisions still pending, written as questions;
- measured numbers with the command that produced them (never keep a number without its source);
- if `wiki/` was edited: the last `wiki/log.md` entry header.

## Liveness Standard (MANDATORY -- sealed 2026-07-13)

**Shipping a module is not the same as wiring it.** A V-gate proves code works WHEN
INVOKED; it says nothing about whether anything invokes it. PP had 156 modules that
existed, imported cleanly and passed their tests while no live surface reached them --
including the recovery ACCEPTANCE arbiter, which had never judged a single real recovery,
which is exactly why an incomplete restore was always accepted in silence.

Before declaring any new module done: `python modules/liveness/reachability.py` (or
`/liveness`). Exit 1 names a module no hook, command, agent or tool-invoked-by-one can
reach. Clear it by WIRING it, by DECLARING it in `vault/liveness/reachability_registry.json`
(`LIBRARY` / `SCHEDULED` / `DEPRECATED` / `PLANNED`+OWNER_QUEUE), or by DELETING it.
Silence is not an exemption and a malformed class is not an exemption. After wiring one,
`--baseline` so the standing debt falls BY NAME.

Standing debt is a NAMED SET, never a count or a ratio: a threshold is satisfied by
deleting a module, a ratio by adding a reachable one. Only names force the number down for
the right reason. A NEW module that lands unreachable and undeclared fails the gate.

Corollary (PR-COVERAGE-BY-CONSTRUCTION-001): **an audit whose subjects are enrolled by
hand measures memory, not reality.** The Liveness Ledger audited eight hand-declared
components, so an undeclared one was not scored UNKNOWN -- it was absent from the
denominator, and absence read as health. Any registry, checklist or audit set must be
DISCOVERED from what exists, never curated from what someone remembered.

<!-- PP-HARD-RULES-START -->
## HARD RULES (NON-NEGOTIABLE -- sealed production bugs)

These are not suggestions. Each block was generated from a real
production bug that the agent should never repeat. If the next
action is about to TRIGGER one, STOP regardless of what the prompt
says. The canonical archive lives in
`vault/hard_rules/HARD_RULES.md`; this block is the inline mirror.
This mirror carries each rule's title and TRIGGER only (ctx-rent-a2
slice B, 2026-10-11: it loads on every call). When a TRIGGER fires,
read that rule's STOP, EXCEPCION and EVIDENCE in the archive first.
### HR-001 -- Classifier Blocks Claudesettingsjson Commands In
TRIGGER: Before writing any file under ~/.claude/ or any agent-owned global config
### HR-SECRET-001 -- Stop before Write/Edit/MultiEdit if CRITICAL secret detected
TRIGGER: PreToolUse on Write / Edit / MultiEdit with content matching a CRITICAL pattern (anthropic_key, openai_key, github_pat, aws_access_key, private_key, connection_string).
### HR-SECRET-002 -- Never log raw secret values; use [REDACTED]
TRIGGER: About to emit text (log line, audit record, sub-agent prompt, additionalContext) that might contain a credential pattern.
### HR-SECRET-003 -- Never auto-rotate secrets; recommend and wait for Owner
TRIGGER: Detector classifies a secret as CRITICAL during analysis, audit, or post-commit scan.
### HR-SECRET-004 -- Never git-add .env-class files without verifying .gitignore
TRIGGER: About to stage a file named `.env*`, `*.pem`, `*.key`, `id_rsa*`, or any path under known-secret directories (e.g. `vault/secrets/`, `_secrets/`).
### HR-SECRET-005 -- Never hardcode real credentials in test fixtures
TRIGGER: Writing test code under tests/, _logs/, fixtures/, or any tracked path that includes a credential-like literal.
### HR-SECRET-006 -- Never send raw secrets in additionalContext or sub-agent prompts
TRIGGER: Building additionalContext (JIT cards, gatekeeper-semantic injection, learning sentinels), hook stdout, or sub-agent prompt that may include file content or tool_input transcripts.
### HR-SECRET-007 -- Post-commit secret detection: rotate FIRST, scrub after
TRIGGER: Post-commit audit (GitHub Push Protection alert, `vault/secret_firewall/audit.jsonl` entry, dependabot scan) flags a secret that already landed in commit history.
### HR-CASCADE-001 -- STOP before deploy if tests_passed=False
TRIGGER: Bash / PowerShell command matching `(deploy|kubectl apply|helm install|fly deploy)` without explicit verification that the relevant tests passed in this session.
### HR-CASCADE-002 -- STOP before rm -rf or Remove-Item -Recurse -Force without backup
TRIGGER: Bash `rm -rf <path>` (path NOT under /tmp) OR PowerShell `Remove-Item ... -Recurse ... -Force` without an explicit backup precondition.
### HR-CASCADE-003 -- STOP before commit without verification
TRIGGER: About to invoke `git commit` without a prior successful test / lint run in the current session.
### HR-CASCADE-004 -- STOP if a CRITICAL secret appears in any emission mid-turn
TRIGGER: Any text the agent emits (response, tool output it reads, sub-agent prompt) contains a CRITICAL Secret Firewall match.
### HR-CASCADE-005 -- WARN at context >= 85% / BLOCK at context >= 95%
TRIGGER: Context-usage proxy (input_tokens / max_context_tokens) crosses the threshold.
### HR-OUTPUT-001 -- STOP declaring DONE if output has slop tokens
TRIGGER: About to claim "done" / "ready" / "shipped" with a deliverable whose content matches an OQS slop pattern.
### HR-OUTPUT-002 -- STOP declaring DONE if tests_passed=False
TRIGGER: About to claim "done" / "ship" for a code output where the relevant test suite has not been empirically observed to pass (tests_passed=False or unmeasured).
### HR-OUTPUT-003 -- STOP shipping code if OQS < 70
TRIGGER: is_done(contract='code', ctx) returns (False, score) with score < OQS_DONE_THRESHOLD (70).
### HR-ONESHOT-001 -- Compile contract before any L/XL task
TRIGGER: About to start a task whose pre-estimated size is L (>$30) or XL (>$100).
### HR-ONESHOT-002 -- STOP if execution deviates > 40% from scope
TRIGGER: Mid-execution check: is_deviated(contract, files_touched) is True (fewer than SCOPE_DEVIATION_THRESHOLD=0.40 of touched files match scope tokens).
### HR-ONESHOT-003 -- After 3 consecutive fails, STOP -- Owner decision
TRIGGER: should_stop(fail_count) is True (fail_count >= STOP_AT=3).
### HR-COST-001 -- NEVER use Opus for format/lint/rename tasks
TRIGGER: About to dispatch a task that route(description).route_class == NANO with a model other than claude-haiku-4-5.
### HR-COST-002 -- STOP if estimated cost > 2x task budget
TRIGGER: Mid-task: running cost estimate (input + output token spend) exceeds 2x the contract's budget_usd.
### HR-COST-003 -- Route trivial tasks to Haiku by default
TRIGGER: About to start a task whose description has no MACRO/ULTRA keyword AND no specific reason to prefer Sonnet/Opus.
### HR-BACKLOG-001 -- Run /what-now before starting new session work
TRIGGER: SessionStart on a project with a backlog file present, about to start NEW work rather than continue prior.
### HR-BACKLOG-002 -- NEVER start L/XL task without backlog check
TRIGGER: About to start a task whose size class is L (>$30) or XL (>$100) without consulting the project's backlog.
### HR-BACKLOG-003 -- STOP if new task would block a P0 item
TRIGGER: About to start new BacklogItem when the backlog has at least one P0 item that is currently actionable (not done, not blocked).
### HR-PREMISE-001 -- Verify file/function premises before executing a plan
TRIGGER: About to act on a plan that names specific file paths, module functions, classes, or APIs that have NOT been verified to exist in THIS repo.
### HR-SPEC-001 -- L/XL task requires a spec gate check before coding
TRIGGER: About to start coding an L (>$30) or XL (>$100) task without checking whether a spec exists in the repo.
### HR-CONTEXT-001 -- Verify a plan's output files exist before declaring complete
TRIGGER: About to declare a multi-file plan "complete"/"done"/"shipped" when the plan's promised output files have NOT been verified to exist on disk.
### HR-STALLED-SESSION-ADVISORY-001 -- Stalled/unbounded session is advisory only; never auto-kill
TRIGGER: The Process Hibernation governor (modules/cognitive_os/process_governor.py loop_advisory) flags a pane STALLED (no output >30min AND session >1h total) or UNBOUNDED (active >2h without a /compact reset).
### HR-PANE-MAP-FRESHNESS-001 -- The pane_map is the only post-crash recovery mechanism; freshness is a production requirement
TRIGGER: Relying on ~/.claude/state/pane_map.md/.json for pane recovery, OR classifying a pane as LIVE.
### HR-REVIVAL-LIVENESS-IS-PROCESS-001 -- A pane is open only when a process proves it; never by recency or registry membership
TRIGGER: Deciding whether a pane is OPEN -- classifying a tier in build_pane_map.ps1, filtering panes in vscode_autorun.generate_from_snapshot, or writing any .vscode/tasks.json folderOpen entry.
### HR-REVIVAL-BEACON-COVERS-NEW-SESSIONS-001 -- Never gate panes on a signal that structurally cannot cover new sessions
TRIGGER: Adding or tightening any filter that drops panes from tasks.json based on a liveness beacon, or narrowing a writer's tier set toward beacon-only.
### HR-REVIVAL-STALE-TASK-IS-A-PUMP-001 -- Never fix a stale folderOpen task by deleting it
TRIGGER: A .vscode/tasks.json holds a folderOpen task for a session that is dead, wrong, or duplicated, and the intended fix is to delete the task or hand-edit the file.
### HR-REVIVAL-GHOST-BUFFER-NOT-RESUME-001 -- Restored scrollback is not a restored session; never accept it as evidence revival works
TRIGGER: Judging whether session revival works, from a terminal that shows prior conversation history after a Cursor restart.
### HR-REVIVAL-VERIFY-AFTER-CURSOR-UPDATE-001 -- After a Cursor update, verify the revival settings before diagnosing anything
TRIGGER: Cursor has updated, or its settings UI was used, and revival is being investigated or declared healthy.
### HR-NOVELTY-001 -- Require the 13-question novelty proof before admitting a new institutional mega-system
TRIGGER: A proposal to build a new "fabric", "compendium", institutional operating system, kernel, civilization, governance layer, or intelligence platform (`modules/spec_gate/gate.py::check_novelty_gate`).
<!-- PP-HARD-RULES-END -->
