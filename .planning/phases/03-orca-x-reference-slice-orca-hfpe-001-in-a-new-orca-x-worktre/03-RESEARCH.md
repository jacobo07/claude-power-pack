# Phase 3: Orca X reference slice (ORCA-HFPE-001) - Research

**Researched:** 2026-12-05
**Domain:** downstream adopter slice in the private Orca X repo (Electron + React + zod telemetry + vitest/Playwright), aligned to the CPP value receipt and `value:` contract
**Confidence:** HIGH on what exists at Orca X `60dfe963b` (every path and line below was read or run this session); MEDIUM on the recommended design (Claude's discretion); LOW on e2e feasibility (nothing was installed or run)

**Privacy boundary.** This file lives in the public-by-default CPP repo. Orca X facts below are file paths, identifiers and line numbers only. No Orca X source is quoted and no product strategy is restated. Identifiers appear only where the phase packet itself names them or a gate has to match them.

<user_constraints>
## User Constraints

No `03-CONTEXT.md` exists, so there are no discuss-phase decisions. The binding text is the packet row (`vault/specs/HFPE-PHASES.md:5`), copied verbatim:

### Locked Decisions (from the phase packet, authoritative)
"Phase 3: Orca X reference slice (ORCA-HFPE-001) -- in a new Orca X worktree off fetched main: reconcile OX-HF-01..18; fix the hard-coded time_since_completed_ms=0 (onboarding-project-checklist.ts:28, use-onboarding-flow-persistence.ts:184); separate activity events from verified-value events bound to a real effect receipt; vitest + typecheck + e2e. No Orca X private detail in the CPP repo"

### Claude's Discretion
Everything the packet does not fix: which OX-HF rows are implemented versus reconciled-only, the receipt-to-event wiring, the plan split, and the e2e approach.

### Deferred Ideas (OUT OF SCOPE)
Phase 4 (flywheel), Phase 5 (distillation, issue comments), and P5 (second-family pilot, BLOCKED until the Owner names a product). The Orca X backlog itself says it must never preempt critical relay, terminal, dispatch, consent or continuity work, and that it is intake only.
</user_constraints>

## Summary

The slice is smaller than the 18-row backlog suggests, and the research found three facts that change the plan.

1. **The backlog is one file, and it is OPEN-only.** OX-HF-01..18 are defined in a single Orca X document, `.planning/BACKLOG-INTAKE-2026-12-04-human-first-product-experience.md`, table in section 3, added by commit `60dfe963b` (the only file that commit touches, 70 insertions). Header status reads "OPEN / BACKLOG INTAKE ONLY / NO IMPLEMENTATION OR LIVE DEVICE RUNS". Every row is OPEN. "Reconcile" therefore means: write an evidence-backed disposition per row against the current tree (DONE-by-existing-owner, IMPLEMENTED-in-this-slice, DEFERRED-with-reason, UNKNOWN), never flip an old OPEN. Priorities: rows 01-10 are P0, rows 11-16 are P1, rows 17-18 are P2 (see the reconciliation table below). [VERIFIED: Read of the intake file via `git show 60dfe963b`]

2. **The hard-coded zero is not two bugs, it is three call sites plus a schema that cannot tell a measurement from a constant.** `time_since_completed_ms: 0` appears at `src/renderer/src/lib/onboarding-project-checklist.ts:28` and `src/renderer/src/components/onboarding/use-onboarding-flow-persistence.ts:184`. The packet's line numbers are exact at `60dfe963b`. The schema (`src/shared/telemetry-events.ts:1121-1125`) only requires a non-negative int, so `0` validates. Two test files pin the constant as the expected value (`onboarding-project-checklist.test.ts:42,54` and `sidebar/project-added-default-checkout.test.ts:169`), so the fix must change those assertions or the suite goes red for the right reason. Both call sites also emit the event from the **renderer**, and `src/main/ipc/telemetry.ts:1-9` states the renderer is attacker-influenced. [VERIFIED: grep + Read]

3. **The checklist enum is mostly vocabulary, not behaviour.** The telemetry enum (`src/shared/telemetry-events.ts:833-845`) and state type list 11 activity items, but outside tests only three have a runtime setter: `choseAgent` (use-onboarding-flow-persistence.ts:178-186), `addedRepo` and `addedFolder` (via `markOnboardingProjectAdded`, callers listed below). Grep for the others (`ranFirstAgent`, `reviewedDiff`, `openedPr`) in non-test `src` finds only the type, the enum and the defaults in `src/shared/constants.ts:153-158`. So there is no existing "verified value" event to separate from: all three live events are pure activity. The slice must **introduce** the verified-value event, not relabel one. [VERIFIED: grep]

**Primary recommendation:** add a new, main-process-emitted, strict-schema telemetry event for a verified first value, built only from an existing effect receipt (the orchestration worker/dispatch receipts or the mission-result projection), with `time_to_value_ms` computed from two persisted instants and never defaulted; relabel the three existing activity events honestly (measure elapsed time from a real persisted start, or make the field optional and omit it when unmeasured). Prove it with vitest (pure builder + schema + mutants), `pnpm typecheck`, and one Playwright e2e that is allowed to end UNKNOWN on this host if Electron cannot launch. Do not claim e2e GREEN without an observed run.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Activity events (repo added, agent chosen) | Renderer | Main (validator) | Already renderer-emitted; they are claims about UI activity, not effects |
| Elapsed-time measurement for activity | Main (persisted onboarding state) | Renderer | A real start instant must be persisted by the state owner (`src/main/persistence/loading-store/store.ts:2755` area, `src/shared/onboarding-state-types.ts`), not held in a React ref |
| Verified-value event | Main process | Orchestration/runtime receipts | Only the server-side authority that wrote the effect can attest it (mirrors `source == "server"` in `modules/capability_runtime/value_receipt.py`); `MAIN_OWNED_TELEMETRY_EVENTS` at `src/main/ipc/telemetry.ts:34-39` is the existing mechanism that rejects renderer-originated copies |
| Receipt-to-value binding | Main process (pure builder in `src/shared`) | CPP verifier (offline contract) | A pure function that refuses unbound, stale, duplicate, foreign-workspace or sample receipts; unit-testable without Electron |
| Reconciliation of OX-HF-01..18 | Docs (Orca X `.planning`) | CPP phase summary (ids and dispositions only) | The backlog is a planning artifact; the CPP side records ids and verdicts, never content |
| E2E proof | Playwright `electron-headless` project | Xvfb | The repo's only app-level harness |

## Orca X findings (all at `60dfe963b`, branch `main` = `origin/main`)

### Repo state
- `/home/kobii/missions/hfpe-orcax`, branch `main`, HEAD and `origin/main` both `60dfe963bca94e1219fdbe27133147837c2c0928`. Clean. Only one worktree (the main one). `origin` is `/home/kobii/missions/orcax.bundle`. [VERIFIED: `git rev-parse`, `git worktree list`, `git remote -v`]
- `git fetch` is not required to be re-run: `origin/main` already equals `main`. Run `git fetch origin` inside the new worktree flow only to honour "off fetched main"; it reads a local bundle and is safe. This research did not fetch, branch or check out anything there.

### Backlog (OX-HF-01..18)
Single source: `.planning/BACKLOG-INTAKE-2026-12-04-human-first-product-experience.md` (Orca X repo). Parent authority pointers inside it: CPP issue #26 and the CPP generic backlog `vault/backlog/2026-12-04_human-first-product-experience.md` at blob `eef614775619a980e2cc8602b6f9c651a021985b`; Orca X issues #9, #10, #11. Row to HF mapping is in each row's parenthesis. Its section 4 says "A failure of a harness is UNKNOWN, not a green result" and "No claim of live mobile availability merely from a simulator or UI unit test", so rows needing a real Android or device leg cannot be closed on this host. [VERIFIED: Read]

Reconciliation classification the planner should use (derived from the row text, a design recommendation):

| Row | Prio | Realistic disposition in this slice |
|-----|------|-------------------------------------|
| OX-HF-01 | P0 | IMPLEMENT as the reconciliation artifact itself: caller inventory at `60dfe963b`, explicit UNKNOWN list |
| OX-HF-02 | P0 | IMPLEMENT the pure outcome-identity and receipt-binding builder (the core of this slice) |
| OX-HF-03 | P0 | PARTIAL: measured baseline of the wizard path only; any wizard refactor DEFERRED (risk to migrations and the existing e2e) |
| OX-HF-04 | P0 | DEFER, needs a real authorized Android/host leg (not available) |
| OX-HF-05 | P0 | DEFER (result-surface UI); record the receipt shape it will consume |
| OX-HF-06 | P0 | DEFER |
| OX-HF-07 | P0 | DEFER, tied to Orca X issue #11 proof; reuse the orchestration receipts, no second mission engine |
| OX-HF-08 | P0 | DEFER (cross-device, real device evidence required) |
| OX-HF-09 | P0 | IMPLEMENT: the packet's time_since_completed_ms fix and activity vs verified separation |
| OX-HF-10 | P0 | PARTIAL: mutants for fake receipt, wrong host, sample-as-live, duplicate, stale in vitest; real-leg residual stays UNKNOWN |
| OX-HF-11..18 | P1 (11-16), P2 (17-18) | DEFER with a one-line reason each; OX-HF-18 only gets a sanitized pattern note for CPP, nothing private |

This is a recommendation; the Owner has not decided which rows are in scope (see Open Questions).

### The two named call sites
- `src/renderer/src/lib/onboarding-project-checklist.ts` (28 lines). `markOnboardingProjectAdded(item)` is called for `addedRepo`/`addedFolder`; it reads onboarding state through `window.api.onboarding`, updates the checklist, then emits the event with the constant at **line 28**. Callers (non-test): `store/slices/repos.ts:87`, `components/sidebar/useAddRepoServerPathFlow.ts:3`, `use-add-repo-hosted-controller.ts:3`, `useCreateRepo.ts:8`, `NonGitFolderDialog.tsx:16`, `project-added-default-checkout.ts:10`. [VERIFIED: grep]
- `src/renderer/src/components/onboarding/use-onboarding-flow-persistence.ts`: emits the same event for `choseAgent` with the constant at **line 184**, only when `choseAgent && !wasAlreadyChosen`. Note this item is "agent selected in a wizard step", the exact activity the packet says must not pass for value. [VERIFIED: Read lines 150-215]
- Schema: `src/shared/telemetry-events.ts:1121-1125` (`item` enum, `time_since_completed_ms: z.number().int().nonnegative()`, `.strict()`), registered at `:1504`. Item enum `:833-845`; a compile-time sync guard at `:880-892` forces the enum to equal `keyof OnboardingChecklistState` minus `dismissed`, so adding or removing a checklist key breaks the build until the enum matches. Plan any state-shape change with that guard in mind. [VERIFIED: Read]
- There is no start instant in `OnboardingState` (`src/shared/onboarding-state-types.ts`: `flowVersion`, `closedAt`, `outcome`, `lastCompletedStep`, `checklist`). Honest elapsed time needs a new persisted field, which means a state migration (the type comment says `flowVersion` protects migrations). The alternative that needs no migration: stop pretending. Make the field optional or rename it, and omit it when no start was measured.
- Existing tests that assert the constant: `src/renderer/src/lib/onboarding-project-checklist.test.ts:42,54` and `src/renderer/src/components/sidebar/project-added-default-checkout.test.ts:169`. [VERIFIED: grep]

### Existing telemetry machinery to reuse (do not build a second pipeline)
- Validator and client: `src/main/telemetry/client.ts` (single enforcement point per the comment at `src/main/ipc/telemetry.ts:3-4`), consent in `src/main/telemetry/consent.ts`, cohort classifiers in `src/main/telemetry/`.
- IPC: `src/main/ipc/telemetry.ts`. Renderer `track` and main `track` funnel into the same function; main-only events are listed in `MAIN_OWNED_TELEMETRY_EVENTS` (`:34-39`). A verified-value event belongs in that set. [VERIFIED: Read]
- Event registry: `src/shared/telemetry-events.ts:1436-1504` (e.g. `agent_started`, `agent_prompt_sent`, `onboarding_agent_picked`, `activation_checklist_item_completed`). `agent_started` carries only kind, launch source, request kind, nth repo: it is also activity (a launch), not a result.
- Existing consent and "no payload" discipline: telemetry events are `.strict()` zod objects; keep the new event strict with ids and enums only.

### Effect receipts and "result projection" candidates (shapes only, no content)
The backlog says every claim must derive from "the existing authority and receipt, not a new inference layer", so the slice must pick an existing receipt rather than invent one. Candidates found:
- Orchestration worker start receipts: `src/main/runtime/rpc/methods/orchestration-worker-start-receipt.ts` (a receipt object with run, task and dispatch ids, a state that distinguishes `outcome_unknown`, stage and failure fields) and `orchestration-federation-start-receipt.ts`. These are start receipts: they prove a worker was started or failed, not that a result was delivered. Do not treat "started" as value.
- `src/shared/mission-job-locality.ts`, `mission-job-placement.ts`: mission job placement and host hydration claims (staleness bound is explicitly "not a measurement time").
- `src/shared/cognitive-workspace-projection.ts`, `desk-continuity-projection.ts`, `remote-workspace-session-projection.ts`, `project-host-setup-projection.ts`: existing projections. The backlog row OX-HF-05 targets Cognitive Workspace for result surfaces; its completeness gate is `config/cognitive-workspace-completeness.jsonc` run by `pnpm check:cognitive-workspace-completeness`.
- `src/shared/execution-effect-refusals.ts`: frozen refusal vocabularies, a model for a closed failure union.
- `src/main/runtime/orchestration/mutation-receipt-capacity.ts`: persistent mutation receipts in the orchestration DB (SQLite).
- `config/mobile-remote-effect-receipt-baseline.txt`: the mobile "confirmed effect" ratchet, enforced by `pnpm check:mobile-remote-effect-bubbles`.
[VERIFIED: file existence via `git ls-files` and Read of the first lines of each; deeper semantics NOT read this session]

**Gap.** I did not locate a single object that is "the result of an agent turn, delivered to a person". The planner must either (a) bind the first slice to the orchestration task/dispatch completion record the runtime already persists, after a Wave 0 read of the orchestration DB schema (`src/main/runtime/orchestration/`), or (b) bind it to a locally observable effect the app can attest from main (e.g. a persisted project registration), which is a weaker "first value" but a real receipt. Pick one explicitly (Open Question 2).

### Receipt alignment with CPP Phase 1 artifacts
Source of truth read this session: `modules/capability_runtime/value_receipt.py` (verbatim facts below).
- `SCHEMA = "hfpe.value_receipt/1"`; `REQUIRED_FIELDS = ("event", "subject", "effect", "observed_at", "source", "idempotency_key", "authority", "kind")`; `_KINDS = frozenset({"live", "sample"})`; `_SERVER_SOURCES = frozenset({"server"})`; verdict statuses `accepted`, `rejected`, `unknown`. [VERIFIED: value_receipt.py:77-91]
- Rules the Orca X builder must mirror (as TypeScript, not by importing Python): server-side source only; `kind` must be `live` when presented as live (a `sample` is refused); event must equal the expected event and must not be an activity (`is_activity`: click, install, dismiss, page view, queued request, submit; EN+ES); freshness (`max_age`) and future-date skew (default 60 s); duplicate `idempotency_key` refused; **a literal `time_since_completed_ms` of 0 without measured `started_at` and `completed_at` is rejected as "a constant, not a measurement"** (value_receipt.py:213-224 area); an unjudged receipt is `unknown`, never accepted. [VERIFIED: Read]
- Contract side: `vault/knowledge_base/cdio/CDIO-07-experience-contract.md:223` section 6.1 defines the top-level `value:` key (sibling of `experience:`), judged by `tools/design_gate.py`. The Orca X slice should state its first-value in these terms (event, subject, effect, authority, kind) in its own docs, with no copy of the CPP file into Orca X and no Orca X text into CPP. `human_first.py::classify` is the applicability gate (user-facing surfaces yes; headless/library/CLI abstain). [VERIFIED: Read headings; section body not re-read]
- The simplest honest alignment is **conformance by fixture**: Orca X emits (or can serialize in a test) a receipt-shaped record, and a CPP-side check runs `verify_receipt` on a synthetic receipt shaped like it. Keep that check in CPP with fully synthetic data; Orca X private ids never enter CPP fixtures.

## Standard Stack (Orca X, as pinned in its `package.json`)

| Tool | Version | Purpose |
|------|---------|---------|
| vitest | repo-pinned (`config/vitest.config.ts`) | unit tests; `environment: 'node'`, happy-dom via setup file, `include` covers `src/**/*.test.ts(x)` and `tests/e2e/**/*.unit.test.ts` |
| TypeScript | repo-pinned | `pnpm typecheck` = `tsc --noEmit` over `config/tsconfig.node.json`, `tsconfig.tc.cli.json`, `tsconfig.tc.web.json` |
| zod | repo-pinned | telemetry schemas, `.strict()` |
| Playwright via `@stablyai/playwright-test` | repo-pinned | `tests/playwright.config.ts`, project `electron-headless` |
| Electron | `^43.1.0` (registry shows 43.9.x) | e2e target |
| pnpm | 10.24.0 (`packageManager`; `pnpm --version` here also 10.24.0, corepack banner noted) | installs |

[VERIFIED: package.json lines, `npm view electron@43 version`]

No new dependencies are needed or recommended. **Package Legitimacy Audit: no new external packages are installed by this phase** (`pnpm install` restores the already-locked tree from `pnpm-lock.yaml`; nothing is added). If the planner adds any package, it must run the legitimacy gate first.

## Architecture Patterns

### Data flow (target state)
```
UI activity (repo added / agent chosen)            Orchestration/runtime effect
        |                                                    |
   renderer track()                              persisted task/dispatch receipt (main)
        |                                                    |
 activity event (strict, no value claim,          pure builder: bind receipt -> value record
 elapsed time only if a start was persisted)        refuses: unbound | stale | duplicate key |
        |                                           foreign workspace | sample | client-sourced
        v                                                    |
 main validator (src/main/telemetry/client.ts)               v
        ^                                       main-owned verified-value event (strict)
        |                                                    |
        +---------------- consent + cohort -----------------+
                                |
                        telemetry sink (existing)
```

### Pattern 1: pure receipt-to-event builder in `src/shared`
**What:** a side-effect-free function `(receipt, context) -> {status, event | reasons}` with the same four outcomes as the CPP verifier (accepted, rejected with named reasons, unknown, never throws). **When:** every verified-value emission goes through it. **Why:** testable under plain vitest with no Electron, mutants are trivially expressible, and it mirrors `verify_receipt`.

### Pattern 2: main-owned emission
Add the new event name to `MAIN_OWNED_TELEMETRY_EVENTS` so a compromised renderer cannot synthesize it; the renderer keeps emitting only activity events. Extend `src/main/ipc/telemetry.test.ts` to assert the renderer path refuses it. [CITED: src/main/ipc/telemetry.ts:3-9, 34-39]

### Pattern 3: measured or absent, never constant
`time_*` fields come from two persisted instants, or are omitted/`unknown`. A literal 0 is only legal when both instants exist and are equal. This is the same rule as `value_receipt.py` and is the principle behind the packet's bug.

### Anti-patterns
- Renaming the existing activity event to "value": it still fires on a wizard click. Keep it as activity.
- Computing elapsed time in renderer memory: lost on reload, so reloads would reset the clock and bias the metric low.
- A second telemetry pipeline or analytics store (the backlog forbids it) or new background workers.
- Putting Orca X identifiers, workspace paths or prompts in the CPP-side conformance fixture.

## Don't Hand-Roll

| Problem | Don't build | Use instead | Why |
|---------|-------------|-------------|-----|
| Event validation | custom checks | existing zod `.strict()` registry in `src/shared/telemetry-events.ts` | single enforcement point already; compile-time sync guards exist |
| Consent / opt-out / dedup | new gating | existing `src/main/telemetry/` client, consent and burst cap | opt-out is a stated acceptance (OX-HF-09) |
| Mission/receipt authority | a new result store | existing orchestration DB receipts | backlog forbids a second authority |
| Test launching of the app | custom Electron harness | `tests/e2e/helpers/*` (`electron-home-isolation.ts`, `electron-launch-args.ts`, `e2e-completed-onboarding-profile.ts`) and `tests/e2e/onboarding.spec.ts` | already isolates userData and seeds a repo |
| Receipt verification rules | new semantics | port the `value_receipt.py` rule set | one definition across CPP and the adopter |

## Common Pitfalls

1. **Schema still accepts 0.** Fixing the two call sites without tightening the schema leaves the door open for the next constant. Add a refinement or make the field optional so the compile-time and runtime paths both reject a bare literal; add a mutant test that reintroduces `0` and must fail.
2. **Tests that pin the bug.** Three assertions expect `0` (see above). A fix that leaves them green means the fix did not run. Update them to assert the measured or omitted behaviour.
3. **Enum sync guard.** Touching `OnboardingChecklistState` keys without the telemetry enum breaks `tsc` at `telemetry-events.ts:880-892`. Run typecheck after any state-shape edit.
4. **Max-lines ratchet.** `pnpm check:max-lines-ratchet` with `config/max-lines-baseline.txt` can fail on a grown file. `telemetry-events.ts` is already large (1600+ lines). Put new code in a new small `src/shared` module and import it.
5. **Lint is a huge aggregate.** `pnpm lint` chains about 30 checks (package.json:14). `pnpm check:ci-gate-coverage` also exists: a new gate or test dir may need registration (`config/ci-gate-coverage-baseline.txt`). Run the whole `pnpm lint` once on a baseline before editing so pre-existing red is known, not blamed on the slice.
6. **Node version.** `engines.node` is `24` (package.json ~line 314) but this host's `node` is `v22.23.3` (not 18 as the global CLAUDE.md states). `.npmrc` does not set `engine-strict`, so pnpm should warn, not refuse; native modules (better-sqlite3 / node-pty via `config/scripts/ensure-native-runtime.mjs` and the `postinstall` `rebuild-native-deps.mjs`) may fail to compile against 22. Treat any native failure as a host limit, record it, do not edit engines.
7. **Harness failure is not green.** The Orca X rules say a harness failure is UNKNOWN. A skipped or non-launching e2e must be reported as such in the CPP verification.
8. **Unrelated dirty trees.** The Orca X main checkout has no `node_modules`; never install into `/home/kobii/missions/hfpe-orcax`.

## Worktree creation (for the executor, not done here)

```bash
cd /home/kobii/missions/hfpe-orcax            # read-only research stopped here
git fetch origin                              # local bundle; origin/main currently == main == 60dfe963b
git worktree add -b hfpe/reference-slice /home/kobii/missions/hfpe-orcax-reference-slice origin/main
```
[ASSUMED: the target path is a suggestion; choose a path outside `/home/kobii/missions/hfpe-orcax` and outside the CPP repo.] The branch name `hfpe/reference-slice` is the caller's. `git worktree add` writes `.git/worktrees/` and a branch ref inside the Orca X repo's git dir; that is the one sanctioned mutation. Commit Orca X work on that branch only; do not push (origin is a bundle file).

## Environment Availability

| Dependency | Required by | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| node | everything | yes | v22.23.3 (repo wants 24) | none; native build may fail (risk) |
| pnpm | install, scripts | yes | 10.24.0 (corepack may try a download; `pnpm --version` worked) | `npx pnpm@10.24.0` |
| `node_modules` in Orca X | all test/typecheck | **no** (main checkout has none) | n/a | `pnpm install --frozen-lockfile` in the new worktree |
| pnpm content store | offline installs | yes, `/home/kobii/.local/share/pnpm/store/v10`, 3.6 GB | n/a | network install |
| npm registry | install | yes (`npm view electron@43 version` returned 43.9.x) | n/a | n/a |
| github.com (Electron binary download) | `ensure:electron-runtime`, postinstall | reachable (`curl -sI` HTTP/2 200) | n/a | none |
| Electron binary | e2e | **no** (`~/.cache/electron` empty) | n/a | download during install |
| gcc / g++ / make / python3 | native module builds | yes (`/usr/bin/...`) | not versioned here | n/a |
| Xvfb / xvfb-run | e2e headless | yes (`/usr/bin/Xvfb`, `/usr/bin/xvfb-run`) | n/a | n/a; `DISPLAY` is unset so wrap with `xvfb-run -a` |
| Electron shared libs | e2e | libnss3, libgtk-3, libasound found under `/usr/lib/x86_64-linux-gnu` (`ldconfig` not installed; found with `find`) | n/a | n/a |
| Playwright browsers | not needed (Electron driven) | cached chromium dirs exist, irrelevant | n/a | n/a |
| Android device / emulator | OX-HF-04, 08 | not checked, assumed absent | n/a | DEFER those rows |

**Missing with no fallback:** none proven. **Unverified:** a full `pnpm install` was NOT attempted (it would write a store and a tree); whether the `minimum-release-age=4320` `.npmrc` setting blocks resolution of any locked version is unknown, and the frozen lockfile should sidestep it. `[ASSUMED]` that the install succeeds on Node 22.

### E2E feasibility (the main risk)
- Command exists: `pnpm run test:e2e` = `ensure:electron-runtime` + `npx playwright test --config tests/playwright.config.ts --project=electron-headless`. The onboarding spec is `tests/e2e/onboarding.spec.ts` (674 lines; tests at lines 163, 185, 322, 345, 390, 422, 497, 527, 547, 573, 600, 629). Run just it with `... tests/e2e/onboarding.spec.ts`. [VERIFIED: package.json, Read]
- `globalSetup` **builds the Electron app** (config comment) unless `SKIP_BUILD=1`; the build is slow and needs the full toolchain. Per-test timeout is 120 s; cold starts are slow.
- Prerequisites found present (Xvfb, GTK/NSS/ALSA libs, network). Prerequisites unknown until tried: Electron 43 on this kernel under Xvfb, sandbox flags (running as non-root may need `--no-sandbox`; `tests/e2e/helpers/electron-launch-args.ts` exists for this), GPU absent, native modules built for Electron ABI via `ensure:electron-runtime`.
- Recommendation: make e2e a **late, explicitly bounded plan** with a go/no-go probe first (install, `ensure:electron-runtime`, run one existing spec under `xvfb-run -a`). If the probe fails, record the exact failing output and mark the e2e acceptance UNKNOWN per Orca X's own rule; do not fake it by mocking Electron. If the probe passes, add one new spec that drives the real onboarding to completion and asserts the activity event never carries a constant and that no verified-value event fires from a wizard completion alone.

## Validation Architecture

### Test framework
| Property | Value |
|----------|-------|
| Framework | vitest via `pnpm test` (runs `ensure-native-runtime --runtime=node` first) or direct `npx vitest run --config config/vitest.config.ts <files>` |
| Config | `config/vitest.config.ts` |
| Typecheck | `pnpm typecheck` (three tsc projects), plus `pnpm typecheck:e2e-hwf` if e2e helpers change |
| E2E | `pnpm run test:e2e` or the targeted `npx playwright test tests/e2e/<spec> --config tests/playwright.config.ts --project=electron-headless`, wrapped in `xvfb-run -a` here |
| Quick run | `npx vitest run --config config/vitest.config.ts src/shared/<new>.test.ts src/renderer/src/lib/onboarding-project-checklist.test.ts src/renderer/src/components/sidebar/project-added-default-checkout.test.ts src/main/ipc/telemetry.test.ts` |
| Full suite | `pnpm test` (very large; run as a final gate, expect baseline red to be pre-existing and capture it first) |
| Gates to also run | `pnpm check:max-lines-ratchet`, `pnpm check:ci-gate-coverage`, `pnpm check:tracked-secrets`, `oxlint` |

### Acceptance to proof map
| Acceptance (from the packet) | Proof | Command | Exists? |
|---|---|---|---|
| time_since_completed_ms no longer a constant at both sites | updated unit tests assert measured or omitted; grep gate finds no remaining `time_since_completed_ms: 0` literal in non-test `src` | vitest files above + `grep -rn "time_since_completed_ms: 0" src` returns only tests that assert refusal | tests exist (need editing); new grep test is Wave 0 |
| Schema cannot accept an unmeasured constant | schema unit test: bare 0 refused, measured value and omission accepted; mutant reintroducing 0 fails | vitest on `telemetry-events` tests | new, Wave 0 |
| Activity separated from verified-value | pure builder tests: wizard completion, queued/started receipt, agent chosen all yield `rejected`; only a bound live receipt yields an event | vitest, new `src/shared` test | new, Wave 0 |
| Bound to a real effect receipt | builder refuses: no receipt, client-sourced, sample as live, stale, duplicate key, foreign workspace, wrong host, future-dated; returns `unknown` when no authority is supplied | vitest mutant table | new |
| Verified event is main-owned | IPC test: renderer attempt to emit it is refused | `src/main/ipc/telemetry.test.ts` extension | extend |
| Opt-out and no sensitive payload | existing consent tests still green; new event schema `.strict()` with ids and enums only | existing consent tests + schema test | partial |
| OX-HF-01..18 reconciled | one dispositions document in Orca X `.planning` with every row id and a verdict, and a CPP-side table of ids and verdicts only | `grep -c "OX-HF-" <doc>` equals 18 distinct ids; every row has one of the four verdicts | new |
| typecheck | no errors across 3 projects | `pnpm typecheck` | exists |
| e2e | onboarding flow still passes; no value event from wizard completion | `xvfb-run -a npx playwright test tests/e2e/onboarding.spec.ts ...` | exists (new case needed); outcome may be UNKNOWN |
| CPP alignment | `verify_receipt` accepts a synthetic receipt shaped like the Orca X value record and rejects the same record with `source` changed, `kind=sample`, a literal 0 time, or a duplicate key | `python3 -m pytest -q tests/test_value_receipt*.py` style check in CPP (confirm the actual test file name in Wave 0) | partly exists in Phase 1 |
| No private detail in CPP | grep of CPP changes for Orca X source excerpts and private ids | manual diff review plus a grep gate on the CPP phase files | new, trivial |

Mutation discipline: every new gate needs a planted mutant that must turn it red (HFPE phase 1 and 2 convention). Record each mutant and the observed red.

### Wave 0 gaps
- Baseline run in the new worktree before any edit: `pnpm install --frozen-lockfile`, `pnpm typecheck`, the quick vitest set, `oxlint`, `pnpm check:max-lines-ratchet`. Capture red as pre-existing.
- E2E go/no-go probe (install Electron runtime, run one existing spec under Xvfb).
- Read the orchestration receipt schema (`src/main/runtime/orchestration/` db and `orchestration-worker-start-receipt.ts`) to choose the receipt (Open Question 2).
- Confirm the CPP-side value receipt test file name and runner (`ls tests | grep -i value`), not read this session.

## Security Domain

| ASVS category | Applies | Control |
|---------------|---------|---------|
| V5 Input validation | yes | zod `.strict()` schemas; main re-validates; renderer is untrusted (`src/main/ipc/telemetry.ts:3-9`) |
| V8 Data protection / privacy | yes | no raw prompt, terminal, document, path or workspace name in events; consent and opt-out preserved |
| V4 Access control | partial | main-owned event set prevents renderer forgery |
| V2/V3/V6 | no new surface | none added |

Threats: forged value event from a compromised renderer (STRIDE spoofing; mitigation main-owned set), replayed receipt (duplicate-key refusal), stale or foreign-workspace receipt counted as value (freshness and subject-binding checks), telemetry carrying content (strict schema, ids and enums only). `pnpm check:tracked-secrets` is part of lint.

## Runtime State Inventory
Not a rename or migration phase, with one exception: if a persisted start instant is added to `OnboardingState`, a state migration is needed (stored data: the user-profile onboarding state loaded by `src/main/persistence/loading-store/store.ts` and normalized in `src/main/persistence/applying-settings/onboarding-normalization.ts`). Existing profiles must load unchanged with the new field absent (absent means unmeasured, not 0). Other categories (live service config, OS-registered state, env vars, build artifacts): none identified; not exhaustively audited.

## Recommended plan split (executor-ready)

All plans after the first run **in the new Orca X worktree**, with CPP-side evidence committed to this repo under `.planning/phases/03-.../` carrying ids, commands and verdicts only.

- **03-01 (Wave 0 and reconciliation):** create the worktree off `origin/main`, install, baseline gates and the e2e go/no-go probe; produce the OX-HF-01..18 disposition table (Orca X doc) and a sanitized id-and-verdict copy for CPP. Choose the receipt (Open Question 2). Output: baseline red list, probe result, dispositions.
- **03-02 (activity honesty, OX-HF-09 part 1):** fix both call sites, tighten the schema, update the three constant-pinning tests, add the grep gate and a reintroduce-0 mutant. Vitest + typecheck.
- **03-03 (verified-value event, OX-HF-02/09/10):** pure builder, new strict event, main-owned registration, receipt-binding mutants (fake, wrong host, sample, stale, duplicate, client-sourced), IPC test. Vitest + typecheck + lint gates (max-lines, ci-gate-coverage).
- **03-04 (e2e and CPP alignment):** extend `tests/e2e/onboarding.spec.ts` or add one spec asserting no value event on wizard completion; run under `xvfb-run -a` if the probe passed, else record UNKNOWN with the failing output. CPP-side conformance check via `verify_receipt` on a synthetic receipt, phase VERIFICATION, privacy grep.

Wave order: 03-01 first; 03-02 and 03-03 can parallelize only if they do not both edit `telemetry-events.ts` (they do; run sequentially or have 03-03 add a new file and a one-line registry edit after 03-02 merges). 03-04 last.

## State of the Art
Not applicable beyond: the value-receipt pattern (typed, versioned, server-side, idempotent, fresh, with measured elapsed time) is the CPP Phase 1 definition adopted here. [CITED: modules/capability_runtime/value_receipt.py]

## Assumptions Log

| # | Claim | Section | Risk if wrong |
|---|-------|---------|---------------|
| A1 | `pnpm install --frozen-lockfile` succeeds on Node 22 with `engines: 24` | Environment, pitfall 6 | Native build failure blocks all vitest runs needing native runtime; fallback is installing a Node 24 via a version manager (needs Owner ok) |
| A2 | Electron 43 launches under `xvfb-run -a` on this host | E2E feasibility | e2e ends UNKNOWN; acceptable per Orca X rule but the phase cannot claim e2e green |
| A3 | New worktree path `/home/kobii/missions/hfpe-orcax-reference-slice` is acceptable | Worktree | Cosmetic |
| A4 | Android/device legs are unavailable, so OX-HF-04/08 defer | Reconciliation table | If a device exists, scope could grow |
| A5 | The proposed OX row dispositions are the right scope split | Reconciliation table | Owner may want rows 05-07 implemented; plan grows by a UI wave |
| A6 | The orchestration receipts are suitable value evidence | Receipts section | If they only prove "started", use the weaker locally attested effect or defer value to a later phase |

## Open Questions

1. **Which OX-HF rows are in scope?** Recommended: implement 01, 02, 09 and the mutant half of 10, partial 03; defer the rest with reasons. Needs Owner or planner confirmation; the backlog itself forbids preempting critical work.
2. **What is "the real effect receipt" for the first verified value?** Candidates are the orchestration dispatch/worker records, the mission-result projection, or a locally attestable project-registration effect. Wave 0 must read the orchestration schema before the plan commits. If none attests a delivered result, the honest slice delivers the builder, the refusal behaviour and the activity fix, and states "value event has no live producer yet" rather than inventing one.
3. **Persisted start instant or omit the field?** Adding a field means a state migration and the sync guard; omitting is cheaper and honest. Recommend omit-when-unmeasured for the three existing activity events and require measured time only on the new verified event.
4. **Should the CPP verifier gain a TypeScript twin or only a conformance fixture?** Recommend fixture only (no second implementation to drift), as in the alignment section.
5. **Can Node 24 be installed if Node 22 fails the native build?** Needs Owner ok.

## Sources

### Primary (read this session)
- `vault/specs/HFPE-PHASES.md` line 5 (CPP); `modules/capability_runtime/value_receipt.py` (CPP, lines 1-260); `vault/knowledge_base/cdio/CDIO-07-experience-contract.md:223-238`.
- Orca X `60dfe963b`: `.planning/BACKLOG-INTAKE-2026-12-04-human-first-product-experience.md`; `src/renderer/src/lib/onboarding-project-checklist.ts`; `src/renderer/src/components/onboarding/use-onboarding-flow-persistence.ts:150-215`; `src/shared/telemetry-events.ts:825-895,1095-1140`; `src/shared/onboarding-state-types.ts`; `src/main/ipc/telemetry.ts:1-50`; `config/vitest.config.ts`; `tests/playwright.config.ts`; `package.json` scripts and engines; `.npmrc`.
- Commands run: `git log`, `git show --stat 60dfe963b`, `git rev-parse origin/main main`, `git worktree list`, `npm view electron@43 version`, `curl -sI https://github.com/...`, `find` for shared libs, `which xvfb-run`.

### Secondary / not read
- Orca X orchestration DB schema, `cognitive-workspace-projection.ts` semantics, `.planning/workstreams/ownership-continuity`, GitHub issues #9/#10/#11 (not fetched). The mobile tree was not inspected.

## Metadata
**Confidence breakdown:** reconciliation source and call sites HIGH; receipt choice LOW (not read to the schema level); e2e feasibility LOW (no run attempted); CPP alignment HIGH.
**Research date:** 2026-12-05. **Valid until:** Orca X `main` moves past `60dfe963b` (re-check the two line numbers) or 7 days.
