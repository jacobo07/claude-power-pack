# PP Deferred Backlog â€” activation criteria

> Items that could NOT honestly close in the 2026-06-08 session-close
> sprint, each with an explicit activation criterion so a future session
> picks them up without re-discovery. Source audit:
> `vault/audits/session_close_2026-06-08.md`.

---

## D1 â€” apex-completion-standard.md bidirectional drift (verify_spp: `mirror-parity` + `drift-report`)

**State:** global `~/.claude/knowledge_vault/core/apex-completion-standard.md`
(174 350 B, LF-SHA `e553bcc`) â‰  repo copy (158 278 B, LF-SHA `03d9775`).
Both STRICT-FAIL rows share this single root cause.

**Why deferred (not a mechanical looseâ†’PP sync):** the divergence is
**bidirectional and cross-project**, so a blind copy in either direction
destroys content (HR-006: "sync direction propagates corruption
byte-perfectly"):
- **global-only (+195 substantive lines):** *other projects'* axes â€”
  KobiiCraft "NLâ†’DNA Axis" (SesiÃ³n 15), KobiMapEngine Sesiones 16-20,
  "Database Migration Doctrine". The global vault is a **shared
  multi-project accumulator**.
- **repo-only (+178 substantive lines):** PP-only clauses â€” C20
  MCP-Resilience, C21 Slash-Recovery, PP Dataset Baseline (v15),
  Security-First (v16), and now C26/C27 (this session).

**Activation criterion:** Owner decides the canonical model. Two options:
1. **Union-merge** â€” append the PP-only axes into global AND the
   cross-project axes into repo until LF-SHAs match. Tedious, must
   de-dup, must preserve both projects' content.
2. **De-scope the file from mirror-parity** â€” if the apex doc is
   *intentionally* a shared cross-project accumulator that cannot be
   kept in byte-parity, remove it from `verify_global_mirrors.py`'s
   PAIRS list and track PP clauses in a PP-exclusive ledger instead.

Recommended: option 2 (the file's content proves it serves multiple
projects; byte-parity is the wrong invariant for it). ~30-45 min once
the model is chosen.

---

## D2 â€” hooks-registration 6/7 (verify_spp: `hooks-registration`)

**State:** `verify_hooks_registration.py` reports `HOOKS_REG_PROBE=6/7`.
Sub-check `idempotency-mod` fails: 6 hook markers are built on disk but
absent from `~/.claude/settings.json`:
`restart_resume`, `output_contract_stop`, `budget_monitor`, `jit_warm`,
`cascade_check_bash`, `secret_firewall_gate`.

**Why deferred:** writing `~/.claude/settings.json` is **Owner-side** â€”
the classifier hard-denies agent edits to it (HR-001,
`feedback_automode_denies_self_modification`). The PP-internal half
(hook scripts) is shipped; only the registration step remains.

**Activation criterion (Owner runs):**
```
python tools/verify_hooks_registration.py        # re-run WITHOUT --dry-run to commit
```
The probe already prints "Re-run without --dry-run to commit." Once the
Owner applies it (or runs the documented `settings_merger.py register-*`
commands), the marker set reaches 11/11 and the row passes.

---

## D3 â€” paths+secrets residual: doc-class (35) + secret-class (9) (verify_spp: `paths+secrets`)

**State after this session's CODE-class fix:**
- `path-leak (code)`: **0** âœ… (3 benchmark JSONs allowlisted â€”
  machine-generated host-pinned records).
- `path-leak (doc)`: 35 in 26 files â€” narrative/command/setup docs that
  reference `C:\Users\User\...` (e.g. `commands/*.md`, `docs/HOOKS_SETUP.md`,
  `vault/knowledge_base/ukdl-universal.md`, dataset + audit `.md`).
- `secret hits`: 9 in 3 files â€” canonical **fake** AWS doc example
  access-key IDs in `tools/secret_rotation_advisor.py`, VPS-IP narrative
  in `vault/audits/manual_tools_audit_*.md`, ssh-alias narrative in
  `vault/knowledge_base/pp_dataset/pp_dataset_01_identity.md`.

`normalize_paths.py` exits 1 while `--check` sees any unallowed doc OR
secret hit, so the row stays RED until both classes reach 0.

**Why deferred:** all 35+9 are non-leaks (narrative / canonical fixtures),
but clearing them correctly means **surgical per-file allowlist entries**
(26 doc + 3 secret), not a broad glob â€” the allowlist is intentionally
file-specific so it never masks a *future* real leak. Doing 29 reviewed
entries exceeds the 30-min defer threshold. NOTE: the secret-class
allowlist edit also trips the HR-SECRET PreToolUse firewall when the
comment names the example-key literal â€” author comments without the
literal token.

**Activation criterion:** add 29 surgical allowlist entries to
`tools/normalize_paths.py::ALLOWLIST` ({"doc-path"} for the 26 narrative
docs, {"secret"} for the 3 fixture/narrative files), each with a one-line
justification matching the existing host-pinned/fixture precedent. Then
`python tools/normalize_paths.py --check` exits 0. ~30-45 min.

---

# Added 2026-09-30 (session 5fb53f17) â€” Owner: "leave everything remaining in the backlog"

## D4 â€” PP Self-Eval: observe the first night (acceptance Â§4.4)

**State:** scheduled task `PP-SelfEval` installed (daily 03:30), code at `e079c57`, gate
`tools/test_pp_eval.py` 38/38. No night has run yet.

**Why deferred:** it can only be observed after 03:30.

**Activation criterion:** after 2026-10-01 03:30, read `~/.claude/state/pp-eval/nights.jsonl`.
Pass = one row with a harvest block or a named skip reason (RAM < 6 GB, owner active). No row
at all = the task did not fire: check `schtasks /Query /TN PP-SelfEval /V` LastTaskResult.
Resumption: `vault/specs/pp-self-eval.RESUMPTION.md`.

**2026-10-01 â€” PASS on the criterion, and a defect it exposed, FIXED.** The task fired:
row `started 2026-10-01T01:30:01Z`, `SKIPPED: a session transcript changed in the last 15 min
(2639597a-....jsonl)`. That transcript is the worker of mission `m-20f1013db18c` (RUNNING), and
7 missions were RUNNING, so "owner active" would have skipped every night a mission was in
flight and D6 could never start. Fix in `nightly.owner_active`: a transcript whose session owns a
live mission (`gsd_mission.mission_for_session`) is not the Owner; an unavailable mission store
fails closed. Gates V-EVAL-MISSION-WORKER-NOT-OWNER, -ENDED-MISSION-IS-OWNER (control),
-MISSION-LOOKUP-FAILS-CLOSED; suite 41/41; isolated drill 2/2 KILLED, control 41/41. Note for
future drills: the harness must also copy `tools/gsd_mission.py` + `tools/gsd_long_run.py`, or
the control goes red. Next observable: tomorrow's row should not skip on a mission worker.

## D5 â€” PP Self-Eval: 5 mutation drills never ran

**State:** S1 4/4 and S2â€“S4 7/12 killed, 0 survived. Not run: quota mid-night stop, quota
ceiling, lock, owner-active skip, proposal gating (`drills_s2s4.json` entries 9â€“13; harness
`eval_drill.py` with a clean-copy control). Both lived in session scratchpad 5fb53f17; if it is
gone, rebuild from the drill list in commit `0ba8565`'s message and this entry.

**Why deferred:** Claude Code reaped the drill for host memory pressure (1.9 GB free of 31 GB)
and asked that it not be restarted unprompted.

**Activation criterion:** free RAM >= 6 GB. Run the 5 drills on isolated copies; each must
print KILLED and the live files must hash unchanged. ~20 min.

**2026-10-01 â€” 4 of 5 RUN on GEX44, all KILLED.** The handoff of 5fb53f17 listed 4 unrun
(`d5_b.json` + `d5_c.json`); `d5_a.json` (quota ceiling) is not re-verified here and its
earlier result is not on record in this entry. Method: `git archive` of HEAD `8a7cfaa`
(subject paths last changed `caeec1a`) for `modules/pp_eval`, `modules/owner_queue`,
`tools/test_pp_eval.py` and its fixture, copied to `kobii@gex44:~/drills/d5-<ts>/`; the
harness was `eval_drill.py` with its hardcoded `PP = ~/.claude/...` replaced by an argument,
because on GEX44 that path is the host's own live install, not the laptop's HEAD. Result:
CONTROL clean copy `PP_EVAL_PASS=38/38`; KILLED V-EVAL-QUOTA-STOPS-NIGHT,
V-EVAL-LOCK-REFUSES-SECOND, V-EVAL-OWNER-ACTIVE-SKIPS,
V-EVAL-PROPOSAL-QUEUED-ONLY-WHEN-ACTIONABLE; exported tree hash unchanged. Laptop files never
touched. Remaining: re-run V-EVAL-QUOTA-CEILING-SKIPS (`d5_a.json`) if its first result
cannot be found.

## D6 â€” PP Self-Eval: bank has 0 validated tasks (need >= 8)

**State:** first real harvest reaped after 2 legitimate rejections (an environment-dependent
mirror test; a 200-check suite red at its own fix). Nights harvest 5 per night on their own.

**Why deferred:** memory pressure; the nightly run will continue it without a session.

**Activation criterion:** `python tools/pp_eval.py status` shows `bank_tasks`. If still < 8 after
3 nights, PP's history is too environment-bound (many tests read the live install): add repos
whose tests read their own tree to `~/.claude/state/pp-eval/config.json` `"repos"`.

**2026-10-01:** `bank_tasks: 0, rejected: 2`. Night count toward the 3-night rule: 0 that ran
(the only night skipped on a mission worker, fixed in D4). Not harvested on GEX44 instead: the
bank validates tasks in the environment that ran them, and the nights run on Windows.

## D7 â€” Capability gaps 2â€“6 (audit `vault/audits/se-capability-gaps-2026-09-30.md`)

**State:** gap 1 (self-eval) built. Open, in the audit's order: (2) post-edit diagnostics â€”
`quality-gate.js` only reminds, nothing runs ruff/tsc on an edited file; (3) testing aimed at
user code â€” hypothesis and coverage installed, unused; mutation machinery points at PP only;
(4) SAST + dependency CVE scanning â€” semgrep, osv-scanner/pip-audit not installed; (5) symbol-
level code intelligence â€” no language server installed; (6) CI for PP's own 600+ gates.
Cheap alongside: wire `refcheck` and `done_gate` (built, no caller).

**Why deferred:** Owner chose gap 1 first; each is its own T2 spec.

**Activation criterion:** Owner picks the next gap. Gap 2 is the cheapest (ruff is installed).
Once D4â€“D6 give verdicts, re-rank using the self-eval's own data.

**2026-10-01: gap 2 DONE** â€” `hooks/post_edit_diagnostics.js`, spec
`vault/specs/post-edit-diagnostics.md` (LIVE rows + evidence), 88e8c91 / cfa3275, registered
and proven live. Open: gaps 3â€“6 (each its own T2 spec) and the cheap `refcheck` / `done_gate`
wiring; still waiting for the Owner to pick.

**2026-10-01: gap 3 v1 BUILT** (Owner: "3") â€” `tools/test_gaps.py` + `/test-gaps`, spec
`vault/specs/test-gaps.md`, dc7f781. Uncovered changed lines + surviving mutants on covered
changed lines, in an isolated copy; subprocess-driven tests measured. 14/14 gates; GEX44 drill
6/6 KILLED. Not in v1: hypothesis, fuzzing, flaky tests, non-Python. `/test-gaps` copied live
2026-10-01 (Owner "y"). Real project verified on GEX44 (75b0fd7).

**2026-10-01: gap 4 v1 BUILT** (Owner: "gap 4") â€” `tools/security_scan.py` + `/security-scan`
(live), spec `vault/specs/security-scan.md`. semgrep 1.178.0 (own venv `Apps\semgrep-venv`)
on changed lines + osv-scanner v2.6.0 (official release, SHA-256 verified, `Apps\osv-scanner`)
over lockfiles, `introduced` vs `existing`. UNCHECKED never reads as CLEAN. 12/12 gates (452 s,
needs network). Not in v1: done-gate wiring (blocking Stop hook + network scan = the starvation
shape), SBOM, licences. Open: gaps 5â€“6.

## D8 â€” Mission continuity: merge the UKDL candidates

**State:** `vault/knowledge_base/mission_continuity/UKDL_CANDIDATES_DURABLE_SUBSTRATE.md` not yet
merged into `ukdl-universal.md`. On 2026-09-30 another pane held 884 uncommitted lines there.

**Why deferred:** committing that file would sweep the other pane's hunks into this commit.

**Activation criterion:** `git status -- vault/knowledge_base/ukdl-universal.md` is clean. Then
merge by pathspec and check the hunk headers before committing.

**2026-10-01 check:** still blocked. `ukdl-universal.md` now carries 1248 uncommitted lines
(was 884) and was written 10:45, seven minutes before the check: a live writer.

## D9 â€” Delete the `gsd-long-smoke` worktree and branch `gsd-autonomous-run`

**State:** leftover from the M6 canary; obligation 3 of the 2026-09-30 rollover capsule.

**Why deferred:** destructive; needs an explicit Owner yes (a bare "y" to a two-option question
was not taken as one).

**Activation criterion:** Owner says delete. Then read both first (worktree status, unpushed
commits on the branch) and delete only if nothing unique would be lost.

**2026-10-01 â€” Owner said delete; NOT deleted, unique work found.** Repo
`Desktop\Cursor Projects\gsd-long-smoke` (no remote), worktree
`.claude\worktrees\gsd-autonomous-run`, branch head `806f202`. The branch carries **78 commits on
no other ref** (`rev-list --count master..gsd-autonomous-run`; a first query with `--exclude`
returned 0 and was wrong), and the worktree holds uncommitted work: 4 modified files (+76/-17)
and untracked `smoketext/reverse.py`, `tests/test_reverse.py`, phase `09-word-count`, last
written 2026-09-29. Needs a second answer: archive first (git bundle of the branch + a copy of
the dirty worktree under `~/.claude/backups/`) then delete, or keep.

**DONE 2026-10-01 16:2x** (Owner: "delete"). State re-verified first (head 806f202, 78 unique,
same diff, no write since 09-29, no process). Archived to
`~/.claude/backups/d9-gsd-long-smoke-20261001-162241/`: `gsd-autonomous-run.bundle` (verify OK,
head 806f202) + `worktree/` (190/190 files, uncommitted files hash-identical). Then
`git worktree remove --force` and `git update-ref -d refs/heads/gsd-autonomous-run 806f202`
(deletes only at the expected head). Restore drill: cloning the bundle gives head 806f202, 91
commits, 78 not on master. Restore with `git fetch <bundle> gsd-autonomous-run:gsd-autonomous-run`.

## D10 â€” `test_hook_mirror_identity` red 3/5 (other panes' files)

**State:** new live/repo drift in `hook-dispatcher.js`, `zero-issue-gate.js`; stale
KNOWN_DIVERGENCES entries `closer-guard.js`, `learning-sentinel.js`,
`windows-bash-bridge-guard.js`. `research-intent-detector.js` was reconciled in `55fe169`.

**Why deferred:** those files belong to live work in other panes.

**Activation criterion:** when those panes commit, decide per file which side wins (the gate's
own instruction), sync, and drop the stale entries so the ratchet turns.

**2026-10-01 â€” now 4/5.** Stale entries dropped (the three files are identical on both sides).
Decisions on the two drifts, neither applied:
- `zero-issue-gate.js`: **repo wins.** Committed (6f897bf 09-28, 745cc3b 09-27) and a behavioural
  superset of live (live is the 09-16 build; its 42 "unique" lines are the pre-refactor shapes,
  and MIX_ENV, jwExemptionGranted and the BLOCKED_DELIVERY notice all survive in repo; only the
  footer wording changed). Never deployed, so the "never starve the host" fix is not live.
  Deploy = back up `~/.claude/hooks/zero-issue-gate.js`, copy the repo file over it, `node
  --check`. Refused twice by the auto-mode classifier (self-modification). **DEPLOYED
  2026-10-01 15:33** after the Owner left auto mode ("try the hook thing again"): live == repo
  (SHA-256), `node --check` OK, old 09-16 build at `~/.claude/backups/hooks-20261001-153359/`.
  Mirror gate still 4/5, now only on `hook-dispatcher.js`.
- `hook-dispatcher.js`: **repo is ahead, not applied.** Its only difference is uncommitted work of
  another pane (names the abandoned scripts in `CHAIN-DEADLINE-ABANDONED before pool`; `node
  --check` OK, `restSteps` in scope). Idle since 09-30 20:27. Deploy after that pane commits it.

---

# Added 2026-10-10 â€” GSD X Reconstruction Fabric deferred program

## D11 â€” REA as Reconstruction Evidence Fabric / Static Oracle substrate

**State:** architectural program defined in session; not yet implemented or benchmarked against the live Reconstruction Factory. REA is treated as a donor/provider layer, not as a new reconstruction owner.

**Why deferred:** this is a multi-phase substrate change touching evidence identity, oracle abstraction, proof, Wii/PPC admission and cross-title analysis. It should not interrupt active reconstruction work until a bounded canary proves concrete ROI.

**Activation criterion:** run a read-only WSR DOL canary against current REA + available Ghidra/Hopper path. Continue only if binary/load truth and evidence quality are good enough to preserve or improve current DTK/compiler/objdiff authority.

**Deferred scope (complete):**
- Keep ownership boundaries explicit: GSD X/KEOS govern; Reconstruction Fabric/Mission Compiler decides; `decomp` remains capability engine; REA sits behind a Static Oracle/Evidence adapter rather than becoming a fourth pipeline.
- Build a canonical Reconstruction IR spanning functions, basic blocks, calls, globals, strings, relocations, types, vtables, TU/object identity, compiler facts, semantic hypotheses, runtime observations and proof. Preserve provider/version, binary hash, analysis profile, evidence identity, provenance, truth status and invalidation dependencies.
- Add explicit Multi-Oracle Consensus without silent fallback. Ghidra/Hopper/DTK/compiler/runtime disagreement creates a contradiction object; agreement is weighted by lineage so derived evidence is not double-counted as independent.
- Add dependency fingerprints to evidence and incremental invalidation. Reuse remains valid only while binary/toolchain/provider/type/runtime assumptions remain valid; invalidate only the affected closure.
- Introduce typed reconstruction unknowns such as TYPE, COMPILER_BEHAVIOR, SEMANTIC_ROLE, RUNTIME_EFFECT, HOMOLOGY, SOURCE_SHAPE, OWNERSHIP, INTERFACE and PROOF_AUTHORITY, with repo-derived extension rather than a permanently closed enum.
- Wii/PPC admission gate: verify DOL/REL, Broadway PPC big-endian, section/load/BSS truth, entrypoint, relocations/import/module relations, functions, assembly, xrefs, callers/callees, pseudocode and reproducibility before trusting the substrate.
- If the canary passes, create a Wii/Broadway PPC evidence-backed profile/overlay for DOL/REL, ABI/compiler/runtime facts. Do not encode folklore as fact; only evidence-backed RVL SDK/RFL/NW4R/EGG/CodeWarrior knowledge enters.
- Build Cross-Binary Entity Alignment / Cross-Title Homology over Reconstruction IR for WSR â†” Wii Sports and later titles/builds. Classify EXACT, RELOCATED, NEAR, STRUCTURAL, FAMILY and NOVEL across functions plus types/vtables/globals/TUs/strings/call neighborhoods.
- Add Differential Evidence / Differential Dossiers so homologous entities materialize only the delta, retained/common facts and compatible source transformations rather than two full dossiers.
- Adopt retained Evidence as the durable object and reconstruction-specific projections as the model-facing unit: triage, type, compiler, homology, runtime and proof projections. Full-read admission gate prefers facet/range/symbol/projection/query before whole evidence materialization.
- Evolve REA-style Reconstruction Obligation Ledger into a live Proof Graph/runtime state: claims, owners, dependencies, proof requirements, evidence, unknowns, contradictions, dispositions and completion level. New evidence may close, weaken, invalidate or unlock obligations.
- Keep fail-closed truth levels separate: IDENTIFIED, STRUCTURALLY_SUPPORTED, SEMANTICALLY_SUPPORTED, BUILD_PROVEN, BINARY_MATCHED, RUNTIME_PROVEN, HARDWARE_PROVEN, EXPERIENCE_PROVEN or evidence-equivalent repo-derived states. UNKNOWN/PARTIAL/CONTRADICTION never imply PASS.
- Make compiler, mwcceppc and objdiff first-class Evidence producers. Exact match is strong build proof; mismatch is also structured evidence with fingerprint, location, distance, candidate context and prior repair history.
- Make Negative Evidence first-class and persist reconstruction search trees: non-compiling candidates, mismatch classes, falsified hypotheses, non-applicable families, discarded branches, distances, diagnoses and remaining frontier. Hard rule: do not retry an equivalent disproven branch under the same dependency state.
- Every solved/matched entity checks for siblings/family opportunity. Family candidate path: detector -> template/candidate generation -> historical replay -> holdout/adversarial benchmark -> certification -> corpus scan -> exceptions only to reasoning.
- Add Reconstruction Obligation Economics: expected cognition/context/compile/runtime/hardware cost, probability of success, unlock count, product relevance, reuse/institutional value and proof criticality. KEOS buys information by Expected Total Verified Cost + Information Gain + downstream unlock rather than task order.
- Close staticâ†”runtime loop with Active Runtime Questions and an Experiment Compiler. Static ambiguity should generate the cheapest discriminating experiment; GEX44/Dolphin returns structured evidence into the same graph.
- Add Dolphin Runtime Evidence Adapter and retain Real Wii as higher authority where required. Never infer Wii PASS from Dolphin PASS.
- Make Behavioral Evidence first-class beside assembly: input traces, state transitions, racket/ball response, timing and observable effects. Build toward causal evidence rather than correlations only.
- Add Semantic ABI Mining / Interface Archaeology: discover and prove boundaries by inputs, outputs, state, ownership, timing, side effects, failure semantics and calling/memory contracts. Proven boundaries may allow internals to remain opaque.
- Add provider-agnostic Context ABI and zero-transcript reconstruction. The institution remains stateful while processors remain replaceable/stateless; Context Compiler emits only mission/state/unknown/evidence/capability/proof/output-contract projections.
- Prefer upstream REA vanilla/pinned initially. CONNECT -> MEASURE -> WRAP -> EXTEND. Fork/overlay only for a demonstrated Wii gap whose lifetime ROI beats upstream maintenance cost.

**Done gate for activation:** same target, same proof and authority as current champion; evidence/context/tool-call/rediscovery cost must improve or a unique capability must be demonstrated. No REA integration is promoted merely because the API exists.

---

## D12 â€” ADCR-Reconstruction â†’ Procedural Intelligence / Self-Compiling Reconstruction Institution

**State:** conceptual design captured; no claim that these layers are connected or production-proven today.

**Why deferred:** this is a second-order learning system. Building it before the evidence/procedure telemetry and benchmark corpus exist would create meta-architecture without measurable payback.

**Activation criterion:** enough reconstruction traces exist to show at least one repeated Work Class where procedure reuse, model-boundary extinction or routing changes can be evaluated champion/challenger against the same proof target.

**Deferred scope (complete):**
- Split durable intelligence into Knowledge Memory (what is known) and Procedural Memory (how to resolve each class of uncertainty cheaply and reliably).
- Add Reconstruction Work Recognition before reasoning. Candidate classes include FUNCTION_MATCH, FUNCTION_FAMILY_DISCOVERY, TYPE_RECOVERY, VTABLE_RECOVERY, HOMOLOGY_RESOLUTION, COMPILER_MISMATCH, SEMANTIC_ROLE_DISCOVERY, RUNTIME_DISCRIMINATION, SOURCE_OWNERSHIP_SEARCH, SEMANTIC_SEAM_DISCOVERY, INTERVENTION_PROOF, HARDWARE_VALIDATION and KNOWLEDGE_CONTRADICTION; final taxonomy must emerge from corpus evidence.
- Build Delegation/Procedure Compiler from Work Phenotype + Evidence + available capabilities + current resource state + proof target. Known work should compile to the minimal procedure, not trigger generic planning.
- Treat ADCR as the how-layer: GSD X retains persistent objective/meta-control; KEOS allocates resources; decomp executes reconstruction capabilities; REA/other oracles observe; Proof Graph establishes why success is believed; CBR propagates maturity.
- Create Reconstruction Procedure Genome recording phenotype, preconditions, evidence signature, applicable capabilities, execution trace, actual reasoning boundaries, proof path, economic profile, failure envelope, transfer scope and outcome.
- Add Procedural Homology so differently named Work Classes can share the same abstract strategy when their causal structure is equivalent.
- Create structured Procedure IR; Markdown is a human view, not authority. Procedures must carry identity/version/owner, applicability, preconditions, execution strategy, verification contract, failure semantics, provenance/confidence, dependencies and supersession.
- Learn conditional policies rather than one global procedure. Example TYPE_RECOVERY may route to global type solver, local solve, cross-title alignment or runtime discrimination depending on fan-out/evidence/oracle cost.
- Add Procedure E-Graph for semantically equivalent paths and Procedure Economics for expected success, tokens/context, compile/runtime/proof cost, repair probability, latency, human attention and future reuse.
- Treat procedures as capital assets with acquisition cost, evidence, usage, success rate, avoided spend, maintenance, scope, confidence, depreciation and supersession. Detect Procedural Debt when repeated manual/LLM workflows should already be mechanized.
- Procedure Mining: cluster repeated tool sequences, evidence patterns, decisions, failures, repairs and proof paths. Compile raw traces into candidate Procedure IR by causal contribution analysis, dead-step removal, deterministic sequence merge, guard/deopt extraction and proof contract.
- Apply compiler-style optimization to procedures: dead procedure code elimination, partial evaluation, JIT, inlining, fusion/fission by semantic locality, batching, singleflight, caching and speculation only when measured to reduce total verified cost.
- Automatic model-boundary compilation: DETERMINISTIC / MODEL_OPTIONAL / MODEL_REQUIRED / HUMAN_AUTHORITY. Mature classes should move MODEL_REQUIRED -> optional -> deterministic.
- Learn Procedure Context Profiles and procedure-specific epoch lifetimes for UCVM/SSM. Working set, not mission age, should determine residency and semantic epoch rotation.
- Give each procedure a proof recipe. Mutate/fuzz procedures with missing/stale/contradictory evidence, unavailable providers, wrong homologues and bad candidates. Correct response is deopt/abstain/escalate, never invented PASS.
- Procedure maturity: OBSERVED -> REPEATABLE -> BENCHMARKED -> TRANSFER_PROVEN -> CERTIFIED -> CONSTITUTIVE, with DEPRECATE/RETIRE as real lifecycle states.
- Store Negative Procedures and invalidation conditions. Known-bad routing patterns must be reusable knowledge, not forgotten anecdotes.
- Build Procedural Causal Graph and Causal Credit Assignment so success credits only the evidence/procedure/capability steps that materially changed outcome, preventing accidental bureaucracy from being promoted.
- Add counterfactual procedure replay, Procedural Regret and learned Procedure Selection Policy. Routing can eventually become rules/statistics/small classifiers/decision tables rather than a giant LLM call.
- Formalize seven learning levels: Task, Procedure, Capability, Meta-Learning, Policy Learning, Capability Portfolio Learning and Architecture Learning. Evidence burden increases with blast radius; architecture changes require cross-campaign proof + rollback.
- Evolutionary Reconstruction: champion/challenger procedures/capabilities/policies via historical replay, live shadow, canary, mutation, holdouts and transfer. Fitness is Pareto-constrained by correctness, proof, false seals, latency, tokens, compute, human attention, reuse and maintainability.
- Preserve niches and Negative Transfer Memory. A PPC/CodeWarrior procedure does not become universal because it won locally.
- Add Procedural Compositionality/Algebra and Procedure Synthesis from proven operations such as SEQUENCE, PARALLEL, RACE, RETRY, FALLBACK, DEOPT, GUARD, CACHE, SINGLEFLIGHT, BATCH, SPECULATE, PROVE and ABSTAIN; synthesized workflows require shadow/replay before use.
- Production pain generates Autonomous Curriculum. GSD X should identify dominant reasoning tax, build the smallest challenger, replay/canary, measure, promote/reject, redrain and measure work disappeared.
- Self-Improvement ROI Gate: expected lifetime saving must exceed CAPEX + maintenance + risk. RECURSIVE mode is triggered by measured repeated reasoning/failure/model-boundary/human-correction/context tax or flat learning curve, not by enthusiasm.
- Prevent recursion runaway: no optimizer-of-optimizer chain without demonstrated downstream lift.
- Constitutive Procedure Baseline becomes part of Reconstruction Birth. Campaigns inherit materialized defaults such as homology-before-novel, proof-of-non-work-before-work, type-dominator-before-leaf, compiler oracle before semantic escalation, runtime discrimination when static ambiguity remains, cheap solvers before frontier, consult negative evidence and prove only affected closure.
- Measure Procedural Birth Advantage and Procedural Cold-Start Cost. New campaigns should increasingly begin with execution already compiled.
- Support procedural rejuvenation mid-campaign with versioned/MVCC policy rollout; workers/results remain attributable to the procedure/capability/context versions that produced them.
- Every Work Unit emits procedural telemetry: chosen route/procedure, alternatives rejected, expected vs actual cost, model boundaries, page faults, proof, deopt and human intervention.
- Add selection telemetry/A-B across corpus. Promotion needs measured lift, not prose claims.
- Redefine delegation: executors can be deterministic solver, cache, compiler, local model, frontier model, Dolphin, Wii or human. Multi-agent count is not an autonomy KPI.
- Parentless procedural execution: typed receipts + state machine advance known work; only semantic faults wake general cognition.
- Semantic interrupts become training examples. Measure Interrupt Extinction Rate and classify repeated interrupts as automation candidates.
- Work Class Closure: once variants/failures/proof/context/procedure/deopt/benchmark are covered, default frontier use is forbidden unless contradiction reopens the class.
- Expand Zero-Frontier Zones and eventually Zero-Procedure Zones where a fully dominated operation becomes a primitive/invariant.
- Automatic abstraction-level selection/root-cause elevation: decide whether a repeated problem belongs at function, family, type, compiler, runtime, procedure, capability or architecture level; stop whack-a-mole.
- Maintain Knowledge + Procedure twin: What Model + How Model evolve independently but cross-inform each other.
- Build a Factory Twin / Counterfactual Factory for replay/simulation of policies, resources, queueing, cost, proof and failure before changing production routing.
- Conceptual markets for Procedure/Capability/Knowledge/Proof selection all share one KEOS/Cognitive Economics objective: Minimum Total Verified Cost under hard proof/correctness constraints.
- UCR-CIF Construction Return must capture facts, capabilities, procedures, procedure failures, routing improvements, context profiles, proof recipes and architecture lessons, not just summaries.
- Hard institutional rule: no procedural experience counts as capital until it changes future execution measurably.
- Extreme transfer tests: fresh agent, fresh institution, provider swap, new title, later new architecture and cross-domain applicability. Known-work performance should not collapse because a particular model process disappeared.
- North Stars: Reconstruction Procedural Deflation; Procedural Novelty Concentration; Interrupt Extinction Rate; Work Class Closure; Knowledge Escape Velocity + Procedural Escape Velocity.
- Constitutional pressure laws: repeated reasoning -> procedure; repeated procedure -> capability; repeated capability composition -> architecture compilation; every improvement must prove future execution lift; ultimate delegation means known work stops requiring general intelligence.

**Done gate for activation:** at least one comparable Work Class demonstrates lower verified cost in generation N+1 with equal-or-better proof and no increase in false seals. No increase in playbook/skill count counts as success by itself.

---

## D13 â€” Universal Modder X as Intervention + Experimental Reality Plane

**State:** Universal Modder audited as a useful donor corpus/runtime concept. Current repo remains external; no decision to install it globally or place `um` in the active WSR critical path.

**Why deferred:** its highest-value contribution is not another reverse-engineering layer but actuation, route selection, experimental reality, safe mutation and real-world verification. This should be built only after ownership boundaries with REA/Proof/KEOS are explicit.

**Activation criterion:** choose one KSR/WSR target where a reversible intervention/experiment can close a real uncertainty or prove a vertical slice faster than static reconstruction alone. Run it as a bounded adapter/canary, not as a global plugin install.

**Deferred scope (complete):**
- Treat Universal Modder X as Intervention & Experimental Reality Plane, complementing REA. REA observes; Intervention Runtime mutates/experiments; Reconstruction Fabric decides; ADCR learns; KEOS allocates; CBR ratchets.
- Build Universal Intervention Runtime: given Desired Behavioral Delta, safely realize the cheapest proven intervention against an executable system through configuration/data/retail interface reuse/adapter/relink/patch/rebuilt subsystem/semantic transplant/runtime replacement/minimal source ownership/residual reconstruction/full source as justified.
- Add Route Compiler + Route Drift Detector. Compare routes using Expected Total Verified Cost, blast radius, source ownership, proof availability, reversibility, latency, reuse and risk. Recompile route when new evidence changes dominance; never continue because of sunk cost.
- Convert Safe Lab into Transactional Intervention: target identity, original state/snapshot, affected artifacts, expected/allowed effects and rollback contract before mutation; mutate -> observe -> prove -> commit/rollback.
- Create an Actuation Plane with adapters such as compiler, relink, patch, runtime adapter, Dolphin input/state, Wii deployment, asset/data and build actuators under one contract. Implement adapters only where the live stack proves the need.
- Make InterventionReceipt a first-class durable object with initial state, target fingerprint, intervention identity/version, route, inputs, allowed effects, mutated artifacts, build/runtime identity, outcome, rollback, proof refs and unexpected deltas.
- Add Allowed Delta Enforcement + Behavioral Differential Testing. Success means changed exactly what was authorized while preserved behavior remains inside contract.
- Add Experiment Runtime receiving Unknown/Hypothesis from Evidence/Uncertainty Graph, performing controlled perturbations and returning structured observations/evidence to the same graph.
- Active Learning Intervention Design chooses the experiment/input that maximizes information gain among competing hypotheses and runs it through the cheapest sufficient oracle.
- Oracle Liveness Certification is mandatory. ORACLE_LIVE / STALE / UNVERIFIED (or repo-derived equivalents) gate proof. Freshness must be shown for screenshots, traces, compiler, objdiff, GEX44, Dolphin, deployment and hardware capture before their output can close obligations.
- Reality Scenario Compiler turns a proof obligation into a minimal reproducible launch/state/input/capture/measurement scenario. Scenarios become reusable fixtures with content-addressed identity.
- Scenario CAS / behavioral baseline reuse allows identical scenarios against retail, reconstructed and multiple KSR/WMOS versions with dependency-aware invalidation.
- Behavioral Corpus Factory generates structured runtime corpus: controller traces, state transitions, motion/racket/ball outcomes, timings, audio/rumble and other observables. Build a Retail Behavioral Genome instead of requiring source understanding first.
- Experience Corpus extends behavior to sensory manifestation: animation, camera, sound, rumble, latency and human/perceived response, feeding Experience Genome and Wii Soul/Experience validation.
- Semantic Transplant Compiler: given source/behavior contract A and Semantic ABI B, normalize, adapt, greybox when useful, integrate into host and prove differential behavior. Especially relevant to WSR/Wii Sports/WMOS motion reuse.
- Build Intervention Genome recording phenotype, desired delta, chosen/rejected routes, changed surface, proof, cost, failures, rollback and reuse. Discover Route/Intervention Families by evidence rather than freezing a taxonomy.
- Intervention JIT maturity: Claude-designed intervention -> Procedure IR -> intervention template -> compiled primitive -> zero-planning known route.
- Real-World Vertical Slice Compiler: every large Goal attempts the smallest intervention proving artifact identity, build, deployment, call path, runtime observation and rollback before deeper archaeology.
- Experimental Escrow reserves budget for rollback, validation, unexpected deltas and real-hardware proof. Mutation may not consume the entire mission budget.
- Mutation Sandbox + Causal Binary Archaeology + Automated Behavior Bisect: reversible changes to constants/branches/state/mappings/interfaces, observe, rollback, update hypotheses and localize minimum causal surface.
- Intervention Coverage distinguishes IMPLEMENTED, OBSERVED, PROVEN, HARDWARE_PROVEN and EXPERIENCE_PROVEN (or evidence-equivalent states). Build existence never equals done.
- Production Reality for interventions requires load, execution, real behavioral effect, restart/recovery behavior, preservation contract, rollback and target-hardware proof where applicable.
- Transform Universal Modder field notes/case studies from prose into external specimens: facts, failure patterns, Procedure IR candidates, scenario fixtures, route priors and regression/adversarial tests. External material begins as EXTERNAL_OBSERVED and must pass applicability/replay/proof/CBR before baseline promotion.
- Add adversarial Reconstruction SPEC cases inspired by real failures: stale screenshot/oracle, false route assumption, fake-host pass/real-game fail, wrong fidelity metric, wrong version, route drift, retried dead end and unverified community claim.
- Keep Universal Modder external initially. Do not install globally or make `um` critical-path infrastructure unless a measured adapter capability beats the incumbent.
- Unified loop target: KSR Intent -> Causal Change Graph -> REA Evidence/Unknowns -> candidate seams -> Route Compiler -> transactional intervention/experiment -> REA+Dolphin observations -> Proof Graph -> Allowed Delta verification -> Wii/Experience reality -> InterventionReceipt -> Procedure/Intervention Genome -> ADCR learning -> CBR promotion -> next feature starts cheaper.

**Done gate for activation:** one real bounded intervention closes a product/reconstruction uncertainty faster or more safely than the champion route while preserving truth/proof/rollback. Otherwise keep Universal Modder as donor corpus only.

---

## D14 â€” Unified Reconstruction compounding program: sequencing and non-duplication guard

**State:** D11â€“D13 are intentionally deferred as one coherent program, not three independent mega-systems.

**Why deferred:** implementing all concepts simultaneously would violate the same economics they are intended to enforce.

**Activation criterion:** activate by evidence/ROI, one vertical slice at a time.

**Required sequencing:**
1. Reality Scan current Reconstruction owners/call chains first. Reuse/merge/connect before creating.
2. Prove REA/Wii Evidence canary and projection economics before deep Evidence Fabric work.
3. Instrument current reconstruction traces sufficiently to measure Work Classes, model boundaries, repeated procedures, proof and cost.
4. Use that telemetry to activate the smallest ADCR Procedure Compiler canary on one repeated Work Class.
5. Use one real KSR/WSR uncertainty to prove Intervention/Experiment Runtime value.
6. Only promote winning capabilities through CBR after replay/canary/transfer evidence.
7. Expand only where marginal verified cost falls; freeze any layer whose maintenance/meta-cost exceeds demonstrated lifetime saving.

**Constitutional ownership:** REA = observation/evidence sensor; Reconstruction IR/Knowledge/Proof Graph = durable epistemic state; Universal Modder X = actuation/experimental reality; ADCR = procedural learning/how-layer; Cognitive Economics + KEOS = resource and route allocation; GSD X = persistent objective/meta-control; decomp = reconstruction capability execution; CBR/UCR-CIF = maturity/inheritance/ratchet.

**Global done criterion:** the program succeeds only if future comparable reconstruction work is measurably cheaper, faster or safer at equal-or-better proof. Architectural sophistication, component count or documentation volume are not success metrics.

---

# Added 2026-10-10 â€” KME Recon, Visual Reconstruction, Time-to-Ready and Derived Development

## D15 â€” KME Recon as Software Reality / Construction Reality Laboratory

**State:** design expanded from the KME/KSR optimization corpus. KME is treated as the digital-heavy reference workload for Reasoning Locality, Proof Locality, Invalidation Locality, source-navigation economics and repeated software construction. No claim that the full model below exists in production.

**Why deferred:** KME already has active optimization/reconstruction work and a measured cost baseline. Building a parallel "KME OS" would violate current ownership and compounding doctrine. The ideas below should be activated only as thin extensions/adapters to the existing universal runtime owners when a KME canary demonstrates a specific economic or quality win.

**Activation criterion:** choose one bounded KME Work Class with a measured old-path baseline, such as a repeated arena/map/generator/registry/lifecycle change. Before implementation, compile its semantic closure, current owner, mutation surface, proof closure and expected model boundaries. Promote only mechanisms that beat the champion on verified cost, reasoning radius, source-read burden and proof locality.

**Deferred scope (complete):**
- Position KME Recon as a Software Reality Compiler rather than a repo-reading workflow. Source remains authority; the default working surface becomes a typed Software Reality Model queried by symbol/owner/contract/state/proof rather than by whole-file archaeology.
- Build a KME Semantic Genome spanning symbols, types, registries, generators, state machines, events, ownership, configuration, serialization, runtime bindings, tests, proofs, failures, change families, effects and authority.
- Create Feature Genome and Registry Genome views. Registry semantics should capture producer -> registry -> consumer -> lifecycle -> proof, plus schema, writers, readers, initialization phase, invalidators, required invariants and known failure modes.
- Add Semantic Dominator / Registry Dominator analysis: identify upstream constraints whose resolution unlocks many downstream features rather than fixing leaves individually.
- Reconstruct Effective State Machines from AST/call graph/tests/logs/runtime traces/config. Distinguish legal, guarded, contradictory, unreachable and unobserved transitions. Lifecycle grammar/families should emerge from corpus evidence rather than be hard-coded prematurely.
- Strengthen the Construction Compiler: Desired Semantic Delta + Current Software Reality -> affected objects, known transformations, unknowns, mutation closure, proof closure, rollback and deopt conditions. Planning prose is not an execution authority.
- Discover Change Families such as arena/map/generator/registry/state/serialization/runtime-provider mutations from evidence. Mature families progress from manual -> procedure -> template -> certified transformation -> compiler primitive.
- Build a Structural Transform Library only after preconditions, negative cases, proof and rollback are established. Known transformation fast paths must deopt on novelty or violated assumptions.
- Replace source navigation with Semantic Source Queries: materialize only the definition, relevant callers, owners, invariants, registry/state relationships and tests needed by the active obligation.
- Keep Source-as-Authority / Model-as-Projection. Raw source is reread only for changed hash, missing derivation, contradiction, audit or deopt. Stable derivations are reused.
- Add source CAS / derived-state CAS: same source identity + parser/version -> same semantic derivations. Avoid reparse/reread/re-interpretation across workers.
- Build Commit -> Semantic Delta compilation. Each commit can derive changed symbols/contracts/registries/state transitions/tests/proof requirements and invalidated decisions.
- Add a Semantic Git layer: Git reports file deltas; the semantic layer reports contract/state/owner/proof impact. Add semantic blame and semantic time travel to recover why a contract exists, which decision introduced it, what proof certified it and what state existed before a migration without transcript archaeology.
- Counterfactual Change Planner: before mutating source, estimate affected feature/proof/owner/runtime closure for candidate changes and prune dominated routes.
- Build a Change E-Graph: configuration, reuse, adapter, new code, certified transform, no-work certificate and other routes can satisfy the same semantic postcondition; Cognitive Economics selects the non-dominated route with minimum Expected Total Verified Cost and risk.
- Dead Change Elimination / semantic partial evaluation: prove already-satisfied, implied, non-applicable and unreachable obligations before planning new work.
- Proof-of-Non-Change and preservation contracts become first-class: prove both intended delta and protected invariants.
- Add Change Blast Radius Budget and Cognitive Blast Radius. Unexpectedly large affected semantic closures or reasoning surfaces are architectural signals and can stop a mutation before waste compounds.
- Add Reconstruction Radius / Causal Cone Compiler for bugs: failure -> candidate causal cone -> cheapest discriminating probe -> narrowed reconstruction slice. Avoid whole-project comprehension.
- Failure Causal Fingerprints must contain causal discriminators such as last valid transition, first invalid transition, registry/config/runtime owner state and changed dependency class; never cache symptom -> fix as if causal identity were known.
- Failure Motif Compiler: first occurrence may require frontier diagnosis; recurrence should move toward structured diagnosis, compiled probe, test/guard, and eventually architectural impossibility where justified.
- Error -> Immunity: expensive failures should attempt to crystallize as typed invariant, detector, test, compiler check, migration rule, transaction guard or failure fast path.
- Runtime Spec Mining compares declared architecture with observed event/state/runtime behavior. Differences create Architecture Drift contradictions rather than silently stale docs.
- Registry Drift Detector and runtime-contract extraction should expose inputs, outputs, state transitions, owned effects, reload/error semantics and compatibility where justified.
- Contract Coverage and Proof Graph should measure which contracts are actually evidenced, not only line/test coverage.
- Predictive Proof Compiler learns which proofs normally catch regressions for each change family while mandatory invariants remain hard constraints.
- Proof Debt becomes visible when tiny changes require broad/full-suite revalidation because proof locality is missing.
- Build a Test Semantic Index: map tests to invariants/contracts/failure classes/semantic objects instead of relying on grep by name.
- Test Value Attribution may identify proof redundancy or blind spots, but quality/correctness constraints dominate token savings.
- Construction Transactions: once semantic decision is made, mutation -> format/lint -> affected tests -> evidence -> gate -> commit should be deterministic unless a semantic fault occurs.
- Transaction Templates for mature change families carry preconditions, effects, rollback, proof and failure semantics.
- Counterexample-Guided Construction: failed proof yields a minimal counterexample/refinement for the affected Work Unit, not a global replan.
- Use cheap software Mutation Sandboxes/worktrees for reversible causal experiments, candidate variants and speculative construction before high-cost review.
- Enable bounded speculative search only where expected value exceeds coordination cost. Survivors, not every branch, reach model/review boundaries.
- Semantic MVCC and semantic conflict detection: workers operate on state version N and commit only if semantic dependencies still hold. Detect conflicts even when Git files differ and permit safe coexistence when file overlap is semantically independent.
- Ownership Solver: before mutating a high-impact state/registry/serialization/runtime/proof surface, resolve actual owner and authority. Ownership Centrality increases proof and change caution for high-fanout owners.
- Architecture Refactoring by Cognitive OPEX: repeated high-context/high-call/high-repair subsystems become refactoring candidates because they impose future AI maintenance cost.
- AI-Operability becomes a measurable NFR: owner discoverability, contract explicitness, state queryability, mutation locality, proof locality, failure observability, incremental invalidation and cold-start correctness.
- Architecture documentation becomes a generated/reconstructible view of source/traces/tests, not a parallel authority.
- Build an Epistemic Software Twin: current source identity, contracts, states, owners, failures, proof freshness, unknowns and allowed transformations. Models reason over the twin and page raw repo evidence only under need.
- Semantic time travel and semantic regression analysis should use versioned state/proof/decision objects, not transcript search.
- Treat Reconstruction as Incremental Compilation: source delta -> invalidate affected semantic objects -> recompute derived objects -> invalidate affected proof -> compile next Work Units.
- Make-style cognition: unchanged dependencies mean no re-read, no re-reason, no re-proof.
- Build Semantic Build Cache for facts/contracts/decisions/transforms/proofs/test mappings keyed by dependency/version/applicability.
- Distinguish provider prompt-cache hits from institutional semantic hits. The stronger hit eliminates the model boundary entirely.
- Predict change shape before execution and compare predicted vs actual affected objects/proofs/risk/context to train Construction Compiler profiles.
- Measure Construction Regret: actual verified cost minus best known ex-post route for the same semantic postcondition.
- Work-Class/Change-Family Closure requires detector, preconditions, transform, negative cases, proof, rollback, context profile and deopt. Mature zones default to zero frontier.
- Pursue Zero-LLM Construction Zones and later Zero-Raw-Read Zones for dominated change families.
- Maintain a Reconstruction Frontier Map by maturity: known/compiled, known-family exceptions, structurally-known/transform-unknown, novel architecture. Frontier cognition should concentrate on truly novel areas.
- Novelty Concentration, not repo size, should drive model budget.
- Benchmark elasticities: registry-count, project-age, state-space, proof-estate and ownership-estate growth should not proportionally increase local Work Unit cognition.
- Create KME Reconstruction Gym from historical incidents and seeded mutants: registry/generator lifecycle, serialization mismatch, stale verification, runtime/config drift, concurrency and ownership ambiguity.
- Include cognitive/epistemic mutants too: missing critical semantic page, stale contract, wrong owner, hidden proof, misleading docs. Correct response is page/deopt/abstain, never hallucinated action.
- Source Evidence Fabric: every derived architecture fact carries source identity, parser/version, symbol refs, runtime corroboration where applicable, confidence and invalidators.
- Cross-version reconstruction should diff semantic state rather than reread entire releases. Cross-plugin/mode homology should identify reusable Feature/Change Families.
- Construction Compiler + ADCR: learn which construction procedure minimizes total verified cost for each Work Phenotype.
- Construction Procedure Genome records phenotype, preconditions, source slice, transform, proof, repairs, cost and failure envelope; procedural homology discovers shared construction skeletons.
- Construction JIT maturity: Claude change -> procedure -> template -> transformer -> compiler pass -> architectural primitive.
- Reuse Universal Modder X's Transactional Intervention contract for software-only changes: isolated state -> mutate -> test/runtime -> proof -> commit/rollback -> InterventionReceipt.
- Use REA only where binary/runtime reality adds information not available from authoritative source; no ceremonial binary RE.
- Every expensive KME incident returns project/domain/universal candidates through CBR, with cross-domain falsification before broad promotion.
- Add a fifth KME compiler above the existing Reality/Decision/Construction/Proof model: Reconstruction Compiler decides the minimum architecture slice that must actually be understood before action and may emit a No-Reconstruction Certificate when interfaces already suffice.
- Semantic-interface-first and opaque-island policy: reconstruct internals only when the desired change/proof cannot be achieved through a proven interface.
- Architecture Understanding Budget and Source-Read Budget limit curiosity-driven archaeology; growth requires causal justification.
- Metrics: Query-to-Read Ratio, Derived-State Hit Rate, Reconstruction Cache-Miss Reason, Architecture Read Amplification, Semantic Compression Ratio, Change/Failure/Proof Learning Curves, Fresh-Worker Time-to-First-Valid-Action.
- North Stars:
  - Repository Size Must Not Determine Reasoning Size.
  - Known Software Change Must Converge Toward Zero Raw Reads and Zero General Cognition.
  - Every Expensive Reconstruction Must Either Eliminate Future Reconstruction or Prove Why It Cannot.
  - Larger/more mature KME should make mastered changes cheaper, not more expensive.

**Done gate for activation:** one repeated KME change family is executed from cold birth with materially smaller raw-source read volume, reasoning closure, model-boundary count and proof closure than the current champion, while equal-or-better Production Reality and correctness are preserved.

---

## D16 â€” Visual Reconstruction Fabric / Image-to-System Reconstruction

**State:** conceptual extension of typed VisualEvidence, Experience Genome and Reconstruction/Intervention loops. Not implemented as an authoritative visual spec generator.

**Why deferred:** image/video evidence is partial and ambiguous. It becomes dangerous if treated as an exact specification or if visual similarity is allowed to substitute for behavioral/runtime proof. The layer should only be activated with explicit uncertainty, provenance and differential validation.

**Activation criterion:** choose one bounded KSR UI/scene or KME map/scene where known reference images/video and a candidate implementation exist. Demonstrate that structured visual constraints plus a differential oracle reduce implementation iterations without creating false certainty.

**Deferred scope (complete):**
- Treat image/video as partial observations of a hidden system, not as specifications. Every inferred property is typed as OBSERVED, ESTIMATED/CONSTRAINED, AMBIGUOUS or UNKNOWN with provenance/confidence.
- Ingest reference media into Visual Evidence Objects containing hash, resolution/aspect/crop, provenance, game/build/platform/state when known, camera hypothesis, regions, confidence and unknowns.
- Bind produced screenshots/video to exact build/config/assets/deployment/runtime/hardware identity. Unbound visual evidence cannot close Production Proof.
- Image -> Visual Scene Graph: derive components, hierarchy, bounds, layer/depth, alignment, anchors, visibility, occlusion, material/texture hypotheses and interaction state.
- Create Visual UI IR with primitives such as container/grid/card/icon/text/cursor/focus/mask/background/overlay/page indicator and typed relations such as aligned-with, anchored-to, inside, occludes, repeats-pattern, focused-by and transitions-to.
- Infer layout laws and constraints rather than copying absolute coordinates. Resolution-independent relationships are preferred when supported by evidence.
- Build a Visual Constraint Solver for repeated geometry, grids, spacing, anchor relationships, camera/layout parameters and other deterministic constraints.
- Convert repeated visual observations into semantic invariants and reuse them without rereading raw screenshots.
- Mine a Visual Grammar / Wii Visual Grammar from high-quality reference states: composition, hierarchy, density, focus affordances, page indicators, timing, depth, color/contrast relationships and other repeated laws. Grammar is evidence-backed and scoped, not style folklore.
- Maintain a Visual Genome for screens/scenes/features: layout topology, primitives, ratios, typography, palette relations, depth, state variants, animation families, interaction cues, camera, lighting and environmental mood.
- Cross-Screenshot Homology classifies SAME_COMPONENT, MOVED, RESIZED, STATE_CHANGED, ASSET_CHANGED, VISIBILITY_CHANGED, LIGHTING_ONLY, CAMERA_ONLY or repo-derived equivalents.
- Differential visual dossiers should extract the smallest state delta between normal/hover/confirmation/transition states.
- Image sequences/video -> Interaction State Machine: infer states, transition timing, easing, z-order changes, pointer movement, visual feedback and correlated audio/haptic events.
- Build Visual Motion Genome for recurrent animation families such as focus growth, hover glow, panel transitions, confirmation pulses and cursor settle.
- 3D visual reconstruction uses horizon/vanishing points, approximate camera pose/FOV, relative scale, occlusion/depth order, lighting/shadow constraints and surface hypotheses while preserving unknown geometry as unknown.
- Multi-view/video observations reduce ambiguity. Never hallucinate unseen geometry; maintain candidate hypotheses.
- Active Visual Reconstruction / Next-Best-View Compiler: when hypotheses remain, request or acquire the image/angle/frame/resolution/state with greatest expected information gain.
- Visual Causal Probing combines Mutation Sandbox with visual evidence: perturb candidate layout/camera/material/state parameters, render, compare, rollback and update hypotheses.
- Build Visual <-> Software Binding Graph: link visual nodes to candidate assets/materials/widgets/source/runtime draw owners using identity, dimensions, usage, instrumentation and graph evidence.
- Where instrumentation supports it, expose visual xrefs from rendered region/component -> render object -> asset/material/state -> source owner.
- Render provenance instrumentation can emit component IDs, asset IDs, transforms, state and z-order to make visual diagnosis causal rather than archaeological.
- Visual Differential Oracle compares by semantic layers: geometry, structure, style/material, typography, state, lighting, camera and temporal behavior, not only pixel MSE.
- Weight perceptual differences by semantic salience; thousands of background pixels must not hide a critical 2 px interaction alignment error.
- Keep human Experience Oracle for qualities that metrics cannot close: Wii soul, warmth, calm, delight, social readability. Objective visual metrics are supporting evidence, not replacements.
- Visual Fidelity Ladder distinguishes layout, structure, asset, state, motion, camera, render, hardware-visual and experience acceptance. A visually close image does not prove interaction parity.
- For KSR Page 2 and similar UI, reconstruct a reusable Visual/Interaction Contract and family rather than one screenshot.
- Mature KSR menu families can become deterministic development primitives with canonical grammar, state-machine behavior, content slots and affected proof.
- For KME maps/scenes, image -> spatial constraints may infer regions, landmarks, terrain/path relationships, visual hierarchy and candidate generator parameters.
- Multi-image/dataset analysis can infer latent generation grammar: recurring motifs, spacing distributions, connectivity, region hierarchy, spawn/landmark placement and symmetry/asymmetry.
- Build a Visual Family Solver across map/screen specimens, then correlate visual clusters with source/generator parameters.
- Visual Regression Compiler selects only affected visual states to recapture based on semantic dependency changes.
- Visual Proof Cache and Visual Invalidation Radius retain valid visual proofs until relevant layout/asset/camera/shader/state dependencies change.
- Image Evidence CAS deduplicates unchanged visual evidence and derived observations.
- Region-level visual paging: model only the relevant crop + surrounding context + scene metadata where full frame is unnecessary.
- Visual ContextImage and Visual Dead Rent apply the same Cognitive Economy principles to images/video; do not drag irrelevant visual assets across model boundaries.
- Visual Evidence Compiler maps a visual claim + available evidence + assurance level to the minimum missing observation.
- Synthetic Visual Evidence can use debug/wireframe/depth/hitbox/anchor/component-ID views for diagnosis but cannot silently replace Production Visual Evidence.
- Visual Instrumentation Mode should expose bounds, anchors, state, z-order, ownership and IDs where product architecture permits.
- Visual Semantic Bisect / temporal bisect aligns retail/reference and candidate sequences to identify first semantic divergence in component/state/timing rather than vague "feels off" diagnosis.
- Audio-visual-rumble alignment yields a Multimodal Experience Timeline; reconstruction can include sensory timing, not only frame appearance.
- Maintain Visual Confidence Map per region/property and spend additional acquisition only where uncertainty is decision-relevant.
- Value of Visual Information gate: do not request/acquire another visual reference if it cannot change an implementation/proof decision.
- ADCR learns a Visual Reconstruction Procedure Genome: best sequence of scene graph, layout solver, asset binding, runtime instrumentation, diff and proof per Work Phenotype.
- End-state: reference media -> Visual Evidence -> constraints/graphs -> unknowns -> minimal missing views -> software/assets/runtime bindings -> Construction Compiler -> candidate render -> semantic visual diff -> affected repair -> hardware/experience proof -> reusable Visual/Feature Family.
- Constitutional law: AN IMAGE IS NOT A SPECIFICATION. IT IS A PARTIAL OBSERVATION FROM WHICH THE MINIMUM SUFFICIENT SPECIFICATION MUST BE RECONSTRUCTED.
- Stronger endpoint for KME: image-to-reconstruction may become image-to-system-reconstruction by inferring a generator/grammar that can produce an entire family of high-quality outputs, not only one copied artifact.

**Done gate for activation:** a visual reconstruction canary reaches equal-or-better functional/visual proof with fewer manual iterations and no unsupported certainty; missing/unseen properties remain explicitly unknown or are resolved by new evidence.

---

## D17 â€” Universal Time-to-Ready Compression / Readiness Compiler

**State:** conceptual extension over Mission Compiler, Cognitive Economy, Readiness/Production Reality, hardware batching and cold-birth work. No separate Ready OS should be created.

**Why deferred:** Time-to-Ready is cross-cutting. Implementing a broad scheduler before measuring actual blockers could create another control layer. Activate only by integrating readiness semantics into existing universal owners and by targeting dominant measured blockers.

**Activation criterion:** instrument one KME, one reconstruction and one KSR/game workload to measure time from intent to first valid action / first observable / first discriminating evidence. Use the profiler to identify the dominant readiness blocker and prove that one minimal intervention shortens the critical path without weakening proof.

**Deferred scope (complete):**
- Define formal readiness states such as INTENT_READY, REALITY_READY, KNOWLEDGE_READY, ENVIRONMENT_READY, CONSTRUCTION_READY, EXPERIMENT_READY, PROOF_READY, DEPLOYMENT_READY, HARDWARE_READY, OWNER_READY, PRODUCTION_READY and ACTION_READY, allowing repo-derived refinement.
- Every Work Unit has a Readiness Contract: required facts, tools, environment, assets, authority, proof path, external resources, hardware/human interaction and downstream outputs.
- Add Readiness Graph alongside Execution/Epistemic/Proof graphs. Readiness expresses prerequisites preventing productive action.
- Add Readiness Dominator analysis: prioritize blockers whose resolution unlocks many downstream Work Units. Use Unlock Multiplier = downstream work made ready / cost.
- Compute Ready Critical Path and target earliest first useful reality interaction, not just earliest planner output.
- Metrics: Time-to-First-Valid-Action, Time-to-First-Observable, Time-to-First-Discriminating-Evidence, Intent-to-Proven-Ready and Intent-to-First-Proven-Delta.
- Ready-first planning: ask what preparation makes the most valuable work ready earliest, rather than simply "what task is first".
- Preflight Compiler deterministically checks identity/version, environment, dependencies, tool availability, build health, tests, disk/RAM, remote resources, hardware availability, indexes, artifacts and known blockers before expensive cognition.
- Fail-fast readiness: unknown prerequisites are planning defects. Missing toolchain/authority/hardware/data should be discovered before a large mission boundary.
- Ready Snapshot and Golden Environments for recurrent KME, Reconstruction, Dolphin and Wii workflows. Environment state is versioned, reproducible and invalidated by dependency changes.
- Environment CAS / readiness cache: reuse proof that a toolchain/environment/precondition is ready while its dependency envelope remains valid.
- Readiness freshness is dependency-based, not session/time based unless reality inherently drifts.
- Prewarming and pipeline overlap: while upstream reasoning/implementation runs, prepare likely build/test/proof/deployment/evidence prerequisites that are safe and high-VoI.
- Separate concurrent lanes for reasoning, build, evidence, proof and deployment where dependencies/effect isolation permit.
- Next-step prediction and Readiness Prefetch use ADCR profiles to prepare likely fixtures/indexes/proofs outside model context without speculative irreversible mutation.
- Readiness TLB: mature Work Classes know common prerequisite object IDs/projections and validate fingerprints instead of rediscovering setup.
- Ready Packets: expensive model workers spawn only after deterministic prerequisites, semantic state, source/evidence projection, environment, tools, sandbox, proof and budgets are prepared.
- Hard law: expensive workers should not prepare themselves when preparation can be deterministic or done in advance.
- Readiness Admission Gate rejects a frontier spawn if unresolved deterministic prerequisites remain.
- Agent warm-up tax should trend toward zero; "missing prerequisite after spawn" becomes telemetry for Readiness Compiler improvement.
- Ready once, consume many: common architecture facts/builds/proof maps/reference states are shared by semantic identity rather than copied into each worker.
- Shared Readiness Services may expose Symbol Index, Proof Map, Build, Asset, Scenario/Reference and Deployment capabilities under universal ownership.
- One Build -> many consumers; do not rebuild identical artifacts separately for tests, runtime, visual capture or experiments.
- One Boot / one expensive external action -> maximum compatible evidence/proof/readiness via safe evidence multiplexing.
- Human/Hardware Critical Path and Owner Batch Compiler prepare all compatible Owner/hardware-only actions before scarce availability windows.
- Authority Readiness is explicit from the start; late discovery that Owner permission is required is a planning defect.
- Asset Readiness for games includes textures/models/animations/audio/collision/fonts/references and should run in parallel with code reconstruction where independent.
- Image-to-Reconstruction readiness: ingest references, scene/constraint graph, missing-view questions, state alignment and asset candidates before implementation begins.
- Reconstruction dual lane: Code/Behavior lane and Experience/Visual/Audio/Input lane advance in parallel and join at integration proof.
- Binary Reconstruction readiness performs AOT cheap corpus processing: hashes/sections/symbol seeds/signatures/family candidates/compiler patterns/type clues/strings/imports/homology before function-level hot work.
- AOT + JIT Reconstruction: precompute cheap global knowledge once; strong reasoning occurs only on product-critical or novel hot closures.
- Product-critical prefetch and semantic-closure forecast stage likely homologues/types/compiler families before downstream consumers discover them.
- Ready-by-family and Ready-by-homology: certified family/homologue immediately links procedure, proof and context profiles.
- Unknown staging: frontier workers receive hypotheses, available oracles, costs and expected discrimination rather than naked "investigate".
- Hypothesis-ready packets minimize model warm-up and maximize immediate causal reasoning.
- Proof-first readiness: if success cannot be observed/proven, a Goal is not Construction Ready. Build observability/proof first.
- Debug readiness requires reproducible failure, artifact identity, expected invariant, sufficient observability and rollback.
- Reproduction Compiler turns manual bug reproduction into reusable fixtures.
- Distinguish Ready-to-Code and Ready-to-Prove. Work can be construction-ready but proof-blocked; do not let implementation consume proof capacity.
- Proof Preparation / Proof Escrow: prepare fixtures, baseline and proof plan before implementation finishes.
- Capture baselines before changing systems when later comparison may be necessary.
- A/A readiness precedes A/B when the environment/path has meaningful nondeterminism.
- Make readiness monotonic where possible: unrelated changes do not reset ready states.
- Readiness Invalidation Radius measures how many ready facts/fixtures become stale after a change; broad invalidation signals coupling.
- Readiness Debt = implemented inventory that cannot yet be tested/deployed/observed/proven/released.
- Control WIP to reduce cycle time; prefer closing shared readiness chains over opening many leaves blocked by the same prerequisite.
- Explicit queue states: READY, RUNNING, WAITING_REALITY, WAITING_AUTHORITY, WAITING_BUILD, WAITING_PROOF, BLOCKED_DEPENDENCY, DONE or repo-derived equivalents. "In progress" alone is insufficient.
- Waiting consumes zero model cognition. Events such as BUILD_READY / INDEX_READY / EVIDENCE_READY / HARDWARE_AVAILABLE / OWNER_DECISION_RECEIVED wake exact consumers.
- Build a Time-to-Ready profiler and Readiness Flamegraph: dependency discovery, setup, build, human waiting, archaeology, proof setup, novelty and other components.
- Readiness Roofline classes: KNOWLEDGE_BOUND, ENVIRONMENT_BOUND, BUILD_BOUND, HARDWARE_BOUND, AUTHORITY_BOUND, OBSERVABILITY_BOUND, PROOF_BOUND, NOVELTY_BOUND.
- Critical-path Amdahl: after each optimization, reprofile and attack the next dominant readiness bottleneck.
- Readiness Resource Vector includes tokens, wall time, compute, network, hardware, human attention, money, risk and proof.
- Time-to-Ready Superoptimizer chooses equivalent routes by Expected Time to Verified Ready State, not merely coding time or token cost.
- Fastest implementation may be dominated by a slower initial analysis that avoids long debugging/repair loops.
- ADCR stores historical TTR profiles by Work Class; future planning learns empirical setup/build/proof/repair/human-wait distributions.
- Readiness Regret = actual TTR minus best known ex-post route; repeated high regret becomes a Procedure/Capability candidate.
- Readiness learning curve: occurrence 1 expensive -> recurrence progressively cheaper -> mature family immediate or near-immediate.
- Zero-Setup, Zero-Discovery, Zero-Planning, Zero-Wait and Zero-Proof-Setup zones are maturity endpoints where economics justify them.
- Continuous Ready State for high-frequency infrastructure only if warm-maintenance cost < recurring cold-start cost; otherwise Just-in-Time / Just-ahead-of-time readiness.
- Safe speculative readiness may precompute indexes/fixtures/assets/reference extraction without irreversible effects.
- Ready-path common-subexpression elimination and Goal-level singleflight coalesce shared build/tool/index prerequisite work.
- Estate-wide Readiness Graph lets KEOS prioritize one common capability that unlocks multiple goals/projects.
- Capability Demand x Readiness Impact is a stronger platform-investment signal than architecture enthusiasm.
- Readiness Bottleneck Mining detects recurring setup/tool/owner/baseline/fixture waits and proposes shared machinery.
- Constitutional pressure law: repeated blocker -> readiness capability.
- Experience/Game-Feel Ready Packs, Reconstruction Ready Packs and KME Ready Packs precompile domain-specific prerequisites under the same universal readiness semantics.
- Fresh-worker Ready Cold-Start Score measures time/tokens/wrong actions/page faults/manual asks until first correct useful action.
- Ready-state portability requires snapshots/manifests/CAS so a worker/machine/GEX44 can restore productive state without tribal laptop/session context.
- Disaster Recovery Readiness is also Time-to-Ready: measure productive recovery after machine/process/session loss.
- Core laws:
  - NO EXPENSIVE INTELLIGENCE SHOULD BE SPENT PREPARING CONDITIONS THAT CAN BE PREPARED DETERMINISTICALLY OR IN ADVANCE.
  - THE BEST OPTIMIZATION IS NOT MAKING WORK FASTER; IT IS MAKING THE NEXT CORRECT ACTION READY EARLIER.
  - AS CPP LEARNS, INTENT-TO-PROVEN-READY SHOULD APPROACH THE IRREDUCIBLE LATENCY OF ACQUIRING GENUINELY NEW REALITY.

**Done gate for activation:** at least one reference workload reaches first valid/proven action materially sooner because deterministic readiness preparation/blocker-dominator elimination moved work off the critical path, with no increase in wrong first actions, stale evidence or proof debt.

---

## D18 â€” Universal Derived Development Fabric: image-, dataset-, reconstruction-, idea- and expectation-driven development

**State:** conceptual generative layer built on Feature IR, Reconstruction/Construction/Proof/Readiness and CBR/ADCR. No separate per-source runtime should be created.

**Why deferred:** these modules can become a speculative design cathedral if activated before Feature Genome, evidence provenance, quality/proof semantics and reusable families are measurable. They must compile into the same universal Feature IR and reuse existing owners.

**Activation criterion:** select one KME map/feature or KSR sport/UI where at least two input modes (for example reconstructed feature + image reference, or dataset + idea/expectation) can be compiled into a Feature IR and shown to reduce Time-to-Ready or raise measurable quality without copying unrelated implementation.

**Core architecture:**
- Inputs may include Image, Video, Dataset, Reconstructed Feature/Map/System, Behavior Trace, Human Demonstration, Idea, Expectation, Failure, Preference and Outcome.
- Source-specific frontends compile into one Canonical Feature IR; there are not five parallel development OSes.
- Canonical Feature IR should include Intent, desired user/emotional outcome, Expectations, Interaction Contract, Behavioral Contract, Visual Contract, Audio/Haptic Contract, Spatial Contract, System Interfaces, State Machine, Invariants, Failure Semantics, Performance Envelope, Quality Vector, Reference Evidence, Ancestry, Allowed Innovation, Unknowns, Construction Obligations and Proof Obligations.
- Development Source Compilers include Visual/Image Compiler, Dataset Pattern Compiler, Reconstruction/Feature-Derivation Compiler, Map Grammar Compiler, Behavior/Demonstration Compiler, Idea Compiler and Expectation Compiler.
- All source claims retain provenance and authority. Desired/expected/inferred/observed/proven are never silently conflated.

**Image-Derived Development:**
- Derive design laws, visual grammar, composition, interaction states, timing, camera and constraints from image/video evidence rather than only copying pixels.
- Use Visual Reconstruction Fabric outputs as donors to new Feature IR. A reference can teach hierarchy/spacing/focus/depth/warmth without forcing the same surface design.
- Image-derived development may create wholly new interfaces/maps/features that preserve proven visual/interaction laws while changing content and identity.

**Dataset-Derived Development:**
- Datasets become generative knowledge sources, not retrieval-only corpora.
- Pipeline: dataset -> observations -> clusters/families -> invariants/distributions -> candidate causal correlates -> failure boundaries/outliers -> quality frontier -> design laws -> construction heuristics -> capability candidates.
- Avoid "average-product" collapse. Discover champion clusters/Pareto frontiers and maintain contextual applicability.
- Infer Latent Generator IR where enough outputs exist: map grammar, terrain/route/landmark placement, UI layout grammar, gameplay timing/difficulty, behavior distributions or other generator families.
- A repeated dataset-derived pattern may mature OBSERVATION -> HYPOTHESIS -> CROSS-VALIDATED PATTERN -> DESIGN LAW -> CONSTRUCTION HEURISTIC -> CERTIFIED TRANSFORMATION -> COMPILER PRIMITIVE.
- Dataset-derived maps can mine connectivity, distances, encounter frequency, spawn safety, sightlines, density and travel-time distributions and correlate them with quality/player behavior.

**Reconstruction-Derived Development (RDD):**
- Every reconstructed feature should become potential generative capital: mechanism/contract/interaction/timing/visual/audio/haptic/spatial/experience/proof/failure/procedure knowledge.
- Reconstruction should "pay twice": reproduce/understand the original target and return reusable development capital for future features.
- Create Feature Genome plus specialized Mechanism Genome, Experience Genome, Visual Genome, Interaction Genome, Quality Genome, Failure Genome and Proof Genome where evidence justifies them.
- Feature Homology discovers abstract reusable families even when surface implementations differ.
- Mechanism decomposition splits sensing/intent/gesture/mapping/assist/physics/feedback or equivalent domain layers so features can be recombined at meaningful seams.
- Reconstructed quality becomes a floor: new derived features cannot silently regress must-preserve dimensions.
- Parity-first, superiority-second: first close Reference Quality; only then claim improvement on explicit dimensions.
- "Superior" means a Pareto improvement or explicit tradeoff across defined dimensions plus human acceptance where subjective quality matters; complexity/feature count is not superiority.
- Quality Vector may include responsiveness, clarity, precision, accessibility, physical expressiveness, visual fidelity, feedback richness, stability, learnability, sociality, emotional warmth or domain-specific dimensions.
- Quality Dominance: candidate dominates a reference only if all must-preserve properties are equal/better and at least one allowed target dimension improves without violating compatibility/soul constraints.
- Add Quality Regression Firewall so new derived features cannot repeat known degraded latency, noise, frustration, lost warmth or other certified anti-patterns.

**Feature/Map families and synthesis:**
- Build Feature Families from homologous reconstructed mechanisms: physical swing, selection feedback, round-start ritual, family co-op, soft celebration, spatial discovery, ambient social presence or evidence-derived equivalents.
- Each family carries detector, applicability, parameters, quality envelope, exemplars, failures, proof and deopt.
- Build Map Genome: topology, landmarks, terrain, routes, spawn logic, resources, verticality, sightlines, rhythm, visual language and generator parameters.
- Cluster Map Families and Map Motifs such as central landmark, ring route, safe spawn pocket, risky shortcut, visual anchor, rejoin point, soft boundary and vertical reward when evidence supports them.
- Map Grammar Compiler takes desired experience and assembles known spatial motifs/families, then exposes only residual novelty.
- Feature Algebra / Recombination Compiler can compose certified mechanisms/families but must run Feature Composition Proof to catch incompatible assumptions in control, timing, camera, UI density, state ownership or feedback.
- Development Linker behaves like a library linker for behavior/quality capabilities: link only applicable families/ABIs and tree-shake unused ones.
- Feature E-Graph represents alternative architectures that satisfy the same Feature IR/Expectation set; Development Superoptimizer chooses non-dominated routes.
- Quality-Constrained Synthesis rejects candidates violating must-preserve expectations/quality/soul/performance/architecture before implementation.
- Maintain Pareto design frontier instead of one scalar "best".

**Quality DNA / reusable quality structures:**
- Extract Quality DNA: verified structural causes/conditions that support clarity, delight, precision, trust, warmth, accessibility or other quality dimensions.
- Reuse verified quality structures, not only code/functions/classes.
- Quality-carrying feature capabilities expose implementation contract + quality evidence + experience evidence + transfer conditions.
- Feature Capability ABI: preconditions, experience goal, functional/control/visual contracts, effects, quality envelope, adaptation points, proof, failure modes and deopt.

**Idea-Driven Development:**
- Idea Compiler transforms a raw idea into desired experience, actors/behaviors, implied systems, constraints, quality expectations, applicable Feature Families, unknowns and true novelty before coding.
- Idea decomposition distinguishes already-known, composable, adaptable, experiment-needed and genuinely novel obligations.
- Idea -> Existing Capability Alignment attempts reuse/extension before creating new systems.
- Idea Novelty Compiler outputs Genuine Novelty Frontier rather than a giant prose plan.
- Intent Genome preserves why the feature exists, who it serves, what moments matter and what must not happen.
- Ideas produce hypotheses rather than dogma; uncertain assumptions can be tested in cheap prototypes.
- Idea portfolio generation produces a small set of semantically distinct architectures, compared by emotional value, quality, reuse, cost, risk and Time-to-Ready.
- Novelty budget can deliberately keep most dimensions inherited while reserving selected dimensions for genuine innovation.

**Expectation-Driven Development:**
- Expectation is first-class even when user cannot specify implementation: "when X, I expect Y" becomes a contract.
- Expectation Compiler maps language to triggers, expected observations, tolerance, importance, authority and proof method.
- Expectation types include functional, behavioral, visual, performance, emotional, quality, compatibility, social, production and domain-specific classes.
- Build Expectation Graph / Acceptance Graph before completion. Feature cannot be certified while material expectations remain unproven or undispositioned.
- Infer candidate implicit expectations from tests/bugs/reference systems/history, but label them INFERRED_EXPECTATION rather than inventing user intent.
- Expectation Mining discovers recurring hidden contracts such as save compatibility, deterministic seeds, latency floors or familiar input semantics.
- Expectation Coverage tracks implementation/evidence/proof per relevant expectation.
- Expectation Gap = desired expectations - proven candidate behavior. Development compiles and closes the gap.
- Expectation Debt is visible when a feature works functionally but key quality/experience/production expectations are unproven.
- Expectation-driven debugging starts from violated expectation -> observable contract -> supporting mechanism -> changed evidence, narrowing causal search.
- If an expectation is not observable, Observability Compiler first creates a probe/measurement or keeps it explicitly subjective.
- Expectation hierarchy resolves tradeoffs. Detect conflicts such as maximum physical precision vs immediate family accessibility before implementation.
- Expectation equivalence permits different internal implementations to satisfy the same user contract, enabling cheaper/more robust routes.

**Additional derived-development inputs:**
- Behavior-Derived Development: infer control response, timing, player/AI behavior or difficulty shape from traces.
- Demonstration-Derived Development: human demonstration/video/controller traces can define desired behavioral/experience contracts, especially for WMOS/game-feel work.
- Failure-Derived Development: failures become negative design constraints and generative anti-patterns, not only debugging notes.
- Counterexample-Derived Development: good vs bad candidate differentials can reveal missing quality genes faster than more positive exemplars.
- Preference-Derived Development: repeated Owner choices may create scoped/confidence-weighted priors, never immutable assumptions.
- Outcome-Derived Development: shipped behavior/player outcomes feed the next generation.
- Experience-Derived Development: laughter, pauses, cooperative gestures, replay, delight and other human rituals may become scoped social/experience evidence when collectable and appropriate.
- Emotional Feature Genome may represent anticipation/tension/impact/celebration/social opening/reset calm or other evidenced experience arcs.
- Experience Homology discovers shared emotional architecture between mechanically different features.

**Feature ancestry and evolution:**
- Every feature records ancestry: donor families/genomes, dataset/image/reference inputs, idea lineage, expectation lineage, adaptations and novel obligations.
- Reuse contracts/patterns/capabilities/grammars rather than blindly copying implementation.
- Feature lineage/phylogeny lets successful branches become new champions and failed branches become negative knowledge.
- New features can rejuvenate old donor families if a new mechanism proves superior; improvement is bidirectional, not only inheritance downward.
- Every finished feature returns new dataset/eval evidence so Dataset-Derived Development improves continuously.
- Self-reinforcing loop: Reconstruction -> Feature Genome -> Derived Development -> New Feature -> Evidence/Dataset -> Better Grammar/Family -> Better future Derived Development.
- Quality Frontier is allowed to surpass retail/reference. Retail is a teacher and donor, not a permanent ceiling.
- Superior-quality certification requires explicit improved dimensions plus preserved must-have dimensions and human/experience acceptance where needed.
- Generational Quality Ratchet: each feature generation inherits best proven genes unless an explicit tradeoff is authorized.
- Development Theorem Mining promotes repeated cross-feature laws only after transfer/falsification. Negative knowledge is equally first-class.
- Quality causality should distinguish correlation from mechanism using experiments/challengers where feasible.

**Multi-source fusion / truth discipline:**
- Feature IR fields can be supported by multiple sources: image, dataset, reconstruction, runtime, idea, expectation, human demonstration or outcome.
- Authority is field-specific: visual reference may be authoritative for layout, runtime trace for physics, user for intended experience, usability evidence for human comfort.
- Feature truth lattice distinguishes OBSERVED, INFERRED, EXPECTED, DESIRED, HYPOTHESIZED, PROVEN, EXPERIENCE_ACCEPTED and INVALIDATED.
- Never confuse "we want", "retail does", "dataset correlates", "model infers" and "proof demonstrated".
- Preserve exemplar vs dataset distinction: population averages must not erase a high-quality exemplar without evidence.

**Readiness/economics integration:**
- Derived Readiness measures how much of a new Feature IR is already covered by certified ancestry.
- Inherited Readiness Ratio: percentage of feature obligations that are construction/proof-ready at birth through inherited capabilities/families.
- Development Distance: distance from new Feature IR to nearest certified combination of existing genomes/capabilities.
- Novelty Distance drives cognition; feature size does not.
- Quality Distance measures remaining gap to reference/target quality.
- Expectation Distance measures unclosed acceptance contracts.
- Conceptual Ready Distance = Novelty Gap + Knowledge Gap + Construction Gap + Quality Gap + Expectation Gap + Proof Gap + Reality Gap; Readiness Compiler attacks the dominant component.
- Before new feature design, applicable reconstructed/dataset/visual/institutional knowledge must be considered, but reuse may resolve as NOT_APPLICABLE. Do not force transfer.
- Preserve novelty reservation so derived development does not collapse into repetitive sameness. Inherit soul/quality mechanisms while allowing unique fantasy/mastery/signature symbols.
- Feature Birth Record: intent, expectations, ancestry, inherited families, quality targets, known risks, residual novelty and proof plan before implementation.
- Feature Birth Maturity measures how much verified development machinery exists at birth and should rise for recurring domains.
- Cold-birth benchmark: fresh worker with no transcript receives Feature Birth Record + Project Genome + current state; ability to produce a high-quality first slice measures institutionalization.
- Quality transfer tests verify whether a family proven in one feature retains quality under another phenotype; failed transfers narrow scope.
- Automatic donor selection ranks reconstructed features/families by semantic similarity, quality relevance, transfer compatibility and proof strength.
- Cross-game/cross-domain donor graph tracks successful transfers and rejected applicability.
- Reconstruction + dataset + image + idea + expectation fusion may be stronger than any single source; preserve independent provenance.
- Development Information Gain chooses cheap prototypes by uncertainty reduction / cost, not by polish.
- Fidelity ladder: CONCEPT -> GREYBOX -> STRUCTURAL -> BEHAVIORAL -> VISUAL -> INTEGRATED -> HARDWARE -> EXPERIENCE -> PRODUCTION, escalating only when previous layer justifies it.
- Minimum Sufficient Prototype resolves the largest unknown rather than maximizing appearance/completeness.

**Constitutional rules:**
- EVERY RECONSTRUCTED FEATURE MUST BECOME A POTENTIAL DONOR FOR FUTURE DEVELOPMENT.
- DEVELOPMENT SHOULD BEGIN FROM THE BEST VERIFIED APPLICABLE ANCESTRY, NOT A BLANK PAGE.
- RECONSTRUCTED QUALITY MUST BECOME REUSABLE DEVELOPMENT CAPITAL.
- DATASETS MUST PRODUCE GENERATIVE KNOWLEDGE AND BOUNDARIES, NOT ONLY RETRIEVABLE EXAMPLES.
- DATASET-DERIVED DEVELOPMENT MUST LEARN FROM QUALITY FRONTIERS/CHAMPIONS, NOT FORCE PRODUCTS TOWARD THE AVERAGE.
- AN IDEA DEFINES A POSSIBLE FUTURE; AN EXPECTATION DEFINES THE CONDITIONS UNDER WHICH THAT FUTURE COUNTS AS SUCCESS.
- EXPECTATIONS MUST EXIST BEFORE COMPLETION CAN BE CLAIMED.
- SUPERIOR QUALITY MEANS PRESERVING THE PROVEN QUALITY FLOOR WHILE ADVANCING EXPLICIT DIMENSIONS, NOT ADDING COMPLEXITY.
- A NEW FEATURE SHOULD PAY ONLY FOR THE DISTANCE BETWEEN WHAT THE INSTITUTION ALREADY KNOWS HOW TO CREATE AND WHAT IS GENUINELY NEW.
- THE ENDPOINT OF RECONSTRUCTION IS GENERATIVE UNDERSTANDING: KNOWING ENOUGH ABOUT WHY SOMETHING WORKS TO BUILD SOMETHING NEW THAT WORKS AT LEAST AS WELL.

**Done gate for activation:** one new feature/map/UI/sport created from mixed derived sources starts with measurable inherited readiness, reaches equal-or-better target quality/proof faster than the blank-page champion, and returns a reusable Feature/Quality/Procedure asset that lowers the cost of a subsequent related feature.

---

## D19 â€” Extreme Nuclear Endpoint: Generative Reconstruction Civilization / Feature Evolution Kernel

**State:** long-horizon constitutional direction combining D11â€“D18. This is not authorization to build a new monolithic subsystem.

**Why deferred:** the endpoint only becomes economically real after lower layers have produced proven Feature Genomes, Procedure Families, typed evidence, quality vectors, readiness telemetry and transfer benchmarks. Building the "civilization" before those specimens exist would be premature abstraction.

**Activation criterion:** D15â€“D18 have at least one successful canary each or equivalent evidence that the core abstractions are real. Then evaluate whether a thin universal Feature Evolution Kernel can replace repeated local implementations.

**Extreme target:**
- Reconstruction, development and quality improvement become one continuous compounding loop rather than separate disciplines.
- The institution maintains verified reusable genomes/families/quality structures/procedures/proofs/expectations and can synthesize new features by linking them under explicit intent and quality constraints.
- General intelligence is reserved for the residual novelty that cannot be derived, composed, transformed or proven through existing institutional machinery.
- Every expensive discovery must attempt to reduce the distance-to-ready of future work.
- Every expensive feature must attempt to increase the quality frontier or add a reusable capability; otherwise its learning return is incomplete.
- Reconstructed systems stop being dead-end archaeology and become parents in a generative ancestry graph.
- Product creation becomes evolutionary but proof-carrying: candidate -> shadow/greybox -> canary -> certified family/quality gene -> ratcheted donor, with explicit retirement/deprecation when superseded.
- Feature/Quality/Procedure genomes may evolve schemas as new evidence reveals missing dimensions; historical artifacts are re-indexed rather than frozen into obsolete representations.
- Build a Feature/Quality Market concept under Cognitive Economics: donor capabilities compete by applicability, quality, proof, adaptation cost, Time-to-Ready and future reuse. "Market" is an optimization abstraction, not necessarily a literal auction implementation.
- Quality inheritance is compositional but never assumed: Feature Composition Proof checks control/timing/state/camera/visual/social/experience compatibility.
- Keep separate what must be exact, what may be adapted and what is intentionally novel.
- Add a Novelty Reservation to protect unique identity so reuse does not produce homogenized derivative products.
- Preserve "Wii soul"/product essence as explicit high-level expectation/experience contracts where KSR applies; for other domains use domain-specific quality contracts.
- Build a Development Theorem / Anti-Theorem layer only after cross-feature/cross-domain transfer evidence. Theorems are executable guards/policies when possible, prose last.
- Feature synthesis can propose multiple Pareto candidates and surface only genuine tradeoffs to the Owner/human; routine decisions should compile away.
- New features may improve old features through rejuvenation if new evidence proves a superior mechanism; inheritance is bidirectional and versioned.
- Outcome/Evidence/Failure feeds back into Dataset-Derived Development, which improves family selection and generator reconstruction.
- Add Feature Evolution Regret: after outcome evidence, compare chosen ancestry/composition against best known ex-post route. Repeated regret becomes compiler/policy improvement.
- Add Quality Gene Attribution: identify which donor mechanism actually contributed to a quality improvement; avoid crediting decorative or incidental inheritance.
- Add Causal Quality Graph: when evidence allows, connect mechanism -> observable behavior -> expectation -> human/product quality, enabling safer transfer.
- Add Quality Counterfactuals: remove/substitute a donor mechanism in controlled prototypes to test whether the claimed quality contribution is causal.
- Add Quality Mutation Testing: deliberately perturb timing/layout/assist/feedback/flow and verify that quality or proof contracts detect meaningful regressions.
- Add Feature Robustness Envelope: certify where parameter changes preserve quality and where the family deopts to frontier design.
- Add Feature Family Specialization / Partial Evaluation: general family + known environment/intent/constraints -> specialized compact implementation/proof route.
- Add Feature JIT: novel design -> repeatable family -> compiled feature procedure -> certified transform -> architecture primitive -> continuous invariant where appropriate.
- Add Design Decision Extinction: recurrent design questions move from model judgment -> profile -> family rule -> compiler pass -> architectural invariant.
- Add Quality Decision Extinction: once a quality failure is causally understood and enforceable, prevent it mechanically instead of reminding future models.
- Add Generative Cold Birth: a fresh project/feature with no transcript inherits applicable Feature/Quality/Procedure maturity and can produce a high-quality first slice rapidly.
- Add Feature-Estate Elasticity: 100x more reconstructed features, datasets, proofs and incidents should not expand the active context of an equivalent feature task; it should improve donor selection and reduce cost.
- Add Quality-Frontier Elasticity: as the donor estate grows, selecting the best applicable quality structures should become more precise without proportional cognitive load.
- Add Ancestry Compression: a feature may have many historical ancestors but workers receive only the minimal live donor contracts/projections, not lineage narratives.
- Add Feature Semantic CSE: if multiple new features need the same derivation/donor adaptation, derive once and share by identity.
- Add Feature Singleflight: equivalent derived-development obligations coalesce unless deliberate independence is required.
- Add Generative Proof Reuse: quality/behavioral proofs remain valid under dependency envelopes and only affected closure reruns after adaptation.
- Add Experience Proof Reuse for KSR/social/physical features when hardware/input/environment dependencies remain stable.
- Add Donor Depreciation/Retirement: donors whose environment vanished, quality frontier was superseded or transfer performance degraded move out of active selection.
- Add Donor Fitness by Work/Feature Class and Provider Fitness for the cognition needed to close residual novelty.
- Add Derived Development PGO: learn best donor sets, context profiles, prototype modalities, proof recipes, adaptation costs and deopt patterns.
- Add Feature Amdahl profiling: after a major source of development time is removed, reprofile the remaining Time-to-Ready bottleneck instead of over-optimizing one layer forever.
- Add Development Roofline: classify new-feature work as ANCESTRY_BOUND, NOVELTY_BOUND, QUALITY_BOUND, PROOF_BOUND, ASSET_BOUND, ENVIRONMENT_BOUND, EXPERIENCE_BOUND or AUTHORITY_BOUND and allocate capital accordingly.
- Add Generative Readiness Compiler integration: ancestry/dataset/image/expectation processing should occur before expensive construction so feature births begin as close to READY as possible.
- Add autonomous opportunity detection: when repeated reconstructed features expose the same transferable mechanism or quality law, open a candidate Feature Family/Quality Gene for offline replay/benchmark rather than waiting for an Owner request.
- Add Development CAPEX discipline: build new general feature machinery only when lifetime avoided cost/quality gain across consumers exceeds construction/maintenance/risk.
- Add Anti-Goodhart constraints: quality cannot be optimized only through proxy metrics; hard functional/proof/reality constraints plus human experience evidence remain authoritative where required.
- Add cross-domain falsification matrix for feature/design theorems so one game's successful pattern does not become universal folklore.
- Preserve thin project adapters. Universal kernel owns state/dependency/evidence/proof/learning/selection; KME/KSR/game-specific semantics stay userland.
- Ultimate architecture:
  Input Evidence/Intent/Expectation
  -> Source Compiler
  -> Canonical Feature IR
  -> Feature/Quality Ancestry
  -> Novelty/Quality/Expectation/Proof/Reality Gap
  -> Readiness Compiler
  -> Feature E-Graph / Superoptimizer
  -> Construction/Experiment/Proof Compilers
  -> Transactional Intervention
  -> Production/Experience Reality
  -> Outcome Evidence
  -> Feature/Quality/Procedure Genome update
  -> ADCR/CBR promotion
  -> next feature starts closer to ready and at a higher quality floor.

**Extreme North Stars:**
- Reconstructed systems become generative parents, not archives.
- Institutional knowledge growth must reduce, not increase, active development context.
- Equivalent mastered feature creation gets cheaper with project age and donor-estate size.
- Time-to-Ready approaches only irreducible new-reality acquisition + genuine novelty + required proof.
- Quality floor ratchets upward generation by generation.
- General cognition concentrates almost exclusively on novel experience/mechanism design.
- A new feature pays only for what is genuinely new relative to verified applicable ancestry.
- Development, reconstruction and learning become one continuous proof-carrying evolutionary loop.

**Constitutional formulation:**
- EVERY REPEATED DESIGN DECISION MUST CREATE PRESSURE TOWARD A FEATURE FAMILY, QUALITY GENE, PROCEDURE OR ARCHITECTURAL INVARIANT.
- EVERY VERIFIED QUALITY MECHANISM MUST BECOME POTENTIALLY INHERITABLE UNDER AN EXPLICIT APPLICABILITY ENVELOPE.
- EVERY NEW FEATURE MUST BEGIN WITH THE BEST PROVEN APPLICABLE ANCESTRY AND AN EXPLICIT NOVELTY RESERVATION.
- EVERY CLAIM OF SUPERIOR QUALITY MUST NAME THE DIMENSIONS IMPROVED, THE DIMENSIONS PRESERVED AND THE EVIDENCE SUPPORTING BOTH.
- EVERY FEATURE MUST RETURN INSTITUTIONAL CAPITAL PROPORTIONAL TO ITS REUSE POTENTIAL.
- THE INSTITUTION SHOULD BECOME MORE CREATIVE, NOT MORE HOMOGENEOUS, AS ITS MEMORY GROWS: REUSE REMOVES KNOWN BURDEN SO NOVELTY CAN CONCENTRATE WHERE IDENTITY MATTERS.
- THE ENDPOINT IS NOT A SYSTEM THAT COPIES THE BEST EXISTING PRODUCTS. IT IS A SYSTEM THAT UNDERSTANDS ENOUGH OF THEIR CAUSAL QUALITY TO CREATE NEW PRODUCTS THAT PRESERVE WHAT MADE THEM EXCELLENT WHILE ADVANCING THE FRONTIER.

**Global done criterion:** this direction is validated only when a genuinely new feature with explicit novelty is produced faster from inherited evidence/feature families, meets or exceeds its declared quality floor and expectations, survives Production/Experience Reality, and measurably reduces the Time-to-Ready or raises the quality frontier for the next related feature.

---

## D20 â€” Sequencing guard for D15â€“D19

**State:** D15â€“D19 extend the existing D11â€“D14 reconstruction program. They are not five independent permission slips for new mega-systems.

**Why deferred:** building the endpoint before the measured primitives exist would create exactly the architectural/context/meta-work tax the programme is designed to eliminate.

**Activation order:**
1. Use current owners and Reality Scan. Reuse/extend/merge/connect before new system creation.
2. Prove one KME Software Reality / Construction canary from a repeated Work Class.
3. Prove one Visual Reconstruction canary where visual constraints materially reduce iteration.
4. Instrument Time-to-Ready and identify the actual critical blocker before adding broad readiness machinery.
5. Compile one mixed-source Feature IR (at least two source types) and measure inherited readiness / quality / proof.
6. Promote only the smallest mechanisms that produce measured cost, quality or TTR lift.
7. Only after repeated feature-family evidence exists, evaluate a thin Feature Evolution Kernel.
8. Every expansion must pass economic gate: lifetime avoided cost + quality/frontier value > build + maintenance + risk.
9. Every universalization must pass scope/transfer/falsification; KME/KSR remain reference workloads, not proof of universal truth by themselves.
10. Reprofile after each major improvement. If a new bottleneck dominates, stop optimizing the old one.

**Shared ownership target:** Universal Engineering Kernel owns identity/state/dependency/evidence/proof/effects/learning; REA supplies static/binary evidence where applicable; Universal Modder X supplies actuation/experimental reality; KME adapter supplies software-domain semantics; KSR adapter supplies cyber-physical/game semantics; ADCR learns procedures; CBR ratchets certified inheritance; Cognitive Economics/KEOS allocates capital; Mission/Readiness/Construction/Experiment/Proof compilers coordinate without becoming duplicated OSes.

**Final programme metric:** not number of frameworks, playbooks, genomes or datasets. The proof is whether a fresh future feature/reconstruction/change begins closer to READY, requires less raw evidence/context/general cognition, reaches equal-or-better quality faster, and leaves more reusable institutional capital than its predecessor.


---

## D21 â€” Wii Sports Tennis reconstruction with Wii Motion OS integrated (Owner, 2026-10-08) (was D11 on feature/knowledge-acquisition)

**Goal:** reconstruct the Tennis of Wii Sports from `E:\wbfs\Wii Sports + Wii Sports Resort [SP2P01]\SP2P01.wbfs`
(present, 1,549,795,328 bytes; the brackets in the folder name need `-LiteralPath` in PowerShell) into
`C:\Users\User\Desktop\Cursor Projects\Wii Projects\KobiiSports + KobiiSports Resort` (exists, EMPTY on 2026-10-08), so its
motion handling can be improved with Wii Motion OS integrated at source level.

**Known on 2026-10-08:**
- Wii Motion OS is a T3 spec plus 19 datasets (`KobiiSports Resort/_ksr_clean_repo/vault/specs/t3-wii-motion-os-compendium.md`,
  non-goal "implementation"), and `_ksr_clean_repo/tools/wmos_adapter` is at V0A. U1 (the injection substrate) is unresolved.
  With reconstructed source, motion code is changed in source, so the U1 study is not on this path.
- The recon factory is built for the Wii Sports Resort main.dol (34,159 functions). Wii Sports is a different executable,
  so it needs its own corpus, census, split and oracle-parity setup.
- Unknown and decisive: how Tennis's code is packaged (module vs main executable), its function count, and how many of
  its functions are shape-identical to already-solved Resort functions (shared engine and library families).

**Recommended scope:** a closure-scoped reconstruction, not a full matching rebuild. Reconstruct the motion closure
(Wiimote read, swing detection, racket and ball response), relink it with retail objects for everything else
(`relink.py` / `lcf2ld.py` exist in the decomp core), then integrate WMOS in that source. Validate in Dolphin on GEX44
(D7), then on hardware.

**Cost:** hypothesis until recon-factory CP50 measures the cost per function. See the Owner estimate of 2026-10-08 in
the gen3 session. Step 0 is zero-model: extract the disc, locate Tennis, count its functions, measure shape overlap
with the Resort census.

**Step 0 DONE 2026-10-08** (zero-model, `vault/plans/d11-tennis-step0.md`):
- Tennis is inside `files/EU/sys/sports/SportsPackEP.dol` (no RELs). DTK finds 14,885 functions.
- 63% of the DOL's functions have an exact shape match in the Resort factory split; only 23% of the Tennis candidate
  does (1,797 functions, an upper bound).
- The disc's Resort DOL is not the factory's binary.

**Step 1 DONE 2026-10-09** (zero-model, `vault/plans/d11-tennis-step1.md`):
- The novel closure inside the Tennis units is 1,323 functions, which agrees with step 0.
- Only 3 game functions call KPAD, and none of them is reachable from Tennis. Tennis gets motion through stored
  controller state (data), not through calls, so a call walk cannot size the motion closure.
- A DTK unit is not an SDK library: the 3,900-function SDK object made a first count meaningless. Libraries are now
  bounded by their version-string anchors.

**Step 2 DONE 2026-10-09** (zero-model probe, `vault/plans/d11-tennis-step2.md`):
- It corrected step 1: the 3 callers only call setters. KPADRead is inferred to be fn_800DB250.
- The read result lands in a per-channel controller object (~0xFB8 bytes), not in a global. The manager is published
  in SDA globals lbl_805133B8 and lbl_80513DF0.
- 51 Tennis functions (122 in the game) load the manager global directly, which is a floor. One-indirection field
  reads: Tennis 0. Inline reads through `this` are UNRESOLVED.

**Step 3 DONE 2026-10-09** (zero-model probe, `vault/plans/d11-tennis-step3.md`):
- Each controller is a 0xFC0-byte object at mgr+0x1C[ch]. The two getters are fn_800B7AD4 and fn_801DDEC8.
- Tennis has 50 getter callers. 20 of them read controller fields, mostly the raw buffer and low offsets. The derived
  state is read in 1. All of these are floors.
- Controls: positive met; negative 0/50.
Optional step 4: one level of argument propagation, then subtract the Resort-shape overlap.

**Step 4 DONE 2026-10-29** (zero-model, `vault/plans/d21-step4-motion-closure-vs-frontier-2026-10-29.md`): against the
GEX44 frontier (519/1797 certified), **0 of the 50 motion functions are certified** (46 NO_COMPILE, 4 COMPILES_NO_MATCH;
0 of the 20 field readers). Motion median is 138 insns; certified median is 3, and 3 of 614 functions over 50 insns are
certified. ALL-MATCH progress does not move D21. The largest blocker is the NO_COMPILE 10149 family (25 of 50).
Scope A stays NOT ADMITTED.
**Step 4c 2026-10-29** (same doc): the motion plateau is the pinned compiler flags (`-sdata 0`; the target uses
`@sda21`), not field widths. Under `-sdata 8` with the v5 sources, 58 more functions reach objdiff 100 and 0 of the
519 certified regress. Adding the 10149 struct transform gives 5 more, and moves motion to 82-99 %. U2 closed the same
day: frontier 519 -> 554. The next unit is a flags re-base of frozen evidence, which waits for the Owner's go.
**Step 4d 2026-10-29** (Owner go): the re-base landed as an additive toolchain lane (TC1/TC2, `toolchain_sd`; frozen
modules and evidence untouched). Frontier 554 -> **617/1797** with 0 regressions. Motion: 13 of 50 now compile under the
lane, 3 at >= 95 %, still 0 certified. The next lever is search under the toolchain flags (needs its own spec). Scope A
stays NOT ADMITTED.
**Steps 4e-4f 2026-10-29** (Owner go on both specs): TC3, the search under -sdata 8, certified 2 more functions. One of
them is fn_8020A1A4, the **first certified motion function (1 of 50)**, and the frontier is now **619/1797**. The KSR
lane certified **8,687 KSR main functions** under flags measured per object. That is its own population, not t1
growth. Scope A stays NOT ADMITTED. Everything still open is in `vault/backlog/2026-10-29_d21-ksr-remaining.md`.

**Activation criterion:** recon-factory CP50 has reported its cost per function and the learning-curve result (the
per-game cost model needs both). Step 0 may run earlier, because it is zero-model.

**TRF reforecast (2026-10-12, W8/W9):** the measured budget is `vault/plans/d21-tennis-token-budget-2026-10-11.md` (Scope A P50 103-122M tokens, hard authority ~380M in 25-function tranches, confidence LOW; Scope B P50 1,739-1,949M, confidence VERY LOW; every figure tagged M/D/H/U). **Scope-B admission: NOT YET** (curve slope UNKNOWN, 90.7 % model-needed, 0 verified Tennis functions, compiler flags unknown). Scope definition above is unchanged. Admit when a Tennis A/A passes, >=20 verified functions carry measured tokens, a >=3-member family curve falls, and a >=20-insn discriminator confirms the compiler. Programme handoff: `vault/programs/tennis-rf/HANDOFF.md` (written W9, 2026-10-12).

---

## D22 â€” cost-collapse / expected-completion admission: the rest of the mission (Owner, 2026-10-10) (was D12 on feature/knowledge-acquisition)

**Goal:** finish the expected-completion admission program (`vault/specs/expected-completion-admission.md`, APPROVED)
and continue cost-collapse T2 reconciliation -> T3-T7 (`vault/specs/cost-collapse.md`). Work tree
`C:\Users\User\Apps\pp-cost-collapse`, branch cost-collapse/main (local, never pushed). Binding plan:
`vault/plans/cost-collapse-convergence-plan.md` there (Owner y 2026-10-08; E3C is split into E3C1/E3C2; D-C = stop for an
Owner cap decision after E4b).

**Done (all in that work tree):** T1 f3b503e6, T2 2b5b0ea5, E1, E2, E3-A 3f2ff5c4, E3R (D3 flip 14879ab0 + RECEIPT-E3
8350d524: 45 calls / 7.62M vs 34 / 6M), E3G 0ea29fc7 (call checkpoint + receipt survives the stop), E4a work-tree half
42ac887c (LAUNCHABLE_VERDICTS / KNOWN_VERDICTS / verdict_unknown, V-VERDICT 14/14).

**Stopped where:**
- E4a live half: PARTIAL on the laptop (session guard). On 2026-10-09 the laptop had 0.7 GB free; the Owner moved the
  chain to GEX44 ("Todo en GEX44"). Handoff 067af7c2. WU-E4a2, mission m-16bde3ea1101 on GEX44, ended
  **BLOCKED_PREMISE** (receipt 44a2a6f3, fetched as `gex44/cost-collapse` in the work tree): GEX44's live install
  (`~/.claude/skills/claude-power-pack` @1872e9a1) has **no route admission at all** (no route_admission.py, no `admit`).
  Nothing was applied and nothing was armed. Any mission armed on GEX44 would launch ungated.
- Not started: E3C1, E3C2, E4b/E4 landing, T2 reconciliation, T3a/T3b, T4-T7. gsdx-pcc m-53847a002b65 stays held until T7.

**Loose state to settle first:**
- **This live tree carries uncommitted E4a edits** to `tools/route_admission.py` and `tools/gsd_mission.py`, plus untracked
  `tools/test_verdict_contract.py` (rollback tag `cc-e4a-pre`). The live sweep serves that code. Snapshot:
  `vault/plans/expected-completion-E4a-live.patch` in the work tree (sha256 6DD6ABC9...5129C1). Live gates there were
  admission 43/43, envelope 55/55, owner_hold 32/32, test_gsd_mission 226/227 (V-MC-SUP-HOST-UNANSWERED-NOT-BLOCKED,
  unattributed vs cc-e4a-pre), test_verdict_contract RED (no live envelope_fixture.py). Land or revert; do not leave it.
- Work tree: the E4a worker's uncommitted test edit is snapshotted as `vault/plans/expected-completion-E4a-worktree-test.patch`.
- GEX44: clone `/home/kobii/missions/cost-collapse`, tag `cc-e4a2-pre` on its live tree, mission m-16bde3ea1101 BLOCKED.
  GEX44 has no session_budget_guard.
- Open points: E2's EAC reforecast is inert live (the only call site, gsd_mission.py:2778, passes no usage) -> E3C2.
  On GEX44 `admit` printed expected=None safety=None: verify the UNKNOWN fail-closed path before trusting a GEX44 verdict.

**Remaining units, in order:** E4a live (WATCHED contract on the plane whose sweep runs the chain) -> E3C1 (guard latency
offset/high-water, E3G drills d2-d5 + d4 diagnosis, 4 unrun suites, slim-t2 borrowed g/calls_err) -> E3C2 (EAC usage
wiring, recalibration with the E3 pair, promotion Cognitive CI check, route-E4) -> E4b/E4 (land T1, T2, E1-E3C here with
a rollback tag, KV/UKDL/CBR ratchet) -> **D-C Owner cap decision** -> T2 reconciliation -> T3a/T3b -> T4-T7.
Packets: `vault/specs/packets/` in the work tree (WU-E3C1 is still to be written from WU-E4a section 3).

**Activation criterion:** the Owner picks a plane:
(a) laptop, once free RAM >= 4 GB: resume E4a's live half here (`RESUMPTION_FILE.md` E4a block in the work tree);
(b) GEX44: first a scoped unit that ports the E1-E3 admission stack + E4a contract to GEX44 live; or
(c) GEX44 with the sweep for cost-collapse run from the clone's tools instead of live.
Budget: goal `cost-collapse` cap 69,774,423 declared 2026-10-08. What the E-units spent against it is not summed here; read
it from the goal ledger, do not estimate.

**Update 2026-10-10 (pane 5d6a315c, measured):**
- The live-tree E4a edits are no longer loose. They landed as `16ac3a2d` "WU-E4a (live port)", with tag `cc-e4a-pre` kept.
  `tools/test_verdict_contract.py` is still untracked on live, and no canonical RECEIPT-E4a exists on the laptop (only `.partial.json`).
- GEX44 clone head is `c6bbad94` (receipt plus resumption note). `m-16bde3ea1101` is BLOCKED.
- All 8 laptop cost-collapse missions are HALTED (CC1, CC2, E1, E2, E3, E3R, E3G, E4a).
- Goal ledger: used 61,770,653 of 69,774,423, remaining 8,003,770
  (`mission_spend.py goal-status --goal cost-collapse`). T3-T7 at the old economics was about 43M, so D-C is certain.
- Option (a) now starts at closing E4a: commit the test, run the live gates and drill, write the receipt, then arm E3C1 without launching it.
  That launch is the WATCHED production canary.
- Debt: on 2026-10-08 the live sweep's adopt raised `MarkerError: resume command must start with '/'` (`m-302d70eabd59`).
- Cost rule: coordinator panes were 27.97M of 57.2M (49%). Resume from a fresh pane that arms and ends.

---

## D23 â€” EDD full-convergence mission: everything after P2-B-R (Owner, 2026-10-10) (was D12 on feature/knowledge-acquisition)

**Owner:** "put the rest of the mission in the backlog of claude power pack". Parked, not cancelled.

**Where it runs:** GEX44, worktree `/home/kobii/missions/edd/.claude/worktrees/edd-run` (branch `mission/edd-run`),
workstream `.planning/workstreams/edd`. The resume prompt there is `RESUMPTION_FILE.md`, and the plan with decisions
D-01..D-05 is `ROADMAP.md`. The execution log of record is `vault/specs/edd-compiled-execution-canary.md`.

**Sealed as of 2026-10-10:**
- **Heads:** edd-run `594a36c1`, GEX44 live PP `30fdbf0f`, laptop `72f4dcdf`.
- **Phase 1:** done, except criterion 4.
- **Phase 2, P2-B v1:** FREEZE because the H01/H02 keys were incomplete.
- **Phase 2, P2-B-R (gold repair):**
  - Holdouts v2 sealed at `95a47e80`.
  - The independent re-audit found H01, H02 and H07 all correct, with 0 leaks.
  - The judge returned FREEZE on cost only: the re-auditor's tokens were 38.4 % under forecast (5 calls against 7 forecast); the author was âˆ’17.6 %.
- **Built and live:**
  - The breaker meter attributes per session on GEX44.
  - Contamination scan: `edd_p2b.py scan`.
  - Gold lineage/reseal: `edd_p2b.py reseal`.
  - The arming guard refuses learnings marked "not built" without a disposition, which is the UC-19 effect path.

**Remaining, in order:**
1. **Estimator residual for P2-B-R-AUDIT.** Find which two steps the 5-call audit skipped, then correct the audit cost
   model. The Â±30 % rule requires this before the next unit is armed.
2. **Phase 1 criterion 4.** Write D-01..D-05 as DRK DecisionRecords (`modules/decision_review/decision_record.py`).
3. **P2-C, V-EDD-BENCH runner and BEFORE baseline:**
   - B0 is the deterministic pipeline (structural zero).
   - B1 is a model baseline, one isolated call per case.
   - Matches come from a blind scorer unit, and metrics are computed deterministically from them.
   - Packet, done-check and a frozen forecast are committed before arming. Arming goes only through `tools/edd_p2_chain.py`.
4. **Close Phase 2** (ceiling 16M), then re-forecast Phases 3â€“7 against what is left of the ~65M envelope (D-05).
5. **Phases 3â€“7 to Goal convergence.** Phase 3 includes the answer-leak transcript detector, which reuses `scan`. Close with the full handoff from the mission prompt.

**Open debt carried with it:**
- No push alert when the sweep is FAILING.
- UC-13: the generic `gsd_mission` arm is unbounded (PARTIAL, deferred to its owner).
- The iteration standard `Downloads\Promptsss\Prompts pa iterar\Universal\iteracion-avanzada-universal.txt` has not been read.
- Known reds stay explicit:
  - Laptop: V-MC-SUP-HOST-UNANSWERED-NOT-BLOCKED (`_auto_budget` refreshes `updated_at`).
  - GEX44: V-MC-PLAN-FACTS-REFUSES-OVERLAP (pre-existing).
- `m-e3ed7e14a5e2` stays untouched.

**Cost rule (D-05, binding):**
- Pane 24ca0218 coordinated 25.36M / 109 calls against a 2.0M forecast. Never coordinate from a long-context laptop pane.
- Use a fresh pane per phase. Measure its per-call cost (`mission_spend.session_tokens` on its own transcript) before
  budgeting, and hard-cap the coordinator per phase (1.0M for the rest of Phase 2).
- About 26M of the ~65M envelope is spent.

**Activation criterion:** the Owner says to resume EDD. Then, in a fresh pane, read the RESUMPTION_FILE on GEX44 and start at item 1. Never run `/gsd-autonomous --ws edd`.

---

## D24 â€” dgl durable goal / disposable lease: W3-W8 (Owner, 2026-10-10) (was D13 on feature/knowledge-acquisition)

**Owner:** "put the rest of the mission in the backlog of claude power pack" (pane 42ce1ae6). Parked, not cancelled.
(Was D13: two panes had both written a D12 the same day. Renumbered with the rest after merging main's D11-D20.)

**Where it lives:** worktree `C:\Users\User\Apps\pp-dgl`, branch `dgl/durable-goal-lease` (pushed to origin by the W1b
worker, unprompted). Plan: `vault/plans/durable-goal-lease-2026-10-09.md` (d0c2077b). Chain: `vault/programs/dgl/chain.json`
+ `CHAIN.md` (unit table, authoring rule). Goal `dgl`, cap 17.0M, chain envelope 16.0M.

**Sealed (head eaadf11f):**
- W1 PARTIAL (read-only, design recorded), W1b DONE: ledger lease epochs, programme, lease_open CAS + idempotent
  succession, lineage CLI; `tools/test_goal_lease.py` 10/10, 4 mutants killed.
- W2 DONE: `modules/provider_routing/workspace_registry.py` (generation CAS, fenced settle), registry-first binding
  precedence, cwd entry OBSERVE-only once the registry journal exists, closed-lease fence in the hooks;
  `tools/test_workspace_lease.py` 10/10, 4 mutants killed, regressions 0/0. Nothing installed live yet (that is W5).
- P3b-2 itself was run by main pane a5308810 (SRC PROVEN 294, P3B2_CHECK=PASS); see `vault/programs/dgl/D2-owner.md`.

**Stopped where:** the chain refused W3 on envelope (`used 11,154,078 + need 5,100,000 > 16,000,000`, tick log
`~/.claude/state/dgl-chain-tick.log`). Task `PP-DglChain-Tick` is **Disabled**. W3 packet + route are written and committed.

**Remaining, in order** (rows in CHAIN.md):
1. W3 â€” terminal reconciliation (TERMINAL_PROVEN vs UNKNOWN_RESERVED) + atomic succession `tools/goal_succession.py`.
2. W4 â€” predictive drain, SessionEnd wake, autopsy against binding records, crash matrix.
3. W5 â€” install to the live tree (DEPLOY class; never touch `tools/gsd_mission.py` / `tools/mission_steward.py` while
   ce-lifecycle-v3 has them dirty); re-point the tick to the live `tools/goal_chain.py`.
4. W6 â€” P3b self-host: lineage rf-p3b (L1, immutable) -> rf-p3b2 (L2); reconcile c2ae4b5c's hold by measured transcript.
5. W7 â€” VERIFY-ONLY of P3b-2 + lineage. 6. W8 â€” fresh-project canary, UKDL/CBR, retire the manual succession instructions.

**Gaps found live, owned by W3-W5:** a held/parked mission reads as "running" to the chain for ever; packet missions
without `done_check` stall on GSD NO_PHASES (bootstrap: `vault/programs/dgl/unit_done.py`, attached by the tick wrapper);
the tick borrows `gsdx_chain.py` from `Apps\pp-gsdx-factory-2`; W2 left no workspace-claim CLI (W6 needs one).

**Activation criterion:** the Owner raises the dgl budget. Units cost ~4-5M each (W1b 4.5M, W2 5.1M routes), so W3-W8 need
roughly 20-25M more against 4.85M left; a raise needs `--owner` on a TTY (`mission_spend.py`). Then `Enable-ScheduledTask
PP-DglChain-Tick`; the next tick arms W3. Read `vault/programs/dgl/RESUMPTION.md` in the worktree first.

---

## D25 â€” goal budget admission (A1 containment): the rest of the mission (Owner, 2026-10-10) (was D14 on feature/knowledge-acquisition)

**Goal:** the pre-call goal reservation that A1 lacked (`vault/specs/goal-budget-admission.md`, status done).
Evidence and every number below: `vault/programs/cognitive-economy/gen2/evidence/goal-admission/CANARY.md`.

**Done (branch feature/knowledge-acquisition, local, not pushed):** closeout fix 19240f98, final-reply headroom a3aaa515,
output margin ac6af297, unwritten issuing request ffd8f9e9; Owner "done" on live canary #6 (2,912,243 of a 3M cap,
two panes + Agents, one reply each after the deny) 8259a97e. Capsule debt closed 2026-10-10: renewal churn b15a1792,
hookreg StopIteration 182fc46b. Gates at close: GOAL_PASS=58/58, HOOKREG_PASS=16/16 --live, ADMIT 12/12, ROUTE 33/33.

**Remaining, in order:**
1. **GEX44 has no goal admission.** Per D22 (2026-10-09) GEX44's live install has no session_budget_guard; spend there is
   UNKNOWN and fails closed only for a goal that lists hosts. Not re-verified here. Owner of the port: A3 U4
   (`gen2/AMENDMENT-A3-2026-10-07.md`) / D22 option (b). Done = a GEX44 worker bound to a goal is admitted and settled in the
   laptop journal, and an unlisted host is refused.
2. **agent-solo-guard is machine-global.** `~/.claude/hooks/agent-solo-guard.js` keys its in-flight tracker on the host, so
   an Agent in one session blocks Agents in unrelated sessions for 30 s (canary #4: a worker blocked twice, ended its turn
   with a question, never reached the cap). Key it by session (or goal); it lives in `~/.claude` (HR-001: Owner step).
3. **V-SBG-LATENCY is load-sensitive.** `tools/test_session_budget_guard.py` asserts < 50 ms wall time; measured 13 ms to
   3,183 ms on identical code under host load. Make it judge CPU time or a median of N, so a red means the guard got slower.
4. **Residual reply margin (accepted).** A final reply can exceed its hold by a few hundred tokens (+187 in #6); the cap held
   only because leftover room absorbed it. Fix if a canary ever crosses: pad each final hold (~2%).
5. **The canary is not a recurring instrument.** `canary2.py` + `check3.py`/`check5.py` sit in the evidence folder. Promote to
   `tools/` (stagger, `final`-aware refusal detector) and decide a cadence. Each run costs ~3M processed: Owner decision.
6. **A1 itself is still ECONOMIC_CONTAINMENT** (A1 amendment: 42,307,381 / 20M, T3 + T7 frozen). A crossed cap is never
   raised: resuming means a new goal id the Owner declares. a1/u1 + a1/a1-2 are carried in `ce/a3*` and were never merged
   into `ce/gen2-completion`.
7. **AO phases 2-7 were paused "until pre-call budget admission exists"** (A1 amendment, AO exception). That condition is now
   met; they need a declared goal before they run.
8. **A1-6 (resume exam `next`).** Seen again 2026-10-10: `rollover.py certify` rejected an abbreviated first obligation and
   accepted only the capsule's verbatim text. Evidence for the A1-6 follow-up on next-action matching.

**Activation criterion:** item 1 when the Owner arms any unit on GEX44 (before arming, not after); item 2 when the Owner
approves a `~/.claude/hooks` diff; items 3-5 on any free PP slot (3 and 5 are zero-quota except 5's runs); items 6-7 when the
Owner declares the next goal for A1 or AO. Read CANARY.md's closing verdict first.

---

## D26 â€” GSD X Reconstruction Factory (gsdx-factory-2): the rest of the programme (Owner, 2026-10-10) (was D15 on feature/knowledge-acquisition)

**Goal:** finish the Master Plan v1 (`vault/plans/gsdx-factory-master-plan.md` in the work tree, Owner "y" 2026-10-09:
Part A + recon-factory through Phase 9, Full WSR excluded, envelope 40M / hard 55M inside the 100M ledger cap). Work
tree `C:\Users\User\Apps\pp-gsdx-factory-2`, branch gsdx-factory/v2 (local, never pushed). Goal `gsdx-factory-2`.

**Done:** S1 economics (55ced1e8 ledger settle_stopped/correct, 006c8b7b steward, RECEIPT-S1 DONE); L1 obligations
595 rows disposed, unknown 0 (DONE_WITH_LIMITS); PLAN-1; DOCTRINE (41 rows enforced, 8626dadc); W3 PARTIAL, accepted
because dgl took over what it left (0b05acb7); PLAN-2; AG2R (Part A rows 11/11, 99446b7c); W4 live re-forecast tool
(610808c5, forecast.json 239120ec); PLAN-3 (6cf33a0a). Deterministic chain tick `tools/gsdx_chain.py`, CHAIN_PASS=13/13,
scheduled task PP-GsdxChain-Tick (every 15 min). Spent 8,817,916 measured, open 0 (goal-status 2026-10-10).

**Parked (unarmed, `chain.json` â†’ `parked`):** AGMIN â†’ AGCAN â†’ AGECON â†’ AGDONE â†’ PLAN-4 (Part A G2..G5 + next planner).
Each also waits on `C:\Users\User\Apps\pp-dgl\vault\programs\dgl\W5-receipt.md` and ce-lifecycle-v3 WU-INST2.

**Not in the chain yet:** W5 GEX44 control-plane port (DEPLOY class: read the hard rules first; also resolves
cost-collapse E4a2 as option (a), see D22 cost-collapse); W6 rows not mapped to a phase; W8 closeout = promote KNOWLEDGE
K1-K7 (`vault/specs/gsdx-factory/KNOWLEDGE.md`) to UKDL/CBR; Part B; Production Reality. Recon-factory phases are
the Owner's CP50 track (C1 re-armed as m-4e2364edc538, goal cp50-c1b, in wt_cp50_c1); they are not gsdx units.

**Forecast (W4, forecast.json):** remaining 12.7M expected / 5.1M lower / 22.1M safety; total 21.4M expected, inside 40M.

**Open debt carried with it:**
- K7: live admission (ce-lifecycle-v3 L3) charges growth per tool call, so it over-prices ~2.8x. Routes are written
  in declared steps to fit; the fix belongs to ce-lifecycle-v3.
- K6: the supervisor still renews a worker whose receipt is not exactly DONE (91K and 98K wasted renewals). The chain
  side is fixed (5e835a8a); the packet template and supervisor side belong to ce-lifecycle-v3.
- Holds kept as UNKNOWN: old goal 530d9700 232,321; cp50-c1 150,000 (seq 6, old C1 session c021de1c).

**Activation criterion:** the Owner says to resume gsdx-factory. Then, in a fresh pane (never this long one), move the
`parked` units back into `units` in order, read RESUMPTION_FILE.md in the work tree, and let the chain tick arm them.
Before W5, run `hardrule_compile.py --class DEPLOY`.


---

## D27 â€” REA Wii/PPC Enablement Program: REA as Evidence Plane under the Recon Factory (Owner, 2026-10-11)

**Origin:** TRF W4 (`vault/programs/tennis-rf/REA-DISPOSITION.md`) returned REJECT for native PPC on rea-agents 6.3.0
(`rea --help` hangs > 45 s importing `dist/cli.js` on Win11/Node 24.15; no DOL / ELF32-PPC lane in `dist/`). Owner
direction: the REJECT is a **capability gap with a certification path**, not "REA discarded", and not "patch REA for
50M before Tennis". HR-NOVELTY-001 class: EXTEND_EXISTING_OWNER (cpx R6 evidence dossier + TRF W4 disposition).

**Boundary.** Upstream in REA: CLI bootstrap reliability, provider lifecycle and process ownership, DOL + PPC BE target
support, generic Ghidra target admission, deterministic native evidence, bounded function dossiers, snapshots/cache,
target readiness, bounded agent projections, diagnostics. Stays in CPP: Binary Semantic Genome, family clustering,
semantic novelty, cross-game theorem transfer, compiler inversion, Function Family Compiler, Proof of Model Necessity,
information-gain scheduler, Cognitive P&L, learning curves, model routing, CBR, Tennis economics.

**Units (each a bounded packet; stop at the first conclusive answer):**
- P0 Revalidation: pin the CURRENT upstream release (claimed 6.4.0 on main 2026-10-11, UNVERIFIED here: read
  `server.json` and the release tag first). Re-run the W4 hang probe. Hang gone -> P1 shrinks to a regression gate.
- P1 CLI cold-start contract: a non-analysis command (help/version/capabilities) must not load an analysis provider;
  startup budget per OS/Node as a permanent verification lane (upstream PR candidate).
- P2 Target Readiness Certificate (generic; also CPP-side for every tool): REA version -> CLI bootstrap -> provider
  health -> format -> architecture -> endianness -> loader -> profile -> required operations -> fixture check. Verdicts
  SUPPORTED / PARTIAL / UNSUPPORTED / BROKEN_ENVIRONMENT / BROKEN_REA. Host capability (OS, JDK, Ghidra, process
  ownership) separate from target capability (format, arch, endian, loader, operations). An unsupported target fails in
  milliseconds with UNSUPPORTED_TARGET + format/arch/provider/missing capability/remediation, never a hang.
  Rule: TOOL INSTALLED != CAPABILITY AVAILABLE FOR THE CURRENT WORK CLASS.
- P3 DOL + PPC BE Ghidra lane, controlled fixture first, then SportsPackEP.dol. Proves DOL identity/hash, sections and
  offsets, load addresses, BSS, entry point, PowerPC:BE:32 (Gekko) language/profile, file-offset <-> memory mapping,
  function/address identity, headless reproducibility. Rule: PROVIDER READY != TARGET CORRECTLY LOADED.
- P4 Evidence conformance vs DTK + m2c + Ghidra (instrumental truth): calls/branches, register/data refs, SDA (r2/r13),
  globals, constants, xrefs, call graph, load addresses. Surface decided against our corpus, not a prompt.
- P5 Bounded function dossier, same contract as cpx R6 (upstream-compatible). Rule: every native evidence producer has
  a bounded agent-facing projection.
- P6 Bulk + cache: analyse once -> compact global index -> dossiers projected on demand; content-addressed key = binary
  hash + provider version + loader/profile + operation + params + evidence version; same inputs -> zero analysis, zero
  model. Performance contract in CI: cold start, provider discovery, cached and uncached dossier, snapshot hit, provider
  startup, evidence bytes, projection size.
- P7 Tennis canary on draw 1-5: REA dossier vs CPP R6 dossier, same outputs/evidence, measured EVC.

**Gate (Technical Capital Allocator):** USE_REA for Tennis only if P7 shows lower Expected Verified Cost than the R6
evidence plane; until then KEEP_CPP + EXTEND_UPSTREAM. D21 never waits on this programme. Price P0-P7 CAPEX against
savings over Tennis and future Wii games once R6 and C3 measure what the dossier already buys; if R6 gives ~95% of the
value, REA improves upstream without blocking anything. File the upstream PPC/DOL issue (draft in REA-DISPOSITION.md)
once P0 confirms the gap on the current release; keep the adapter/patch clean enough to contribute.

**Activation criterion:** cpx R6 receipt DONE plus the C3 two-arm result; P0 may run earlier (zero-model, small).
Decision owner: cpx R5 admission table (plan `cpx-control-plane-extinction-cp50-2026-10-11.md` section 9).
## D28 -- Tennis Frontier Collapse + global corrections (Owner, 2026-10-12) (QUEUED, awaiting one-click approval)

**Owner:** "before continuing add this to the queue and implement it as a global optimization (for CCR too)" + the
`/cpp-gsd-long` Frontier Collapse prompt (pane TRF-C). Supersedes the narrow W12a -> W12R -> W13 sequence.

**Plan (approval surface):** `vault/plans/tennis-frontier-collapse-2026-10-12.md` (Reality Delta Scan, root-cause matrix,
owner map, Ph0-Ph11, 27 master done-gates, budget P50 25.5M / P80 31M / P95 38M, GEX44 job 4 + 5-6).

**Global pieces (all goals, CCR included):** (1) authoritative result = ledger, worker prose = claim, typed
CLAIM_EVIDENCE_DIVERGENCE; (2) automatic successor lease inside Programme Authority (connects `ledger.lease_open`;
overlaps D24 dgl W3 -- implement once, D24 W3 consumes it); (3) deterministic-first gate (WU class + launcher-run `pre`
steps before model admission; connects CCR Work-Class/PoCN); (4) frontier-collapse-before-leaf-execution as CBR after proof.

**Activation:** Owner approves the plan's section 8 in one reply. TRF-C then opens tennis-rf L2 (8M tranche) and starts Ph0.

**Separate debt found while running it (Owner, 2026-10-13: register, do not block D5):**
- D28-DEBT-1, multi-lease `halt_authority` ungated. cf24e4af stopped `tools/gsd_mission.py halt_authority` counting
  an open hold twice; its gate `V-LIFE-HALT-OPEN-COUNTED-ONCE` covers one lease only. The case that actually failed
  (a leaked hold in a CLOSED lease must not reduce a NEW lease's authority, while the programme's `executable` still
  counts it) has no gate. Close with a test that opens a programme, leaks a hold in L1, opens L2, and asserts
  halt_authority == L2 cap and executable == programme - settled - open. No longer contaminating the ledger: the
  three leaked holds (1,130,211) were settled from their transcripts 2026-10-13 (capped at mark + hold, total_used
  unchanged at 79,053,296, open 0).
- D28-DEBT-2, owner hold vs launch race. `gsd_mission.py hold` on a PREPARED mission (m-13e710106e99, 14:40) did not
  stop its launch: it reached epoch 1, spent ~144k and halted "owner hold, owner DEAD". Either the launch had already
  claimed it or the launcher does not re-read the hold. Reproduce before fixing.
- D28-DEBT-3, a renewal does not count as a residual. m-13e710106e99 was a renewal (`renewed_from`), so the chain
  armed one more residual (m-f3fa70353c8e, route L, need 6.4M) for a unit the Owner had just decided to close.
  Halted before launch.
- D28-DEBT-4, D1c limits 1-2 (carried to D11): DETERMINISTIC_USED_MODEL not fed the ledger's per-unit model-call
  count; the `.pre.json` path is not put in the worker's card.
- D28-DEBT-5, a unit whose route is not in `route_ladder` never climbs (`tools/gsdx_chain.py:99`, idx None keeps
  the route): D8 on gate-only route-G (4 calls) stopped twice on the same call breaker, 0.41M for nothing; the
  third attempt would have been identical. Workaround: D8v2 on route-M, D9 on route-S. Proposed gate: a residual
  whose route is off the ladder goes to `human_gate` on the FIRST repeat, and a chain lint refuses a unit whose
  packet has post-gate work on a gate route.

---

## D29 -- GSD X Reconstruction Fabric (gsdx-factory Part C): everything left after the close (Owner, 2026-10-16)

**State:** programme CLOSED 2026-10-15/16 in the coordinator pane ab1667dc. Chain `vault/programs/gsdx-fabric/chain.json`
(f2f8af6f), resume file `vault/programs/gsdx-fabric/RESUMPTION.md`. Units F1 F2 F4 F3b F6 F7 F5 F8 F9 all receipted, all gates
re-run by the coordinator at the close (34/33/41/36/28/43/20/20/15) with every mutant set red. Fabric branch
gsdx-factory/fabric at 039af4a6 (worktree `Apps\pp-gsdx-factory-2\.claude\worktrees\fabric`, GEX44 `mission/gsdx-fabric`).
Goal gsdx-factory-2: programme 57,817,916 (capital 63c090d4, Owner +6M), settled 53,278,196, **unspent 4,539,720**.
KV `~/.claude/knowledge_vault/domain/binary-reconstruction-fabric.md`; UKDL 86658b3f (5 entries).

**Open work (each needs an Owner word; none is armed):**
1. **F3c REA canary** -- not compiled: Ghidra `functions` PARTIAL (79.52 % exact vs DTK, bar 90 %). First a
   boundary-adjudication pass over the 4,176 in-range Ghidra-only functions and the 341 DTK functions Ghidra misses
   (contradictions already first-class in the ingest), then re-derive `functions`. xrefs also PARTIAL (only call kinds
   have an oracle).
2. **Three D12 compiler replays NOT_LIFTED** (need GEX44 compute jobs, excluded from Part C): D12a joint-delta recompile,
   D12b arm-2 m2c+lint over 91 dependents, D12c joint arm steps 4-10. Exact commands in fabric `WU-F5-receipt.md`.
3. **CBR promotion:** nothing PROMOTED. Every Tennis-derived item (census, homology, D12 replays, F8 rule) stays CANDIDATE
   until a held-out replay on a second corpus AND a consumer other than Tennis.
4. **F8 economics unproven:** the routing saved 9 of 10 calls but the shuffled control did not discriminate (mean 9.565,
   p95 10). MATCH-rate delta and tokens avoided NOT_PROVEN (need an oracle-judged rerouted sample = compute job). Re-run on
   a draw where the control can separate before claiming any saving.
5. **NEAR homology (KN-F4-02) HYPOTHESIZED:** needs a planted-edit control before NEAR counts as evidence.
6. **UNKNOWNs carried:** dtk commit, xrefs, rel_load, gekko_paired_single (KN-F1-04). Correction to apply in the fabric
   branch: F1's artifact row has Tennis DOL `tree_sha256='UNKNOWN'`, but it is known (fa0f39d8...b4a8, supply-chain.json).

**Process debt found running it:**
- **Route sizing:** workers ran ~65-70k processed tokens per message; F3b, F5, F8 needed residuals and F7/F5r/F8b/F9 hit the
  breaker. Size routes from that floor, not from call counts (see memory feedback_budget_cap_must_be_projected_from_measured_floor).
- **Receipt lost at the breaker** in 4 of 12 runs (F5r, F8, F8b + F7's WU-F8 draft): "commit the receipt before polish" did not
  survive the token cap. Proposed: the driver reserves the last ~10 % for a forced receipt-commit turn, or the coordinator
  commits a worker-written receipt as a documented step.
- **F7 Birth pin is fragile:** Birth enumerates every module under `modules/recon_fabric/`, so any unit adding a module turns
  F7 red until re-pinned (happened twice). Pin the module set separately or discover-and-diff instead of byte-pinning.
- **Kit outside git:** `C:\Users\User\fabric-unit-gex44.ps1` and `C:\Users\User\fabric-kit\` (driver.py, run-unit.sh,
  watch-unit.ps1, prompt-*.txt) are not version-controlled.

**Security incident (2026-10-15/16):** a bulk "push every branch with unpushed commits" from session 7c5ac907 published
gsdx-factory/fabric (disc-derived Tennis disassembly fixtures, first commit a5184533) to the PUBLIC GitHub repo for ~24 h.
Branch deleted from origin 2026-10-16 (Owner go), verified by ls-remote. Pre-push guard installed in `.git/hooks/pre-push`
(refuses github pushes of gsdx-factory/fabric, mission/*, or any commit touching modules/recon_fabric/fixtures; driven 2 red /
2 green). Still open:
- CLOSED 2026-10-16, Owner: accept the residual; no GitHub Support purge, repo stays public ("trust no one saw it").
  Measured at the close: 0 of 122 origin refs contain a5184533 or 505e644e (merge-base over ls-remote; the 2 refs not in
  the local db are refs/pull/6,7/merge, PRs from unrelated branches), forks_count 0, but both SHAs are still served by
  hash via the API (gh api .../commits/<sha>). Only GitHub Support can stop that; reopen this if the fixtures matter later.
- The guard is bypassed by `--no-verify` and is not carried by a fresh clone (`.git/hooks` is untracked): consider a tracked
  hook installed by `core.hooksPath`.
- Other panes still bulk-push this repo; the memory note `feedback_bulk_push_leaks_private_worktree_branch.md` covers this pane only.

**GEX44 residue (cleanup when the Owner closes the topic):** `~/fabric-tools/` (Ghidra 12.1.2 891 MB + GameCubeLoader,
projects, out; rollback = delete the folder), `~/missions/gsdx-fabric-stage/` (run-* dirs, logs, `f5-untracked/`,
`WU-F8.F7-draft.md`), clone `~/missions/gsdx-fabric`.

**Activation criterion:** the Owner names one of items 1-6 or the incident follow-ups. Start a fresh pane from
`vault/programs/gsdx-fabric/RESUMPTION.md`; new units go through `fabric-unit-gex44.ps1` and a new capital packet (the
remaining 4,539,720 sits under 63c090d4, which expires 2026-10-16T23:59+02:00).
---

## D30 -- cpp-evc programme (CPP global execution optimization): everything left (Owner, 2026-10-16)

**State at 2026-10-16 ~13:30 (from receipts + `~/.claude/state/evc-chain-tick.log`):** goal `cpp-evc` cap 55M, used 26.63M
at the 13:29 tick. EVC1-EVC4 DONE; EVC5 DONE on branch `cpp-evc/evc5-pcc` and fast-forwarded into `gsdx/pcc` (e74fee93 ->
3a328d1c, EVC5_PASS=21/21). EVC6 RUNNING (residual armed 13:19, `WU-EVC6.md.residual.md`). EVC7 not started. Chain
`vault/programs/cpp-evc/chain.json`, packets and receipts in `C:\Users\User\Apps\pp-cpp-evc\.planning\cpp-evc\packets\`.
Plan of record: `vault/plans/cpp-evc-master-plan-2026-10-15.md`. Resumption: `C:\Users\User\Apps\pp-cpp-evc\RESUMPTION_FILE.md`.

1. **Land `cpp-evc/main` (EVC1-4) into the live branch.** Merged clean in worktree `C:\Users\User\Apps\pp-evc-land`, branch
   `cpp-evc/land`, commit 19e503c6 (parent 0f648fa5). Blocked in the live checkout only because `git merge` refuses:
   `vault/plans/d12b-progress-2026-10-14.md` is dirty there (another pane) and `cpp-evc/main` also changes it. Fix: its owner
   commits/stashes it, then fast-forward `feature/knowledge-acquisition` to `cpp-evc/land`. Do not stash or discard it blind.
2. **Land EVC6 and EVC7 the same way** (clean worktree first, regression floor, then live) once their receipts are DONE.
   Regression floor: `test_gsdx_chain` 43/43, `test_gsd_mission` 230/230, `test_gsd_mission_owner_hold` 41/41,
   `test_mission_steward` 25/25, `test_mission_recovery` 63/63 (see item 3).
3. **`V-AMR-SUPERVISE-RECOVERS-AND-LAUNCHES` red (AMR 62/63) on `feature/knowledge-acquisition` base 0f648fa5**, pre-existing
   and identical with and without the EVC merge. Got `action: recover_launch_failed` with `launch.ok=False`; the failure text
   was truncated, cause NOT diagnosed. EVC4 saw 63/63 on `cpp-evc/main`, so the base diverges from it. Diagnose before the
   final landing, or the floor stays red for a reason outside cpp-evc.
4. **EVC7: book GEX44 2.86M** (still unbooked) with the command in the EVC7 receipt; EVC7 builds `goal-external`.
5. **E8 canary:** compile WU-P6a (smallest wave 6 unit: slim-t2 + phase_close) only after EVC7. PCC **wave 6 is BLOCKED**:
   no WU-P6 is to be written before the canary. gsdx-pcc used 100.07M of 175M; PCC registry 39/46 (7 SINGLE_PLANE).
6. **E9 reforecast** P50/P80/P95 from the canary. Fits PCC's remaining budget -> continue; otherwise ONE capital packet to
   the Owner.
7. **Act only on chain alerts** `breaker_residual`, `residual_exhausted`, `refuse_envelope`. The tick (`PP-EvcChain-Tick`,
   10 min) arms residuals itself; EVC5's armed residual m-9383fa290539 COMPLETED redundantly after its DONE receipt, so a
   residual can be spent after the unit already closed (~6.6M need was booked). Consider making the arm step re-read the
   receipt first.
8. **`RESUMPTION_FILE.md` is stale** (says EVC1 armed, EVC4/EVC5 pending). Rewrite after EVC6 closes, in the pp-cpp-evc
   worktree, not while a worker is running there. Cap the coordinator at 4M, book it to `cpp-evc`.
9. **Cleanup when the programme closes:** worktree `C:\Users\User\Apps\pp-evc-land` + branch `cpp-evc/land` (after landing),
   worktree `C:\Users\User\Apps\pp-cpp-evc-evc5` + branch `cpp-evc/evc5-pcc` (now contained in `gsdx/pcc`), and the
   `PP-EvcChain-Tick` scheduled task.
10. **Compound Learnings STUCK** for this project: 13 pending files since 2026-10-15; `/cpp-compound` was auto-prompted 4x
    without the cursor advancing (Step 7 partial-failing, see memory `project_compound_loop_sticks_at_steps_7_and_8`).
    Auto-invoke is suppressed; run `/cpp-compound` manually and close with `steps78.py`.

**Activation criterion:** the Owner names an item, or EVC6 posts a DONE receipt (then items 2, 4, 5 become actionable in
order). Start a fresh thin pane (Sonnet is enough) from `RESUMPTION_FILE.md`; do not re-read transcripts.

---

## D31 -- AMR economic-tombstone recovery + SurvivalSMP Phase 2 self-hosted closeout (Owner, 2026-10-17)

**Source:** Owner pasted a `/cpp-gsd-long` mission prompt (~3,000 lines) and said "add this to the backlog". This item is the
Power Pack-owned half. The full S3 entry (rows AMR-00..17 + AMR-O1/O2, done-gates, risks, rollback, definition of rejection)
is mirrored from the KobiiCraft Core Files repo: `vault/plans/amr-economic-tombstone-recovery-backlog-20261017.md`
(governed there by `vault/standards/BACKLOG_ADMISSION_CONTRACT.md`, gate 10/10). That file is a structured condensation, not
the verbatim prompt. **Every incident fact below is the prompt's claim and has NOT been measured.**
The KobiiCraft purpose (SurvivalSMP spawn Phase 2 narrow closeout: six units U1-U6, 12M, camera y<=319) is in that file's
section "What this mission was for in KobiiCraft", read from the SurvivalSMP worktree plan of 2026-10-17.

**Incident class (reported):** pane `51030f62`, binding `econ-authority-a`, authority 30,000,000 processed tokens, ~29,770,094
used (~29,352,218 settled + ~417,876 reserved), lease `L1`. The economic hook correctly refused cognition and the session
TOMBSTONED, but the Goal was not recovered: two acknowledged Owner decisions (successor authority 12M; overhead camera
re-posed at `y<=319` with wider FOV, all three cameras kept) sat uncommitted in
`vault/plans/survivalsmp-phase2-narrow-closeout-20261017.md` (SurvivalSMP worktree, branch `gsd/survivalsmp-spawn`, prior
commit `51ad5977`; PP `BOOT-1` = `88a7a87f`). Stalled mission to replace: `m-ace6b0ef2472`. A later Owner prompt was answered
with zero model tokens (status, detach, fresh-session offered) -- keep that behaviour.

**What to build (extend, never rewrite AMR / Goal Liveness / Economic Kernel / CCR):**
1. Reality Delta Scan first; classify every existing owner PRODUCTION / PARTIAL / SHADOW / SPEC_ONLY / UNREACHABLE /
   DUPLICATED / SUPERSEDED / MISSING / HOST_LIMITED. Search for an existing Decision Ledger and Recovery WAL before building.
2. Decision Ledger (Owner decisions durable before effects; plans only project them) + Recovery WAL (intent before effect).
3. Dirty-State Classifier (`OWNED_VALIDATED_PENDING_COMMIT` ... `FOREIGN`/`UNKNOWN` never touched).
4. Proof-carrying, machine-executable Recovery Capsule + Recovery Compiler (providerless for known classes; outputs
   `AUTO_RESUME`, `PREPARE_SUCCESSOR`, `WAIT_OWNER_CAPITAL`, `REPAIR_STATE`, `TERMINAL`, ...) feeding the canonical
   Actionable Frontier, not a parallel scheduler.
5. Recovery Reserve + Minimum Durable Completion Exposure (no mutation without authority to reach a durable boundary) +
   GREEN/AMBER/RED/TOMBSTONED pressure states + forecast-aware shutdown + preemption.
6. Tombstone kernel mode, detach with exact settlement (no cap escape), providerless Owner Command Plane.
7. Prepared Successor + two-phase commit + mission lineage + single-writer invariant (no double execution, no orphaned Goal).
8. CCR Mod mutation admission and lifecycle hooks (scan the installed Mod API; Resident Kernel stays authoritative).
9. Fault-injection at every boundary; metrics Continuation Tax and Recovery Latency.
10. Canary: self-host on the real SurvivalSMP incident (12M ceiling, separate from infra CAPEX), run the six-unit narrow
    closeout unattended; Phase 8 bridge obligations stay deferred and must not fail local Phase 2.
11. Institutionalise after proof: Knowledge Vault, FIOS, UKDL (ids namespaced), CBR promotion of proven pieces only.

**Gates before the canary leg:** the ONE combined Owner approval (infra CAPEX + 12M receipt if the authority contract needs
one; show all packet hashes together); and KobiiCraft Owner decision O18 (SurvivalSMP `CORE` vs `BACKUP_ONLY`) plus a
`kcoo-g1` precedent verdict. If SurvivalSMP is BACKUP_ONLY the canary leg is HELD.

**Return to Owner only for:** capital beyond the infra ceiling or beyond 12M, a new irreversible action, a security boundary,
a product decision not already in the two decisions, an external human dependency, a host limitation blocking safe autonomy,
or evidence invalidating the camera contract. Never for commits, restarts, supersession, known recovery, status or retries.

**Definition of rejection:** archive if the scan shows an existing owner already meets the done-gates (incident was operator
error), or the tombstone left a durable record the pane merely failed to surface (UX gap, not recovery gap), or the measured
infra CAPEX exceeds the continuation tax it removes.

**Activation criterion:** the Owner approves the AMR-00 Reality Delta Scan. Run it from a clean bounded worker, not the
tombstoned pane; return ONE inline Master Plan with R0-R10 budgets and packet hashes, then stop once for the combined approval.

---

## D32 -- cognitive-reuse (CO-05 coverage receipts): Phases 6-9 of 9 (Owner, 2026-10-17; mission m-2245ca693ca2 closed)

**Why this entry exists:** mission `m-2245ca693ca2` (workstream `cognitive-reuse`, `/gsd-autonomous --ws cognitive-reuse`) sat on a
cost-breaker owner hold and held the writer slot of this repo, blocking `ccr-vm`. Its record says 16,120,743 processed against an
estimate of 8,000,000 (hold: "explain the variance and recompute the remaining work before release"); recovery was refused for
"mission budget: older than 24.0 h". It was closed by the Owner's decision, not completed. The work below is what is left.
The mission's own `STATE.md` plans ~180k model tokens for the whole campaign while the record counts processed tokens, so the two
numbers are not the same unit; the variance was NOT explained.

**State (read from the worktree, not measured by running anything):** worktree `C:\Users\User\Apps\_wt-cognitive-reuse`, branch
`sprint/cognitive-reuse`, HEAD `7ad77388`. Phases 1-5 are committed there and NOT merged into `feature/knowledge-acquisition`
(5 commits ahead): `30b4a31c` W0 forensics, `c4edd461` W1 spec `vault/specs/cognitive-work-reuse.md`, `584e36b9` W2 coverage
receipt in CO-05, `fa70748f` W3 persistence, `7ad77388` W4 delivery (FD-00 briefing + fail-open sentinel hook).
Plan of record: `.planning/workstreams/cognitive-reuse/{ROADMAP,REQUIREMENTS,STATE}.md`. Resumption file in the same dir.
Uncommitted in that worktree: `tools/backfill_01datasets_receipts.py` (new), `.gitignore` +4 lines, ROADMAP and RESUMPTION_FILE edits.

1. **Fix line 26 of `tools/backfill_01datasets_receipts.py`:** a literal `\n` sits between `YT = "YouTube_Transcripts_2026-08/"` and
   `ANCHORS = (`. Replace it with a real newline (the edit was blocked by the session budget breaker).
2. **Phase 6, W5 honest backfill of 01_Datasets:** run the tool twice against a temp `PP_CORPUS_STATE_DIR` (the second run must
   report every run as "[exists, skipped]"), then once against the real state dir. Add V-CORPUS-P gates to
   `tools/test_corpus_reuse.py`; the 01_Datasets briefing must show the honest numbers (small FULL_READ, large uncovered:
   4619 paths, 4122 of them in `YouTube_Transcripts_2026-08`, which neither PART_44 (361 files) nor DBOIS Phase 0 (408) could cover).
   Run the suite, commit pathspec-scoped with `commit -F`, tick Phase 6 in ROADMAP and STATE.
3. **Phase 7, W6 Constitutive Baseline Ratchet** via `tools/family_baseline.py`.
4. **Phase 8, W7 certification + side fix:** Graphify `.gf_*` fix, then delete the zero-byte files only after re-listing them.
5. **Phase 9, W8 institutional closure:** 6 done-gates, OWNER SUMMARY, HANDOFF BLOCK.
6. **Note the lock choice in the spec or handoff:** `coverage.py` uses a mkdir lock, not `runlock`.
7. **Landing:** merge `sprint/cognitive-reuse` into the live branch from a clean worktree (regression floor first); do not merge
   into a checkout where another pane has dirty files.

**Activation criterion:** a fresh thin pane (Sonnet is enough) started in `_wt-cognitive-reuse` from its `RESUMPTION_FILE.md`, with
the Owner stating the budget for Phases 6-9. Do not re-read transcripts. Do not reuse `m-2245ca693ca2` (HALTED).

---

## D33 -- cep-gen3 T2 residue: floor attribution doc, packet false positive, nightly cause (Owner, 2026-10-17; mission m-9bee7894f20f closed)

**Why this entry exists:** `m-9bee7894f20f` (unit `cep-gen3-T2`, packet `vault/programs/cognitive-economy/gen3/packets/T2.md`) was
retired by the Owner on 2026-10-07 (commit `fdc6ce7a`: "T2 m-9bee7894f20f retired (stays on its cost-breaker hold)") and still held
the writer slot of this repo. Record: 3,015,851 processed against a 1,500,000 estimate, hold from the cost breaker. Closed now.

**What T2 asked for, and what the tree shows (checked by file lookup only):**
1. `gen3/T2-floor.md` (HARD vs SOFT floor split, top 3 controllable renters, slim-t2 13.5k vs top-level 110.8k): the file does
   NOT exist. The packet says the decomposition evidence already exists in commits `8cb4de07` and `ffe22a02`; writing the <=25-line
   doc from `ffe22a02`'s evidence file is the whole task. Possibly superseded by later slim-t2 work (`367df32c` recalibrated its
   growth 1725->1815, 2026-10-16); decide before spending on it.
2. **Packet builder false positive on `tools/floor_regression_gate.py` and `tools/test_floor_regression_gate.py`** (flagged as
   credential-content; source: `vault/programs/cognitive-economy/gen2/evidence/tranche/S5-receipt.md`). Both files exist. No entry
   in `governance/KNOWN_FALSE_POSITIVES.md` mentions them. NOT checked whether the false positive still fires today. If it does:
   find the matching rule, fix it narrowly, add a test with the real file as the admitted control and a real-shape fake key as the
   still-blocked red pole, record it in `KNOWN_FALSE_POSITIVES.md` the same session.
3. Nightly `PP-Vault-Summarize` miss on 2026-10-07: not re-verified here. The Findings Bus reports a later "vault_summarize
   cwd-repaired" fix; confirm that closes it before doing anything.

**Activation criterion:** the Owner names an item, or any packet build trips the credential-content false positive again (item 2).
Item 2 is the one with a real defect behind it; items 1 and 3 may already be moot. One unit, <= 15 tool calls, 3M processed cap as in
the original packet.

## D34 -- CCR v5 resume: Env 0 residual (sweep priority), then E1-E3 on the v5 chain (Owner, 2026-10-17; "add it to the backlog, let's do it later")

**Why this entry exists:** the Owner said "resume all" for CCR v5 (goal `ccr`), then parked it. State at 2026-10-17 ~15:25:
the v5 chain exists (`<ccr-v5 wt>\vault\programs\ccr\v5\chain.json`, commits `b83431a6`, `d07795a9`, `dcd5c969` by another pane).
E0 was armed by the chain as `m-ae57e9b73192` and HALTED with `WU-E0-receipt.md` = DONE_WITH_LIMITS: it applied 0 of 9 files
(the kernel was already in main at `4752ce43`), and the worktree WIP `tools/test_accounting_authority.py` is 17/18
(V-ACC-AUTHORITY-SUBTRACTS-RECOVERY-RESERVE), uncommitted. `gsdx_chain status` = `wait_steward` (next event: steward residual
packet, residuals 0 of max 1). `PP-CcrChain-Tick` is still Disabled and still points at `ccr\stage3\chain_tick.ps1`.
Settled 233,379,193 of 253,000,000 (lease L17, ~12M left).

**What is actually left:**
1. E0's real residual was never in its packet: kernel-u1 task 3, sweep priority (evaluate cost/phase breakers for RUNNING
   missions before any slow host query, per-mission time cap; timeouts measured 11:31/11:47/12:01 UTC 2026-10-15). Write it as
   the steward residual packet for E0. Also fix or drop the 17/18 WIP test.
2. Then E1 (kernel-u1 tasks 4+5), E2 (task 6), E3 (Env 3), each reforecast against the previous receipt.
3. Owner step: re-point `PP-CcrChain-Tick` to `ccr\v5\chain_tick.ps1` and enable it (the classifier refused that persistence
   step when it was put inside a packet; keep it an Owner step).
4. Three never-launched PREPARED arms from coordinator d124ce03 (`m-e26f3f77553a`, `m-59bd1b68cc3b`, `m-3d08f072d439`, owner
   null): `mission_supersede.py` correctly refuses them ("owner is UNKNOWN, not DEAD"), and no verb terminalizes a never-launched
   mission. They held the old `v5s` bootstrap chain (`wait_writer`); check whether they still block the v5 chain.
5. Host: 1.43 GB free RAM with 26 `claude` processes at the time of parking; launches need >= 4 GB. GEX44 was considered and
   rejected: mission state, ledger, leases, hooks and scheduled tasks are host-local.

**Also open:** u1b (`m-48214fe73487`) ~1.03M open, probably unbooked; L15 empty; slim-t2 `physical_ratio` 2.4 still overprices
admission (~14x measured); A7 canary; foreign ukdl main merge; recovery epoch of 2026-10-14 (`/lazarus all`).

**Activation criterion:** the Owner says resume CCR v5, AND free RAM >= 4 GB (or the Owner waives it for this one unit). Packet
expiry: ccr-v5-sched-S-2026-10-16 expires 2026-10-19T23:59:59+02:00; after that the launch needs a new Owner capital approval.

## D35 -- Integrate `cu` (guarded local computer use) into Claude Power Pack as `modules/cu` (Owner, 2026-10-20; "B and add A to the backlog")

Decision: the module stays STANDALONE for now (option B). Option A is parked here. Full proposal, measured numbers and risks:
`C:\Users\User\TB-PC-spike\cu\G5_PROPOSAL.md`. Evidence: `C:\Users\User\TB-PC-spike\cu\evidence\` (G1 7/7, G2 8/8, G3 8/8,
G3b 6/6, G4 15/15, test_no_bypass green+red). Resume file: `C:\Users\User\TB-PC-spike\cu\RESUMPTION_FILE.md`.

**What integration means (proposal section 4):**
1. Copy `cu/` (not `audit/`, not `.venv`) to `modules/cu/`; document rebuilding the venv from the pinned hashes.
2. `/cpp-cu`: checks `-m cu status`, restarts the supervisor after reading `previous_instance_died_uncleanly`, prints the gate commands. It never drives an app by itself.
3. `policy.py` stays Owner-edited; an agent may propose a target, never grant one.
4. Register in `vault/liveness/reachability_registry.json` and run `python modules/liveness/reachability.py`.
5. DONE gate `tools/test_cu.py`: `test_no_bypass` plus the non-launching halves of G4 (hotkey and watchdog against the probe window). The app and game gates stay manual.

**Constraints that apply when it is done:** HR-001 (writing under `~/.claude`) and the Liveness Standard are Owner steps, not waived.
Open defect carried in: one supervisor exit was never explained (now logged as `previous_instance_died_uncleanly` plus `logs/supervisor.fault`).

**Activation criterion:** the Two Builders spike (or another project) needs `cu` a SECOND time, or the Owner says integrate. Estimate: about half a day.

---

## D36 -- ctx-rent-obs tranche 3 carry-over: top-level boot floor (Owner "añade todo lo pendiente al backlog", 2026-10-26)

State: t3 W8-W11 plus the C3c/C3d scratch extension are done and committed (receipt `vault/programs/ctx-rent-obs/STATUS.md`,
last commit 2803cf6a). Findings: `b3/B3.md`, `b3/PROPOSAL.md`, `b3/contracts/`. Metered about 10.03M against a 10.4M chat ceiling.

**Pending, in order:**
1. **Ledger.** Confirm the t3 packet approval (`approve ctx-rent-obs only`) and the 7.0M / +3.5M ceilings exist in the ledger; they were
   given in chat only. Then book the spend with `goal-settle --goal ctx-rent-obs --measured <pane tokens>`, pane 242e49b5 =
   9,264,721 at the last meter; the probe sessions (C3a 313,944; C3c/C3d 453,082) count separately. Settle before opening any successor lease.
2. **Counterbalanced rerun of C3c/C3d** from a FRESH pane (this pane cost ~120K per call). Control run twice per repo, arm order swapped,
   rules isolated by also removing the live rules path, not only the scratch copy (census showed 16 vs 9 rule-like sources). New contract
   committed before any probe; needs a new ceiling (estimate 1.5-2.5M in a fresh pane).
3. **Owner picks PROPOSAL rows.** Rows 1-3 (agent listing, rules, MEMORY.md) are ESTIMATE until step 2; row 4 (skill listing, 6.0K measured)
   must not be applied as a blanket `--disable-slash-commands`. Applying any row touches `~/.claude` (HR-001) and is a separate tranche.
4. **Unattributed half of the floor** (54.8K per session, 49.7%). C3a shows the chars/3.6 estimator overstated one source by ~0.72x, so the
   remainder is larger than stated. Needs a probe-based tool-schema attribution (the Agent tool description lists agent types).
5. **C3b re-check:** no `claude --help` flag removes the agent listing (2026-10-26). Re-read the help after a binary update.

**Constraints:** the observation tranche forbade settings, hooks, rules, CLAUDE.md and MEMORY.md edits. A C3 contract is never edited after
its data is read.

**Activation criterion:** the Owner says continue, or a floor regression gate run shows the top-level floor above 120K.


---

## D37 -- Cognitive Economics datasets: systems proposed but not built, and open items (Owner, 2026-10-26: "sí, haz ambos")

Source: full reads of the 15 datasets of `Dataset CPP Context Intelligence Fabric.zip` (digests in
`vault/programs/cognitive-economy/datasets-digest-2026-10-26/`, commit 8311c3846) plus a gap scan of
`a5/inputs/dataset-dws-optimization-1.md` (that one was already dispositioned: `a5/LEDGER.md`, 265 rows, OMITTED 0).

**Evidence class: LEADS.** Everything below comes from model digests and repo greps by subagents. No line was re-verified against
the source datasets, and "ABSENT" rests on code-folder greps with partial plan/vault coverage. Verify the named line in the dataset
and re-run the greps before acting on any row.

**Count (subagent reading, N=41 named systems):** BUILT 14, PARTIAL 9, SPEC_ONLY 7, ABSENT 11. Most of the named components already
exist (mainly the Cognitive Deflation Closure programme CDC C1-C12, `vault/programs/cdc/`: semantic breaker, Model-Call Firewall at
the Agent/Task spawn edge, effect system, Cognitive CI, derivation store, Safe-to-Forget, fences and leases, AgentSpec, trace mining
and PGO, route admission, Cognitive GC). What is missing is mostly the high-concept layer below.

### A. Systems not built (ranked by how many datasets propose them; effort S/M/L)
1. **Mission Compiler / Mission IR** (8 datasets: tok18, ce_gen1gen2, tenant-a, skyparty_opt/spawn, gsdx_edd, recon_factory, orca_dws). Backing
   number: EDD Phase 1 5.76M compiled vs 32.06M old grammar, n=1 scan phase only (gsdx_edd L88). `mission_ir`, `work_ir`, `gsd_compile`,
   `gsd_dossier`: 0 code hits (inventory of 10-09 says they live only on the cost-collapse branch, not searched). L.
2. **Full Context MMU / Resident Context Admission Gate / page-fault family** (6; gap scan P1-16..18, P2-22..26, P3-28..39 DEFER owner "none").
   Resident floor is 44-49% of context (tok18 L11365). Counter-evidence: Gen1 MMU variants were falsified (ksr_kme_opt L6554). Only
   ContextImage packets exist. L.
3. **Read-depth K0-K4 / Semantic Read Barrier / UCRE read elimination** (5). Counter-evidence: raw re-reads only 1.88-2.4% (ce_gen1gen2
   l104), so the ceiling is low; only the first rung exists (`ccr-v2-addendum-2026-10-11.md:36`). `read_barrier`, `read_depth`: 0 hits. M.
4. **Decision Extinction Rate / role extinction** (5). Spec only (`cognitive-deflation-closure-MASTER-PLAN-2026-10-10.md:106`). M.
5. **Closeout fault runner** (NOVELTY / PROOF / REALITY / AUTHORITY faults, 5-14M green path) (3). Closeout code exists, the fault
   taxonomy has 0 hits. Backing: A-G1 spent 3.76M vs 1.9M target (gsdx_edd L344-376). M.
6. **Belady oracle on historical traces** (4), to bound the headroom of any residency policy. One plan hit, no code. M.
7. **Irreducible Cognition Certificate / Irreducibility Registry** (4). `Irreducible Cognition`: 0 hits. M.
8. **Activation precision/recall, Critical Context Recall** (3), no thresholds anywhere in the datasets. M.
9. **Economic Diff per commit** (3). `cognitive_ci` is a release gate, not a per-commit diff. S.
10. **Output Budget Governor CO-11** (July scan GAP-REAL, `COGNITIVE_OS_INDEX.md:169`, "approved, deferred, not built"). No backlog row until now. S-M.
11. **Memory ROI ledger** (3). The derivation store exists; `memory roi`: 0 hits. S.
12. **Cognitive MVCC/SSA** (3) and **Cognitive ISA / 11 syscalls** (3). The ISA case is weak: mechanical calls are only 3-6% of calls
    (tok18 L11248). L each.
13. **Zero Repeated Transport ladder ZRT-0..9** (2; selective_semantic L12181-12219). Plans only. S-M.
14. **Global Token Constitution / CROS control plane** (4). 0 hits; doctrine is split across hard rules. M.
15. **Truth lattice** (`deferred-backlog.md:770`) and **Token NPV** (only ROIC inside `cognitive_pgo`). S each.

**Explicit do-not-build (datasets' own conclusion, measured):** Model-Call Admission for mechanical calls (3-6% of calls, below the
10% bar: skyparty_spawn L244). Do not reopen without a new measurement.

### B. Partial systems to finish
`UNACCOUNTED_ORIGINAL_OBLIGATION` (scope conservation, 8 dispositions): dispositions exist in `tools/a5_ledger.py` and
`gsd_x/mission/obligation.py`, the compile-fail code has 0 hits. Carry-cost rotation formula (`ccr_carry_fit.py`, unverified).
Continuation compiler (`ccr_continuation.py`). Token Rent Ledger (`ccr_reread_audit.py` plus ctx-rent-obs, see D36).

### C. Measurements and re-runs the gap scan found unopened
1. **Tool-schema share of the first-call floor** (`COUNTERFACTUAL.md:38` UNKNOWN). Links to D36 step 4 (unattributed half of the floor). S.
2. **242 semantic-CSE candidate groups** (`COUNTERFACTUAL.md:37`): canary on 30 groups, go above 3% (the Gen1 materiality line). S/M.
3. **Architecture-cost cluster** (P1-58, P2-41..49): radius budgets, token-aware API. Needs per-file attribution first; refactor one top-5-by-read-burden file as canary. M.
4. **CO-14 Dependent Register regeneration producer** (deliberately unbuilt, `cognitive_os_14_residency_jurisdiction.md:114-115`). S.
5. **CO-13 re-run**: its numbers come from one installation on one date, depth ladder inverted at 880 `full` vs 4 `discovery`. S.
6. Smaller DEFER-owner-none rows: model ensemble only where information value justifies it (P2-59); information QoS classes (P3-44). One line each.

### D. Open items the datasets leave unresolved (leads, line numbers are the digests')
- tok18 L13783-13800: six unanswered Owner questions on Gen3 T2; T2-0 redesign proposed, not executed (L14612-14758); repair
  amplification and known-work share UNKNOWN (L13642-13644); the 589M remaining baseline has no derivation on disk (L13653).
- "Known repeating work" is the only unmeasured route to 60-80% savings (ce_gen1gen2 l399; tok18 L13498). Measuring it is the decision point for most of A.
- tenant-a: the recompile gate and its numbers were never produced; WU-G2b closeout measurements never reported.
- sidecar: the state compiler ignores `renew_mission` (RESUMPTION.md went stale); a renewal must propagate atomically to durable
  state, attribution, continuation and resume. 20 BLOCKED_HUMAN claims, perhaps ~7 truly human.
- ksr_kme_opt: a ~60K first-call block unexplained (39.5% of KSR context); gen2's 150M budget has no unit field and is suspended
  (L6910); a BLOCKED mission could silently renew and relaunch the old architecture (L7413).
- cif L14220-14545: the "95% Token Reduction" doctrine is an unreproduced hypothesis; three deltas (compression, memory growth,
  doctrine install) must be reported separately.
- recon_factory L4584+: cites "el corpus" and TOK-18 as sources of many ideas; that corpus is not in the datasets, provenance unverified.

**Constraints:** Context-economy measurements here are processed tokens, not billed; cache reads dominate (97-99% across KSR, CW Ops,
ODR). Combined measured levers cap at 34-56% in the datasets' own account.

**Activation criterion:** the Owner picks a row, or the "known repeating work" measurement (C.1/D) is funded. Recommended order:
C.1 tool-schema share (cheap, closes the floor question from D36), then A.3/A.4/A.6 as measurements before any build.


---

## D38 -- Expansion of the Cognitive Economics work: verification, measurement and housekeeping (Owner, 2026-10-26: "añade todo al backlog, absolutamente todo")

Companion to D36 (t3 carry-over) and D37 (systems the datasets propose). Everything the 2026-10-26 session proposed or found that
is not already a row there. Evidence class of every row: PROPOSAL (nothing here has been run).

### A. Verify what was read (do this before building anything from D37)
1. **Audit the digests against the source datasets.** D37 rests on model digests that no second reader has checked. An independent
   agent samples ~40 numeric claims (most-cited first: EDD 5.76M vs 32.06M, re-reads 1.88-2.4%, cache reads 97.7%, A-G1 3.76M vs 1.9M,
   34-56% lever cap, 242 CSE groups, 54.8K unattributed) and checks the cited line in the zip's file; record CONFIRMED / CHANGED /
   NOT FOUND per claim in `vault/programs/cognitive-economy/datasets-digest-2026-10-26/AUDIT.md`. Est. 0.5-1M tokens, Sonnet.
   Activation: before any D37 row is accepted for a build.
2. **Re-run the D37 "absent" greps with full plan/vault coverage.** The systems cross-check used code-folder greps with partial
   plan and vault coverage; search the cost-collapse branch (`gsd_compile`, `gsd_dossier`) and `~/.claude/hooks`, which it did not read. S.
3. **Verify two digest-level unknowns:** the CIF lines 14220-14545 "95% Token Reduction" doctrine and `recon_factory` L4584+ references
   to "el corpus", whose provenance is not in the datasets. S.

### B. Measure (ordered by cost; each closes a named UNKNOWN)
1. **Known repeating work** (the only route the datasets leave to 60-80%; unmeasured). Mine the transcript corpus with
   `tools/a5_trace.py` for repeated identical read targets plus identical next-3 tool sequences across sessions, then canary 30 groups for
   identical derivation; go above 3%. Subsumes D37 C.2 (242 CSE groups). Est. 1-2M.
2. **Tool-schema share of the first-call floor** (D37 C.1; closes D36 step 4). Probe pair with the Agent tool's agent-type list changed.
   Est. ~0.3M.
3. **Counterbalanced C3c/C3d rerun** (D36 step 2): control twice per repo, arm order swapped, live rules path isolated too. 1.5-2.5M, fresh pane.
4. **Estimator calibration.** C3a measured the chars/3.6 estimator 0.72x too high for one source; measure the factor for agents, rules and
   MEMORY.md, and record it in `context_floor_census.py` output as a per-source caveat instead of a constant. S.
5. **Organic vs headless floor gap** (organic 110K vs probe 70-86K): find what the 25-40K difference is made of (resident session
   context, hooks, settings, skills). Needed before any probe delta is quoted as an organic saving. M.

### C. Read what the first gap scan did not reach
1. `vault/knowledge_base/cognitive_os/cognitive_os_00..08, 10, 12, 13` bodies (only the index and CO-09/CO-14 excerpts were read).
2. `a5/inputs/dataset-dws-optimization-1.md` lines 3542-5914 (covered only through `a5/LEDGER.md`).
3. `vault/programs/cognitive-economy/ukdl-candidates.md`, `owner-bundle.md`, `ledger.json` and the MASTER-PLAN decisions, beyond greps.

### D. Reconcile the datasets with each other
One synthesis page, `wiki/syntheses/`, listing where datasets contradict and which evidence the repo currently favours:
CIF "quality > quantity > minimization" (l1363) vs TOK-18 target under 100-150M; the "95% reduction" doctrine vs the measured 34-56% cap;
SkyParty "kill-shot" cap vs the 124M plan; Gen1 falsified levers (proof reuse 0.50%, tool filtering 2.67%) vs the Gen2 reading of them as
conditional theorems with reopen triggers. Follow `wiki/CLAUDE.md` (citations with commit hash, a Disagreements section). S/M.

### E. Housekeeping found this session
1. **Unbooked agent spend:** the 15-dataset reads and the two scans used ~2.56M subagent tokens (sum of the 9 agents' `subagent_tokens` usage notices: 156,599 + 365,160 + 319,743 +
   332,104 + 330,933 + 324,745 + 291,484 + 255,921 + 181,339; not `session_tokens`, so it may exclude cache reads and understate processed tokens;
   measure from their transcripts before booking); book with the t3 spend in D36 step 1, separately from the pane.
2. **Stale loose copies in Downloads:** `Dataset CPP KSR + KME Optimization 1.md` (114 KB) and `Dataset CPP SkyParty Optimization 1.md` (119 KB) are
   older than the zip's (201 KB / 199 KB) and are not what the Owner's phone listing shows. Do not delete; mark the zip as canonical in the README (done) and ask the Owner before removing the loose files.
3. **Two guard behaviours seen while dispatching agents** (candidates for `governance/KNOWN_FALSE_POSITIVES.md`, Owner's standing
   obligation to record a false positive the same session): (a) the cognitive-admission duplicate guard refused an identical prompt
   whose first dispatch had been blocked by the AGENT-SOLO guard and so never ran; (b) the AGENT-SOLO guard blocked an Agent call
   because a different session dispatched an agent 14.6 s earlier. Neither is a defect in the work; both cost a retry.
4. **Mojibake in sources:** `ksr_kme_opt` and `skyparty_opt` datasets are partly UTF-8 read as Latin-1. If they are ever re-ingested, repair the encoding first.
5. **Other datasets in Downloads** (many more `Dataset*` and dataset-family files, ~70 matched by name: KobiiCraft, KME suite, Wii, CommonWealth, GSD X 34k funciones,
   PP_DATASET_20260531...) were not scoped: they are not Cognitive Economics. Listed so the choice is explicit, not forgotten.

**Activation criterion:** the Owner names a row, or A.1 is funded (it gates trust in D37). Recommended order: A.1, B.1, B.2, then D.

---

## D39 -- Index of `vault/backlog/` (Owner 2026-10-27: "une todos los backlogs a deferred-backlog")

This file is the single entry point. The items below keep their own files, because about 20 documents link to those paths
(receipts, knowledge-base indexes, wiki/raw) and the cp50 `.patch` files cannot be inlined. Each row is a pointer: the
title is the file's own heading, and status was **not** re-verified on 2026-10-27 unless the row says otherwise. Before
acting on one, read the file and check its state against the repo.

**Waiting on laptop RAM (verified 2026-10-26/27):**
- `2026-10-25_uek-phase13-e4-canary.md` -- UEK Phase 13 (E4 canary, goal ccr). Chain unparked in ccr/v5 `b6bfc54a`;
  E4b2 auto-arms at >=4.5 GB free on two samples (1.7 GB at 10:21 on 2026-10-26). Pending list in the file.
- `2026-10-26_ccr-a2-laptop-closeout.md` -- CCR-NEXT A2 laptop close-out, waiting on RAM.
- `2026-10-27_ccr-a2-landing-remaining.md` -- CCR-NEXT A2: everything still open after the first two landings. 112 commits of the CCR line resolved on scratch branch `ccr-land-scratch` (0409d7ee3), regression not finished (2 suites red, 8 never ran), release smoke (HR-2), accounting checks. Supersedes the step list of the 10-26 close-out above.
- `2026-10-26_gsdx-factory-2-ram-gated.md` -- GSDX factory-2 work gated on free RAM.

**Missions and programmes (remaining work):**
- `2026-10-29_d21-ksr-remaining.md` -- D21 / recon fabric after TC3 and the KSR lane. Open items: re-split the 6 FLAGS_SPLIT KSR objects (652 matches), a KSR search lane (9,941 near-misses), deeper search on 2 motion near-misses, the 10499/v6 lane, the campaign at sd8, 2 XF_ERROR, 2,858 NO_TARGET, a byte-identity map, the Scope A decision, certify speed. Debt: push of 10 unpushed GEX44 commits, 30 MB of evidence, `campaign --help`.
- `2026-10-17_ccr-vm-t0-hallazgos-y-pendiente.md` -- CCR boundary CWS (goal ccr-vm): T0A findings and what remains.
- `2026-10-10_cp50-c2-remaining.md` -- CP50 C2 (recon-factory Phase 7). Patches beside it:
  `2026-10-10_cp50-c2a-fix.patch`, `2026-10-10_cp50-c2a-partial.patch`, `2026-10-10_cp50-c2b-phase7.patch`,
  `2026-10-11_cp50-c2b-fix.patch`, `2026-10-11_cp50-c2c-fix.patch`.
- `2026-10-10_ce-a4-remaining.md` -- CE Amendment A4 (estate rearm), parked by the Owner.
- `2026-10-10_ce-lifecycle-remaining-mission.md` -- ce-a3 / lifecycle control-plane mission.
- `2026-10-10_ce-lifecycle-v3-remaining.md` -- ce-lifecycle-v3 mission.
- `2026-10-10_ce-unify-remaining.md` -- ce-unify mission.
- `2026-10-10_caa-wake-t3-residual.md` -- caa-wake chain residual after W1R-2R (goal caa-wake-t3).
- `2026-09-27_mission-supervisor-blocked.md` -- mission supervisor: 48 workers, zero work (m-66ebaaa0324e lineage).
- `2026-10-31_ce-a3b-r-v2-milestone-blocked.md` -- ce-a3b-r v2 milestone, blocked on a spent goal (9,533,534 of 8,600,000). Also: the overwritten worktree RESUMPTION_FILE (old body at `8fb014fe`), the `/cpp-compound` 7+8 blocker, cap overshoot, budget-hook ETIMEDOUT, blind-overwrite allow-list. See D40.

**Design and absorption:**
- `2026-10-10_animejs-design-absorption.md` -- **BCAP-2 Phase 4: PARTIALLY_PROVEN 2026-11-19 (21 capability rows, VP-AJS-001..003; browser-real LAPTOP)** absorb Anime.js into PP Design.
- `2026-10-02_cdio-modern-saas-styles.md` -- **BCAP-2 Phase 6: SCAN ONLY 2026-11-19 (no implementation; style 3 awaits an Owner decision, see bcap2 STATE.md)** CDIO: three modern SaaS styles.
- `2026-07-06_cognitive-os-vdepth-expansion.md` -- Cognitive OS V-DEPTH expansion to 2500 words/Part.
- `2026-07-01_parallel-mesh-deferred.md` -- Parallel Mesh deferred systems.
- `2026-10-21_cdio-brand-identity-logo-absorption.md` -- **BCAP-2 Phase 7: PARTIALLY_PROVEN 2026-11-19 (ccf asset/readiness gate BR-01..16, 71 PASS; upstream repos unfetched, see vault/programs/bcap-2/brand/REUSE_LEDGER.md)** CDIO Brand Identity & Logos: evidence-gated GitHub absorption. Imported from `origin/main` 2026-10-31 (blob-identical). See D41.
- `2026-10-30_cdio-21-design-resources-universal-absorption.md` -- **BCAP-2 Phase 8: PARTIALLY_PROVEN 2026-11-19 (Workstream A source-intake slice: 21/21 registered, rights gate, 13 of 36 V-D21 scenarios driven; no network, B-H not started); campaign B 2026-11-21: 36/36 scenarios driven, live_verified 21/21, 8 denominators OBSERVED; still PARTIALLY_PROVEN)** CDIO Backlog: universal absorption of the 21 design resources (six screenshots), 36 falsification gates. Imported from `origin/main` 2026-10-31. See D41.
- `2026-10-13_synsation-ux-patterns-absorption.md` -- absorb Synsation UX interaction patterns into PP Design. **BCAP-2 Phase 5: PARTIALLY_PROVEN 2026-11-19** (UX-01..20 dispositioned; waiting/disabled/hit-target checkers; browser-real LAPTOP). Imported from `origin/main` 2026-10-31. See D41.
- `2026-10-31_orca-relay-design-captures.md` -- 65 design/UX/visual captures from other projects in the Orca relay (Tenant A Quickie's World, Tenant C Legal Academy, KobiiCraft/CW Ops visual realism, KSR, Rail demo). None names CDIO literally. See D41.
- `2026-10-31_github-issues-design-cdio.md` -- GitHub issues verbatim: TUA-X #4-#10 (CDIO named in #4, #6, #8, #10) + claude-power-pack #5. See D41.

**Engineering absorption (imported from `origin/main` 2026-10-31, see D41):**
- `2026-10-11_addyosmani-agent-skills-selective-absorption.md` -- **BCAP-2 Phase 3: PARTIALLY_PROVEN 2026-11-19 (constraint non-weakening slice, gate tools/test_bcap2_agsk.py; dispositions in vault/programs/bcap-2/agsk/)** CPP-AGSK-001: universal agent skills absorption & engineering baseline elevation.
- `2026-10-11_diagnosing-bugs-causal-proof-ratchet.md` -- CPP-DBG-001: evidence-driven bug diagnosis & causal proof ratchet. **PARTIALLY_PROVEN 2026-11-19 (BCAP-2 P1; gate tools/test_bcap2_dbg.py 37/0; residuals in vault/programs/bcap-2/dbg/REUSE_LEDGER.md)**
- `2026-10-11_ruflo-security-absorption-sovereign-updates.md` -- CPP-RUFLO-001: secure Ruflo absorption, hardening & sovereign upstream updates. **BCAP-2 Phase 9: PARTIALLY_PROVEN (2026-11-19)** -- CPP-owned HOLD controls + inert sandbox install; activation refused; ledger vault/programs/bcap-2/ruflo/REUSE_LEDGER.md.
- `2026-10-11_tdd-evidence-first-vertical-slice-ratchet.md` -- CPP-TDD-001: evidence-first TDD & behavioral verification ratchet. **PARTIALLY_PROVEN 2026-11-19 (BCAP-2 P2; gate tools/test_bcap2_tdd.py 65/0 with BCAP2_TDD_PYTHON; residuals in vault/programs/bcap-2/tdd/REUSE_LEDGER.md)**

**Orca relay (all 452 ChatGPT captures, collected and acked 2026-10-31, see D41):**
- `2026-10-31_orca-relay-other-captures.md` -- 166 captures of other projects (Orca X, Rail, KobiiCraft, Tenant A, KSR, CW Ops, Tenant C); durable copy, route to their own backlogs.
- `2026-10-31_orca-relay-cpp-captures.md` -- 221 Claude Power Pack + GSD X Reconstruction Fabric captures (2026-10-05 UCR-CIF/ARCIF/AutoResearch; 10-10 Autonomous Mission Fabric, Semantic Control, Cognitive Architecture, GSD X REA/Procedure/Intervention; 10-11 SSM/Context Compiler/UTVM).

**Tokens, cost and session delivery:**
- `2026-10-03_token-economy-wave2.md` -- token economy, wave 2.
- `2026-10-03_handoff-harvest.md` -- harvest of pending handoffs.
- `2026-10-02_weekly-limit-burn-followups.md` -- follow-ups of the weekly-limit incident.
- `2026-09-23_autocompact-withdrawal-race.md` -- `/compact` delivery: the withdrawal race.
- `2026-06-30_costgate-weeklyburn-slow.md` -- cost_gate.weekly_burn takes 13.6 s.

**Out of scope of a past slice:**
- `2026-09-23_torre-universal-out-of-scope.md` -- Torre Universal, outside the PERSISTENT_STATE slice.

**Rule from here on:** a new backlog item goes in this file as a `D<n>` entry. A long one may keep its own file under
`vault/backlog/`, but it gets a row in this index in the same commit.

**Activation criterion:** per row, as written in its file. Next step for the index itself: when a row is confirmed done
or obsolete, mark it here with the commit that closed it.

## D40 -- ce-a3b-r: v2 milestone blocked on the goal budget, plus what the stall exposed (Owner 2026-10-31: "ponlo tambien en deferred backlog")

Full item list: `vault/backlog/2026-10-31_ce-a3b-r-v2-milestone-blocked.md`. Worktree `C:\Users\User\Apps\pp-ce-a3b-r`.

- **First:** the worktree `RESUMPTION_FILE.md` was overwritten (uncommitted, +20 / -356). The old body is intact at
  `8fb014fe`. Merge it back under the new v2 block before anything commits that file.
- **Owner decision:** a successor goal id for the milestone (`subelo 70M <goal>`), or close `ce-a3b-r`.
- **Then:** `/gsd-new-milestone` + `/gsd-autonomous` with the approved v2 scope (chain-deadline instrument, reap path,
  `continuation_transport` delivery, 5 mirror DRIFT pairs). The `/cpp-compound` 7+8 fix is excluded.
- **Open defects:** `/cpp-compound` 7+8 blocked by an abandoned change in `tools/compound_unattended.py`; goal cap
  overshot by ~933k (10.8 %); budget hook ETIMEDOUT on PowerShell; the closeout allow-list permits a blind overwrite.

**Activation criterion:** the Owner gives a goal id, or anyone is about to commit in `pp-ce-a3b-r`, whichever comes first.

## D41 -- Every backlog seen on 2026-10-31: Orca relay, GitHub issues, and `main`-only backlog files (Owner 2026-10-31: "quiero que añadas absolutamente todos los backlogs que hemos visto al backlog de claude power pack")

Six new files plus seven imported ones, all indexed under D39. Nothing below has been started or checked against the repo.

- **Orca relay (VPS), collected 2026-10-31 (Owner: "recogelas todas y haz commit").** Source:
  `infinity_mie_prod.orca_intent_relay` in the `infinityops_postgres_prod` container on 204.168.166.63. 452 captures
  from 2026-10-05 to 2026-10-31; Orca had pulled none. All 452 now live in three files, partitioned by relay `id` (each
  in exactly one): `2026-10-31_orca-relay-cpp-captures.md` (221: 161 Claude Power Pack + 60 GSD X),
  `2026-10-31_orca-relay-design-captures.md` (65 design/UX/visual rows from other projects) and
  `2026-10-31_orca-relay-other-captures.md` (166 remaining rows of other projects: Orca X 46, Rail 36, KobiiCraft Post
  Launch 34, Tenant A 18, KSR 14, CW Ops 8, Tenant C 7, others 3).
  - **Acked:** all 452 via `InfinityMie.OrcaRelay.ack/3` (the module's own operation, through release `rpc`, batches of
    100), outcome `ingested`, `acked_by = owner-cli:cpp-backlog-import-20261031`. Read back from the DB: 452 total,
    0 unacked, 452 acked by the import. The relay is empty again (cap 500).
  - **Consequence:** the purge job nulls the relay text 24 h after the ack and deletes the rows 7 days after it. From
    then on these backlog files are the only copy of the text, apart from the backup below.
  - **Backup before the ack (PR-7):** `/home/kobicraft/backups/orca_intent_relay_pre_ack_20261031.sql` on the VPS, 424,185
    bytes, sha256 `a0401bd358393165d0779369bacf8513706d9488069524bf741d325e571f016f`. It covers
    `orca_intent_relay` + `session_backlog_items` + `session_backlog_item_events`, and has 452 relay rows (matching the DB
    count at dump time).
  - **Ownership note:** the ack ran outside the HTTP relay-owner check (`owner_check`), so the bound Orca installation
    did not perform it. If Orca later pulls, it gets nothing for these ids. That is intended: they were ingested here.
- **GitHub issues.** `2026-10-31_github-issues-design-cdio.md`: TUA-X #4-#10 and claude-power-pack #5, bodies verbatim
  via `gh` (the GitHub MCP returned 401). CDIO-owned work is TUA-X #4 (visual 10/10, render QA, >=3 distinct PDP
  presentations); #6, #8 and #10 defer to CDIO / #4.
- **`main`-only backlog files.** Seven files existed on `origin/main` `vault/backlog/` but not on this branch, and had no
  index row on either side. Copied blob-identical (`git hash-object` = `origin/main` blob): the two CDIO files
  (brand identity & logos 10-21, 21 design resources 10-30), Synsation UX patterns, and CPP-AGSK/DBG/RUFLO/TDD-001.
- **Not exported:** Orca X's own local backlog (`C:\Users\User\Apps\orca-*-wt`, `docs/reference/universal-backlog.md`);
  the search there was killed by Claude Code because the host was low on RAM.

**Routed 2026-11-01 (Owner: "reparte las capturas de otros proyectos a sus propios backlogs").** All 231 non-Power-Pack
captures (166 + 65) now also live in their own repos, one new untracked file each, verbatim with relay ids
(`route_projects.py`: every non-PP id in exactly one destination). Not committed in those repos, and no existing index
there was edited:

| Project tags | Items | File (under `C:\Users\User\Desktop\Cursor Projects\`) |
|---|---:|---|
| CommonWealth Ops, CW Ops | 11 | `TUA-X\docs\backlog\2026-11-01_orca-relay-captures.md` (merge into `docs/BACKLOG.md`) |
| Tenant C | 20 | `Tenant C\vault\backlog\2026-11-01_orca-relay-captures.md` |
| InfinityOps | 1 | `InfinityOps\vault\backlog\2026-11-01_orca-relay-captures.md` |
| Tenant A | 34 | `InfinityOps\17_Businesses\Tenant A\docs\plans\2026-11-01_orca-relay-captures.md` |
| InfinityOps Rail Division | 44 | `InfinityOps Rail Division\vault\backlog\2026-11-01_orca-relay-captures.md` |
| KobiiCraft — Post Launch, KobiiCraft, KobiCraft | 42 | `Minecraft Projects\KobiiCraft Workspace\KobiiCraft Core Files\vault\plans\2026-11-01_orca-relay-post-launch-backlog.md` (triage P1-P3 per `JUNE_11_BACKLOG_TRIAGE_RULES.md`) |
| KobiiSports Resort | 22 | `Wii Projects\KobiiSports Resort\CursorProjects\backlog\2026-11-01_orca-relay-captures.md` (Owner STOP 2026-10-01 holds) |
| LEGO Two Builders, + the `Orca X / KobiiCraft` row (its text is Two Builders) | 5 | `Wii Projects\LEGO-SW-Two-Builders\vault\backlog\2026-11-01_orca-relay-captures.md` |
| Orca X | 52 | `Vibe Coding Projects\Orca X\docs\backlog\2026-11-01_orca-relay-captures.md`. **Git-ignored by design** (`.gitignore:92` `docs/**`: local-only planning docs), so it is on disk but never versioned |

**First action:** triage the Power Pack items by SDD-OS tier. Most relay items are ChatGPT-dictated epics, so verify
premises (HR-PREMISE-001) before acting on any. The other projects triage their own file.

**Activation criterion:** any CDIO / design work starts, or a project named in the relay files opens its backlog,
whichever comes first.

# Added 2026-11-16 -- disk full again (Owner: "anade la opcion 1 al backlog y que se active cuando cierre cursor")

## D42 -- Cursor snapshot packs refill C: after every Cursor start

**Finding (measured 2026-11-16 15:10-15:20):** `%APPDATA%\Cursor\snapshots\codebases` + `stores` held 34 GB, all
written since 14:34 (Cursor start). They are git packs of `claude-power-pack` (`roots\claude-power-pack-2cc1456d`), ~4,45 GB
per codebase. 6 of 31 codebase dirs were full and 23 were empty, so ~100 GB more was possible. Free space was falling
~45 MB/s. Writer: the Cursor utility process `node.mojom.NodeService`. Hypothesis, not verified: Cursor wipes the
snapshots on restart and rebuilds them, which explains the 0,4 GB -> 76 GB -> falling cycle.

**Armed action (option 1):** `tools/cursor_snapshot_purge_on_close.ps1` runs detached, polls every 30 s and, once no
`Cursor.exe` is alive (10 s debounce, re-checked before each delete), deletes `snapshots\codebases` and `snapshots\stores`.
It logs the measured free-space delta to `%LOCALAPPDATA%\cursor-snapshot-purge.log`, then exits. It is single-instance,
caps out at 168 h, and never touches `state`/`roots` or `~/.claude`.

**Still open (root cause):** find the Cursor setting or ignore file that limits the snapshot scope. The baseline marker
carries `ignore_config_hash`, so a `.cursorignore` excluding heavy dirs may shrink each pack. This is unverified.
Measure the pack size before and after.

**Activation criterion:** Cursor is closed (the watcher fires on its own), or free space on C: drops below 20 GB again.
**Update 2026-11-18 (first real close):** the detached watcher started from a Cursor terminal died when Cursor closed. It
never logged a purge, because Cursor kills its process tree. Observed instead: Cursor itself emptied `snapshots\codebases`
on restart (free 1,38 -> 60,37 GB), but `snapshots\stores` survived (16,9 GB, files from 15:52, before the 16:44 start).
Re-armed as Scheduled Task `CursorSnapshotPurgeOnClose` (at logon, `wscript.exe hidden_launch.vbs ... -Loop`, one purge
per close). It is outside Cursor's tree: parent `wscript.exe`, PID 33008 at 16:54:47. The purge branch is still unexercised.
Verify on the next close with the `purge done` line in the log. Remove: `Unregister-ScheduledTask CursorSnapshotPurgeOnClose`.
**Root-cause investigation 2026-11-18 (falsifies the .cursorignore idea):** 9 repos are snapshotted (`roots`: GEO-audit
15922 entries, KobiiCraft 13794, PP 9874, TUA-X 8671, Tenant C 1306, ...) into ONE store, `stores\49bcc1e0...`. Parsing its
`.idx` files (scratch `pack_dup.py`): 35 packs, 360231 objects, 66192 unique, **5.4x duplication**. The last two packs share
only 33%. The store grew 16.9 -> 18.06 GB during the investigation. The largest blob is 14 MB, so no single fat file exists
and an ignore file cannot fix the growth. The writer code is `cursor-agent-host` (`snapshotProvider`, behind
`checkFeatureGate`, i.e. server-side flags). No user setting to disable it was found. Remaining levers: purge on close
(armed), fewer repos open in Cursor at once, report to Cursor with these numbers.
**Update 2026-11-18 17:07 (Owner "y" to options 3+4):** the watcher now also raises a Windows toast while Cursor is open
when C: free < 15 GB, once per crossing, re-armed > 20 GB. `-TestToast` was verified: log line `toast shown` at 17:05:48.
Restart gotcha: `Stop-ScheduledTask` kills `wscript` but NOT the child `powershell`. The old instance kept the mutex and
the new code exited with "another watcher already running". Kill the powershell child by command line, then
`Start-ScheduledTask`. Live: PID 22652, `loop=True warn<15 rearm>20`. Bug report for Cursor drafted in session (option 3).
**Root cause corrected 2026-11-18 17:20 (Owner asked "could it be one of my extensions?"):** a byte-scan of 10331
js/node/exe/dll/wasm files in the Cursor install + `~/.cursor/extensions` for the format string `index_entry_count`
found it in ONE file only: built-in `cursor-retrieval\node_modules\@anysphere\file-service\file_service.win32-x64-msvc.node`.
Zero hits in user extensions; the same scan found the positive, so the "no" is a real negative. The writer is Cursor's
local repo indexing, not the agent host as stated earlier. The governing setting is
`cursor.general.indexRepositoriesForInstantGrep` (default true, "Automatically index repositories locally to speed up
Grep searches... Reload the window after changing"). Set to `false` in `%APPDATA%\Cursor\User\settings.json` (backup
`settings.json.bak-20261118-indexing`). Takes effect after a reload or restart. Still to verify: `snapshots\stores` stops
growing after the restart.
**Second setting + timeline 2026-11-18 18:xx:** `snapshots\state\state.db` holds `h_commit` (28755 commits, 26
codebases, all `done`) + `h_ref`, i.e. git-HISTORY indexing. That is `cursor.general.gitGraphIndexing` (enum, default
"default" = server decides; "Index your git history... stored locally"). Set to "disabled" next to
`indexRepositoriesForInstantGrep: false`. Both apply after a Cursor restart. Timeline: `snapshots\state` created
2026-06-04. `retry_after` 2026-11-12 18:34. Cursor 3.30.14 installed 2026-11-16 14:53 (first `instantGrepEnabled=true`
log line 14:49). Silent update again 2026-11-18 16:37. Claude transcripts hold 89 disk-full error matches from
2026-09-28 on, clustered 17-19 Oct, 3-6 Nov, 18 Nov 00-01h; the real-error vs mention split is pending (scan bybmxjfgy).
Cursor logs older than 2026-11-12 are rotated away, so the exact start cannot come from Cursor's side.
**Disk-full timeline, filtered (scratch `diskfull_scan.py`, 4805 jsonl since 2026-09-01; tool results only, code/regex
mentions excluded):** first genuine disk-full error **2026-11-03 19:10** (Claude Code warning "Free space on that
volume"), then 2026-11-04 11:59 (git fatal "No space left on device", Orca X), then 2026-11-18 00:51-01:32, 12:37 and 16:01.
The 2026-11-18 18:53 hits are this session's own scan (contamination). The raw Sep/Oct matches (28/09, 17-19/10) were
code and regex mentions, not errors. The 2026-11-16 0,4 GB state left no tool error, so the instrument is blind to
fills nobody hit. Cursor-side evidence starts 2026-11-12, so the link between the 3 Nov episode and Cursor is consistent
but unproven.
### D42 update 2026-11-18 20:15 -- second consumer: system-managed pagefile
- Free C: swung 39 -> 21 -> 34 GB in ~1 h with snapshots flat and no heavy IO writer.
- pagefile.sys allocated 36,190 MB (AutomaticManaged=True) on 31.3 GB RAM; commit 62.5/66.7 GB (Win32_OperatingSystem).
- Commit holders: claude x24 21.6 GB, Cursor x46 9.1 GB, node x25 5.2 GB, python x136 5.2 GB, uv x41 2.3 GB.
- Windows extends the pagefile on disk when commit nears the limit and releases it later: the swing fits, but no event log records it (probable, not proven).
- Fix options: fewer idle claude/python processes; or a fixed pagefile size (Owner decision, needs reboot).

### D42 update 2026-11-18 20:41 -- settings did NOT stop it
- Cursor restarted 20:24 with indexRepositoriesForInstantGrep=false + gitGraphIndexing=disabled (verified in settings.json).
- snapshots\codebases grew 0.25 -> 25.88 GB by 20:40 (28 dirs, ~4.30 GB each, each with refs/cursor/snapshots/head + secondary-index). Free 68.9 -> 35.7 GB in 16 min.
- Writers: 3 Cursor NodeService utility processes (10-15 MB/s each by IO counters; real rate higher).
- Watcher missed the restart (no 'purge done'): restart gap shorter than poll 30 s + debounce 10 s.
- The two settings are falsified as the off switch. Next: identify the feature that owns codebases (likely agent snapshots/checkpoints, not instant grep), or block the folder.

### D42 update 2026-11-18 20:55 -- what is in codebases
- 6 of 28 codebases are ~4.30 GB each, created 20:31-20:34; their secondary-index paths are ~/.claude (skills/claude-power-pack 44.8k paths, state/, cache/, projects/).
- Every window's 'Cursor Grep Service' log registers external watchers on ~/.claude (agents, commands, CLAUDE.md, plans, plugins, skills, history.jsonl, agent-memory): Cursor 3.x imports Claude Code config (glass.claude_code_import, claudeCodeSessionRegistry, importClaudeMarketplaces).
- ~/.claude is a git repo since 2026-10-11 (first commit 93f8339) -- Cursor's snapshotter treats it as a codebase; one copy per window, no dedupe.
- No settings.json key for this was found in the Cursor 3.30.14 bundle; the toggle (if any) is in the Settings UI.
- Not Wii projects: Wii Projects = 130 GB standing (LEGO build 74 GB of .wbfs from 2026-10-15/16) but 0 bytes written in 48 h.

### D42 update 2026-11-18 21:28 -- options 2+3 applied (Owner 'haz 2 y 3')
- (2) ~/.claude/.git moved to C:\Users\User\.claude-dotgit-backup-20261118 (fsck clean, 45 commits, HEAD 999f459). ~/.claude is no longer a git repo. Revert: Move-Item that folder back to ~/.claude/.git. Side effect: sessions can no longer commit plans/vault notes in ~/.claude.
- (3) icacls deny User:(OI)(CI)(WD,AD,WEA,WA) on %APPDATA%\Cursor\snapshots\codebases; probe write and mkdir both refused. Revert: icacls <dir> /remove:d User.
- Watcher now empties codebases/stores instead of deleting the folders (keeps the ACL); restarted as pid 26332.
- Pending proof: close Cursor, 'purge done' in log, reopen, codebases stays ~0 and free C: stops falling.

## D43 -- Ascension self-certifying loop: per-function ledger + method ladder + agent-written methods (Owner 2026-11-20: "yes, fine, add to the backlog, but research even deeper")
Origin: pane 5a77ca0e, answer to "most important systems for autonomy ... until everything's certified". Certification is a machine oracle (objdiff 100% / byte identity), so the loop needs a record of what was tried per function, not a planner inventing levers. Measured basis: LLM generations ~2 certs/1M tokens; 354M/week plan+judge overhead; 81 lane-hours/week day-cap parking; factory 8,687 fns in 12 min at 0 tokens (`vault/programs/ascension/factory/AUTONOMY-CAPABILITIES-2026-11-20.md`).
1. **Per-function ledger** (first; no behaviour change): every function of the 5 binaries; state UNLIFTED / LIFT_FAIL / NO_COMPILE(class) / NEAR(pct) / MATCH / CERT / ASM_KEPT; methods tried + result; size; masked body hash. Bytes-remaining report daily.
2. **Method ladder**, cheapest first, same oracle: cross-game/donor body transfer -> factory base/vs2 -> compile repair by error class -> flag arms -> permuter (>=90%) -> model worker on the residual with the function's history. 0-token steps apply via the F5 factory lane.
3. **Agent-written methods**: cluster residual by failure class; a cluster with no working method -> the agent writes a transform/tool, tested on a held-out sample; gain with 0 lost -> joins the ladder for every game; else the negative goes into the ledger.
4. **Yield-based budget**: tokens to the method with the highest certs per token now; stop a cluster on sustained zero yield; replaces day caps and most judging.
Limits: hand-written asm ends as ASM_KEPT (verified identical); functions >=256 B (68-80% of bytes) match 0-7% today, so no completion is promised.
Deep research (Owner same turn): `vault/programs/ascension/research/` (per-function failure atlas on GEX44 + external state of the art). Status: QUEUED.

### D42 update 2026-11-20 21:15 -- 1.05 GB free
- pagefile.sys grew to 51,979 MB (was 32-36 GB); commit 78.9/82.1 GB. claude.exe x22 = 29.8 GB commit (21 sessions, 0.8-1.9 GB each, some alive since 11-18 16:45); python x134 incl. server.py x50 and google_ads_mcp x30 (MCP servers duplicated per session).
- The codebases deny ACL was lost: Cursor deletes and recreates the folder itself, so codebases reached 8.79 GB again (11-20 21:09).
- Emptied codebases (+8.79 GB measured, free 9.79 GB) and re-applied the ACL plus a DENY (DE) on the folder itself; probe write and folder delete both refused.

## D44 -- CDIO-13 Creative Web Pack: what was not vendored, and the first real build (Owner 2026-11-24: "option 1 with all skill repos in the backlog", then "include games, illustration, video, pure 3D and anthropic's office skills")
Origin: absorption of Sanjai Builds' "The WEB Pack" PDF as CDIO-13 (`vault/specs/cdio-13-creative-web-pack.md`). Shipped: 7 repos, 317 skills, text only, pinned + sha256 (`vault/knowledge_base/cdio/web-pack/manifest.json`), gate `python tools/test_cdio_web_pack.py`.
1. **anthropics/skills, the other 14 skills**: DONE 2026-11-24 for 13 (Apache-2.0, LICENSE.txt read at e4bb5d96; 330 skills total). **Open:** `doc-coauthoring` has no licence in its folder or at the repo root; vendor it only once its terms are confirmed.
2. **MengTo/Skills demo media**: DONE 2026-11-24 (Owner: "Include it"): 653 files, 185 MB measured (the ~110 MB estimate was GitHub's compressed repo size), largest file 12 MB.
3. **First recipe build**: DONE 2026-11-24 (Owner: "A demo site, recipe 02"), `vault/knowledge_base/cdio/web-pack/examples/recipe-02-sotomenor/`: review 1 BLOCK 75 (tap target 25.6px, which none of the recipe's four checks covers), fixed, review 2 APPROVE 100. **Open:** the first run on a real Owner site.
4. **Live-skill opt-in**: DONE 2026-11-24 (Owner: "Add gsap-skills (8)"): 11 live skills now.
5. **NEW, `tools/design_gate.py` passes vacuously**: on the demo's first DESIGN.md (palette in a markdown table, no `fontFamily:` lines) it returned APPROVE 92 with `palette-cliche: 0 color(s), no clichéd palette detected`. A gate that read zero tokens must not report a pass (instrument-before-claim): it should ABSTAIN or fail `palette-cliche` when no colour was read. Not fixed in this tranche.
Status: items 1-4 DONE except the two named opens; item 5 QUEUED.

## D45 -- `gsd_mission.py decide` promises a launch card that never carries the decision (Owner 2026-11-26: "añade eso al backlog del power pack")
Origin: pane 8405e5f1, avatar mission m-d4411109088b on GEX44. Measured 2026-11-26:
1. The mission sat RUNNING but parked on a CHECKPOINT_COMPLETE for 158,320 s (~44 h), reason `wait: worker stopped (stopped; pid gone), lease released`. "RUNNING" hid an idle mission (same class as the false-RUNNING of 2026-11-22).
2. `decide --text "<Owner option (b)>"` answered `DECISION RECORDED id=D3 woke=False why=owner not live: the next launch card carries the decision`. After `checkpoint --clear`, the sweep launched worker e16, whose first user turn was 750 chars = `resume_command` only: no D3 text, no directive 17 (checked in its transcript: no "2026-11-26", no "FULL-BODY"). The worker re-read STATE.md, re-asked the same question and the mission went BLOCKED (OWNER_BOUNDARY).
3. Workaround that worked: append the decision to the worktree's STATE.md (commit 1c499e4), then `decide` again while BLOCKED -> `D4 woke=True why=resumed`, and the live session received it.
Fix wanted: (a) the launch card of a relaunch carries every decision and directive recorded since the worker's last ack (or `decide` refuses to say it does); (b) a regression test where decide-while-parked + checkpoint clear launches a worker whose first prompt contains the decision text; (c) `status` shows a parked checkpoint as WAITING/CHECKPOINT, not RUNNING.
Related: `decide` on a HALTED mission raises (terminal), and the only way on is a manual `renew_mission` call (no CLI verb); `checkpoint --clear` is refused once the worker has re-blocked. Status: QUEUED.

## D46 -- DUE 2026-12-03: judge the hook-chain thread runner against the "Claude responde lento" complaint (Owner 2026-11-26: "recuérdamelo para el día 3, backlog")
Origin: perf-construction mission, pane 8fd6ace9. Spec `vault/specs/hook-chain-thread-runner.md` (ed84b42a6), live dispatcher E97E2416F764 since 2026-11-26T13:51:57Z, kill switch `CPP_HOOK_THREAD_RUNNER=off`.
1. **On 2026-12-03 (automatic)**: task `PP-PerfRemeasure-20261203` (10:00, StartWhenAvailable) runs `C:\Users\User\Apps\pp-perf-wt\.planning\workstreams\perf-construction\remeasure\remeasure.ps1` and writes `AFTER_turn_decomp.txt`, `AFTER_hook_cost.txt`, `AFTER_LP05.txt` beside the BEFORE files, plus a line in `DONE.txt`, then shows a Windows toast.
2. **The Owner's act**: ask Claude for the comparison. Baseline (windowed, 2,058 turns, 2026-11-19..26): median turn 214.6 s, hooks 54.0 s, model 55.0 s; chains Stop 16.8 s, Bash 4.1 s, Edit 7.0 s; LP-05 TTFUR p50 23.3 s, p90 126.5 s. Acceptance A3/A4 are in the spec. No `DONE.txt` line = the task did not run: run the script by hand.
3. **Decisions that follow the verdict**: prune the Stop chain (16.5 s median, the largest remaining hook cost); zero-fiction-gate.js (~4.6 s own work, the Edit floor); narrow Defender exclusion (`~/.claude\projects`, `~/.claude\state`); delete `~/.claude/hooks/hook-dispatcher.thread-candidate.js`; re-run V-THREAD E2E parity on a calm host (32/33 under saturation, the spawn reference timed out).
Status: SCHEDULED.

## D47 -- USIOS (Tenant C First Win, FARO extension): everything left after 2026-11-28 (Owner 2026-11-28: "leave it all in the backlog")
Origin: GEO-audit session 2026-11-28. Plan `GEO-audit/plans/USIOS-ultra-plan-v1-20261128.md`; state in `GEO-audit/RESUMPTION_FILE.md` (USIOS block).

DONE and committed:
- geo-seo-os master `4da82ce`: sources registry, evidence, opportunity, milestones.
- geo-seo-os master `4ba17a2`: round_brief First Win section, NOT deployed.
- GEO-audit `b3ee32a9` and `a7f1b0c5`.

Email to Lead C SENT, Gmail `1a223f327555742a`, NEVER resend. P1 SERP check spent $0.008: INCONCLUSIVE.

Queue, in order:
1. **DONE 2026-11-29 00:20 CET.** GEX44 deploy of `4ba17a2` + `81dca79` script, stage `/home/kobii/faro/stage-usios-20261128T231949Z`, checks + smoke PASS, `--install` RC 0, live sha 5/5 = commit, live brief shows First Win (5 opps). Backup `/home/kobii/faro/geo-backup-usios-20261128T232023Z` (rollback line printed by the script). Original brief kept below for the record.
   Was: GEX44 deploy of `4ba17a2` (Owner approved "y" 2026-11-28; BLOCKED because laptop RAM was about 1.2 GB free and the secret gate timed out on Write twice).
   - On a calm host, stage these files with Python reading `git show` bytes, never a PowerShell pipe:
     - from `4ba17a2`: `round_brief.py`, `milestones.py`, `evidence.py`;
     - from `a7f1b0c5`: `opportunities.json`, `ledger.jsonl`.
   - The live parent `round_brief.py` sha is `56504438f7ae4fb1844cecc40a863264eaa4107f0ed5964aa9afe0318a2a1a89` (= df7cee9, verified byte-equal 2026-11-28).
   - Write `geo-seo-os/deploy/faro/deploy-usios-gex44.sh` on the `deploy-tenant-f-gex44.sh` pattern:
     - checks: host check, staged sha == commit sha, live sha == parent, `milestones.py` and `evidence.py` must not exist live;
     - smoke in a scratch tree: the new brief's JSON minus `first_win` and `generated_at` must equal the old brief on the live substrate; the section renders OK with the synced data and NOT_SYNCED without it;
     - then backup, install, sha re-check, and one real brief run;
     - trap rollback.
   - Data goes to `/home/kobii/faro/data/usios/tenant-c/{opportunities.json, ledger/ledger.jsonl}`. No unit change is needed.
   - DEPLOY hard rules: HR-2 (the smoke must come from the same commit), HR-CASCADE-001.
2. **Laptop -> GEX44 sync step: BUILT 2026-11-29** as `GEO-audit/scripts/usios_sync_gex44.py`. Run without arguments for the ledger only; pass `--opportunities <file>` for a new ranking. It is proven live: a no-op on the live dir, two refusals as negative controls, and a swap on a scratch copy. The remote ledger-verify branch has not run yet, because the ledger has not changed.
   - **Brief flaws FIXED + LIVE 2026-11-29 01:31 CET** (Owner "y"): geo-seo-os `0992e8d` (pinned `ttfcw_baseline_at`, run-date fallback; STALE from the data window end) via `deploy/faro/deploy-usios-baseline-gex44.sh` (`fb4b07b`). Smoke PASS, live sha `4a88bbd6`, brief reads "data through 2026-11-24". Backup `/home/kobii/faro/geo-backup-usios-baseline-20261129T003124Z`. tenant.json pins 2026-11-26.
   - The sync now compares the EFFECTIVE baseline: an unpinned new run is REFUSED, a pinned one passes. Live data goes STALE about 2026-12-08 (data end + 14 d), so re-run page-truth and the ranker, then sync, before that.
   - Cosmetic: the ids `opp-<run>-NN` still change per run. The ledger links by `intervention_id`, so nothing breaks.
3. **Lead C's reply** to `1a223f327555742a` (bankruptcy, malpractice, Nerja divorce). Record it as a ledger record. A "no" means the page is off-service; a "yes" leads to a snippet proposal for her final-text OK.
4. **P2 and P3 snippets** (`/immigration-lawyer-spain-cost/`, `/property-lawyer-vs-gestoria-spain/`). Apply after 2027-01-07 (title-test HOLD). First get a non-BLIND page read: sgcaptcha returns 202 from the laptop.
5. **DONE 2026-11-29 as UKDL T-422** (T-418..T-421 were taken by other panes): a PowerShell pipe between native commands re-encodes bytes, which made the live-file sha look different from the commit. Hash from Python only. Write it to `GEO-audit/docs/knowledge-vault/UKDL-traps-current-28.md` and bump the index.
6. **Smaller items:**
   - Verify the CrUX licence: it is already consumed by `data/tenant-c/cwv-probe`.
   - Add a qualification field to CRM leads, which unblocks `first_qualified_lead`.
   - SAGEO Arena GEO-vs-SEO evaluator (T8, BENCHMARK_ONLY).
   - Fix the 6 search_intel SpendLedger month-assertion failures (pre-existing).
   - Remove the merged worktree `GEO-audit/.claude/worktrees/usios-geo-seo-os` (branch `usios/s1` is merged).
Status: QUEUED.

## D48 -- CDIO + Power Pack lessons from the Regina Margherita "Fermento" scroll-film landing (Owner 2026-11-30: "añadelo a deferred backlog de claude power pack")
Origin: sessions caa7bcea + ccffbabd, repo `Desktop/Cursor Projects/Regina Margherita`, site `fermento-site/` (Vite + GSAP + Lenis, built from the paid "Fermento" package), live at regina2.jacobolopezcortijo.com (noindex demo). Commits 4bd5592, c369df9, 7ab4e29, 4c4de6f. Evidence: the CDIO review `fermento-site/docs/design-review-2026-11-30.md` (BLOCK 0), the package contract `fermento-site/CLAUDE.md`, the commit bodies (A/B numbers), and the QA scripts preserved at `vault/backlog/d48-fermento-qa/` (ab, phases, waterfall, decode, smoke, shots, opening, heroreq, compare, serve2; run with playwright-core and the local chromium-1255). Tags: NEW = CDIO has no criterion for it (checked against `vault/knowledge_base/cdio/CDIO-*.md`); FAULT = CDIO covers it and it misfired here.

**A. CDIO criteria to add (via cdio-standards-librarian proposals, Owner approves):**
1. **NEW, frame-rate-independent motion.** The loader counter eased `p += (t - p) * 0.12` per rAF frame: twice as fast at 120 Hz as at 60 Hz, slower on a throttled phone. Measured: counter-to-48 took 0.79 s (old, 117 fps headless) vs 1.18 s once calibrated to 60 Hz. CDIO-07 has `motion_budget` levels but no time-basis rule. Static check: an exponential/lerp update inside `requestAnimationFrame` with no `dt`.
2. **NEW, time budget for a designed opening.** The same choreography went from ~3.3 s to ~2 s (desktop scroll release 2.8 -> 2.1 s, phone 4.1 -> 3.4 s, 7ab4e29). No CDIO criterion bounds how long an opening holds the user once what it shows has loaded.
3. **NEW, load sequencing as a design decision.** The opening waits only for what it shows; every other photo starts when the opening ENDS, not when the hero lands (otherwise they compete for bandwidth and the phone CPU during the counter); fonts the opening awaits are `preload`ed with the HTML (counter started 634 -> 452 ms). KB before scroll release 1855 -> 780 (phone), 3736 -> 780 (desktop), 4c4de6f.
4. **NEW, `loading="lazy"` is defeated inside a pinned scroll stage.** The footer engraving (415 KB) loaded during the opening because the whole film is one pinned, viewport-near stage. Use `data-src` + an explicit trigger.
5. **NEW, `<picture>`/`srcset` swap audit.** The 8 cut slices read `getAttribute('src')`, so moving the hero to `<picture>` would have re-downloaded the 497 KB WebP. Rule: grep every `.src` / `getAttribute('src')` consumer and move it to `currentSrc`. Proven after the fix: only the AVIF is requested over a full scroll.
6. **NEW, compression decided per image class by a 1:1 crop on the page background.** WebP q78 visibly softened the charred crust (pizzas kept); AVIF q50 cut the hero 497 -> 239 KB with no visible loss in a flour-background 1:1 crop. Decode cost is not a reason to avoid AVIF here: 115-201 ms both formats, off the main thread (measured).
7. **CONFIRMS + pattern, small-text accent token.** Pure brand red on flour = 3.57:1, fails small text; fix was a second token `--red-press` (4.8:1) for small text only, big red untouched. Generalise: every accent colour ships a small-text variant.
8. **NEW, brand-word refit on a template swap.** The package fitted its word to "Fermento" (no descenders); "Regina" cut the g at the baseline and read "Reqina" (resolved by setting the word in caps). CDIO-05 checks italic descender clearance, not the case "a template's measured word was replaced".

**B. Review/gate machinery faults (highest cost per session, do first):**
9. **FAULT, the design done-gate replays fixed findings.** On 2026-11-30 the Stop gate quoted contrast 3.57:1 and 15 px mobile fonts three times; both were fixed in c369df9 (`flavors.css:3`, `footer.css:18`, `order.css:31`, verified). It cites the last recorded review of the file, not the current code.
10. **FAULT, score multiplied per bound file.** The recorder counted each page-level defect once per bound file (10 files) -> 0/100; the review itself says so. Dedupe per page.
11. **FAULT, the Owner's waiver is invisible to the gate.** The Owner waived CDIO review for the demo stage (memory `project-fermento-landing`) and confirmed it again in-session ("Desplegar sin revisión"); the gate still blocked the Stop three times. CDIO-05 has a per-finding "pass with override note", but there is no project + stage waiver (e.g. "demo, until real launch") that the gate reads and that expires at launch.
12. **FAULT, perf-only edits treated as visual work.** Any edit to `page.html` demands a full design review. For a change that does not alter pixels, the right proof is a before/after screenshot diff (done by hand here: hero, cut, menu, footer).
13. **FAULT, TASTE-DARK-MODE against a single-scheme brand contract.** The package and the Owner define one scheme; the review itself called the finding noise. Needs a contract-declared exemption.
14. **FAULT, the review skipped what the surface is about.** Reduced motion, keyboard scene order, the four interaction states and fast scroll were "not assessed", although the package ships an 11-step "How to check" saying how to drive each. When a project carries its own check list, CDIO should drive it.
15. **FAULT, page weight measured on the dev server.** 5726 KB, mostly unminified gsap (612 KB). Weigh the production build.

**C. The package contract as an experience-contract exemplar:**
16. **NEW.** The review reported "experience contract: unassessed (no DESIGN.md `experience:` block)", yet `fermento-site/CLAUDE.md` is the most complete experience contract CDIO has seen, in a format CDIO cannot read. Principles to abstract (do NOT copy text: paid package, FFL fonts not redistributable; one author = METHOD, not DATA): scroll drives image, time drives text; one property, one source; fast-scroll rules (no entrance above ~2.5 screens/s, every scene ends in its final state); four interaction states in the brand's own language; hover rests while scrolling; keyboard moves scene by scene; 60 fps at CPU 4x; per-asset size budgets; a customisation table "what changes with text vs what needs a new photo" (useful for client conversations).

**D. Measurement method (Power Pack general):**
17. **When an aggregate A/B surprises, decompose into phases before guessing.** The interleaved A/B said the new build was +0.3 s slower on desktop; the AVIF-decode hypothesis was refuted by measurement; per-phase timing (counter start, counter at 48, release) found the frame-rate cause in one run.
18. **On the real domain compare from HTML arrival, not from navigation start.** HTML took 2.7 s in one live run and 0.7 s in another; release minus HTML is comparable (phone 4.3 -> 3.5 s), the total is not.
19. **Promote the QA scripts** in `vault/backlog/d48-fermento-qa/` to a reusable tool for any site with a designed opening (interleaved A/B, phase timer, waterfall, decode cost, request audit, 1:1 crop compare, live smoke). **DONE 2026-12-14 (A/B, phase timer, waterfall):** `tools/opening_qa.py ab|phases|waterfall`, site selectors as `--release`/`--mark` JS; D17 (phases) and D18 (`*_from_html_ms`) are built in, plus the reached fps (A1). Proven on a fixture with known answers, both poles (`tools/test_opening_qa.py` 11/11). Still per-site: decode cost, request audit, 1:1 crop compare, live smoke.

**E. Hook false positives seen 2026-11-30:**
20. destructive-state gate fired on `Remove-Item Env:VERCEL_TOKEN` (process-scoped env var, nothing on disk).
21. anti-thrash blocked three distinct, deliberate hunks of one file (`loader.js`).
22. the web_surface family baseline fired on an analysis question (trigger words "sitio web") and demanded legal pages from a turn that built nothing.

Suggested order: B9-B12, then A1-A5, then C16, then the rest. Status: QUEUED.

## D49 -- Orca X adopts the uaef.job.v1 JSON contract (UAEF W5, 2026-12-11)
Origin: UAEF campaign `vault/plans/uaef-campaign-20261210.md` (Orca X, line 110), plan 06-01, branch `uaef/v1`.

**What exists:**
- The schema `modules/durable_job/contract/job_v1.schema.json` (`$id` uaef.job.v1) and the stdlib checker
  `modules/durable_job/contract/checker.py` (`validate(obj, def_name)`).
- Four verbs: `tools/job.py status|list|cancel|results --json`. Every one carries `schema_version`, and an
  unknown id returns a JSON `error` object with exit 2.
- The pinned shape: `python tools/test_durable_job_contract.py` (V-DJ-CONTRACT-*), real subprocesses with
  negative controls.

**What Orca must do:**
- Read `schema_version` and reject unknown major versions.
- Use the status key set: job_id, mission_id, kind, state, job_class, attempt, fence, timestamps,
  cancel_requested, result.
- Treat added keys as optional.
- Read the cancel `outcome` (cancelled / requested / already_terminal). `requested` is not done.

**Why it is deferred:** the Orca repo is outside the campaign's authority (campaign plan line 176: "Mutating the Orca
or other repos" is not authorized). The contract ships on the CPP side only and is not claimed as Orca-certified.

**Activation criterion:** the Owner grants Orca repo authority. Status: QUEUED.
