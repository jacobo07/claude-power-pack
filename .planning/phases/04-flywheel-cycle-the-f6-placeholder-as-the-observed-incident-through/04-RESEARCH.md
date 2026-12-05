# Phase 4: Flywheel cycle (the F6 placeholder through CEPS, UKDL and the findings bus) - Research

**Researched:** 2026-12-05
**Domain:** the CPP repo's own learning loop (CEPS error corpus, UKDL ledger, PM-03 findings bus, gsd_x recall index) driven by one real, already-fixed incident
**Confidence:** HIGH on what exists and how each module is driven (read and run this session); MEDIUM on the recommended plan split (discretion); the global-state wiring question is LOW until the Owner decides (see Open Questions)

**Privacy boundary.** This file lives in the public-by-default CPP repo. The incident is described the way `vault/specs/human-first-value-realization.md` already describes it (field name and two file paths, no Orca X source, no product strategy). Phase 4 records must stay at that level of detail.

<user_constraints>
## User Constraints

No `04-CONTEXT.md` exists and `.planning/config.json` sets `workflow.skip_discuss: true`. The binding text is the packet row, copied verbatim from `vault/specs/HFPE-PHASES.md:6`:

### Locked Decisions (from the phase packet, authoritative)
"Phase 4: Flywheel cycle -- the F6 placeholder as the observed incident through CEPS, UKDL and the findings bus, then fix, regression, and retrievability from a fresh query"

Plus the mission rules inherited from the project CLAUDE.md and `.planning/GEX44-PLANE.md`: no Orca X private detail in this repo; no push, no merge to main, no deploy, no GitHub issue closure by the worker; hand-back is a branch.

### Claude's Discretion
Everything the packet does not fix: record shapes, where the distilled UKDL entry lives, how "retrievability from a fresh query" is made a gate, the plan split, and whether any global-state wiring is attempted.

### Deferred Ideas (OUT OF SCOPE)
Phase 5 (UKDL HR/PR/T distillation of the whole mission, backlog dispositions HF-01..25, comments on issues #26 and #15). P5 second-family pilot (BLOCKED, Owner has named no product). Anything that turns Phase 4 into a new subsystem (HR-NOVELTY-001).
</user_constraints>

<phase_requirements>
## Phase Requirements

No requirement IDs were supplied by the orchestrator. The phase maps to these backlog obligations named in `vault/specs/human-first-value-realization.md` and the owner matrix:

| ID | Description | Research Support |
|----|-------------|------------------|
| HF-18 | incident to causal finding to tracked item to proof or closure | The F6 incident has no CEPS, UKDL or bus record today (verified absent). Phase 4 creates the three records, links the Phase 3 fix and regression by sha and gate id, and closes with a proof gate. |
| HF-22 | retrieval without the owner naming it; a non-matching project abstains | `modules/gsd_x/recall.py` BM25 plus the MIN_MATCHED=3 term gate. Probe run this session: three paraphrased fresh queries retrieve the new entry at rank 1; an unrelated query returns nothing. |
| HF-25 | the learning must be reachable from a fresh query, not only written | Same probe; the gate must be a committed, hermetic test, not a one-off probe. |
</phase_requirements>

## Summary

The incident is real, already diagnosed, and already fixed downstream. `vault/specs/human-first-value-realization.md:15` defines it: "F6 CONFIRMED, worse than reported: Orca X main eb690201ca. Both emitters of `activation_checklist_item_completed` send a literal `time_since_completed_ms: 0` (onboarding-project-checklist.ts:28, use-onboarding-flow-persistence.ts:184). The schema (telemetry-events.ts:1124) accepts it, so every row is a constant. The field is a placeholder, not a measurement." Phase 3 fixed both call sites and added a regression battery in the downstream repo (see `.planning/phases/03-*/03-VERIFICATION.md` and `03-EVIDENCE.md`; downstream commits `d1c7a1ee9`, `cd0b17ab5`, `f3a86b168`, `86a3121e8` in the Orca X reference slice branch). So Phase 4 is NOT a fix phase. It is the learning half of the loop: the incident must become a durable, retrievable record in this repo, linked to the already-landed fix and regression, and a committed gate must prove a fresh query finds it.

Three facts shape the plan. (1) Nothing about F6 exists yet in any CEPS, UKDL or bus store, so the "observed incident" records have to be created, and the correct way is to drive the real production entry points (`ceps.record_error`, `FindingsBus.publish`, `fd_07_flywheel.run_flywheel`, `recall.refresh/query`), not hand-write JSONL. (2) Every one of those entry points defaults to a path under `~/.claude` or a tracked-but-gitignored location, so a naive run mutates global state outside the repo. Each has a hermetic override, and the gate must use only those. (3) The nearest existing prior art, `T-PRODUCERLESS-FIELD-001` (`vault/knowledge_base/ukdl-universal.md:4559`), covers a field with consumers but no producer; F6 is the opposite (a producer that always sends the same value), so a new, narrowly scoped T-entry is justified, not a duplicate.

The honest limit: the installed Power Pack clone calls `recall_block` from `modules/gsd_x/cli.py:223-224`, but this worktree's `cli.py` does not, so "retrievable from a fresh query" is provable at the recall-module level in this repo and is NOT provable as an injected-into-every-session behaviour from this repo alone. Say so in the plan and the verification; do not claim the stronger thing.

**Primary recommendation:** one plan, three waves. Wave 1: a distilled UKDL T-entry appended to the tail of `vault/knowledge_base/ukdl-universal.md` plus a CEPS record and a bus finding, all produced through the real APIs into the repo or a tmp state dir. Wave 2: `tools/test_hfpe_flywheel.py` (V-FLY-*) that runs the whole cycle hermetically with positive and negative controls and a planted mutant. Wave 3: record the evidence and the Owner-side residuals (global bus publish, hook registration, recall index refresh) as a named list, do not perform them.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Incident record (CEPS event, category, root cause, evidence link) | CPP repo, `tools/ceps.py` | none | Single writer; `record_error` validates, signs and distributes. |
| Distilled lesson (UKDL T-entry) | CPP repo, `vault/knowledge_base/ukdl-universal.md` | none | The ledger is tracked in git and is the recall index's primary source. |
| Cross-pane finding | PM-03 bus (`~/.claude/state/parallel_mesh`, outside the repo) | session hooks | Bus is global state keyed by cwd; hermetic via `FindingsBus(state_dir=...)`. |
| Promotion queue (UKDL candidates) | FD-07, `~/.claude/state/...` by default | Owner | Owner promotes; worker must not. |
| Retrieval from a fresh query | `modules/gsd_x/recall.py` | `modules/gsd_x/cli.py` injection (installed clone only) | BM25 over UKDL and lessons; the injection wiring diverges between clone and worktree. |
| Fix and regression of the instance | Orca X downstream repo (Phase 3, already landed) | CPP conformance gate | Phase 4 links by sha and gate id only. |
| Hook registration, global index refresh, push | Owner / laptop | none | Outward-facing or global; flagged, not performed. |

## Standard Stack

Everything is Python stdlib plus modules already in this repo. No new package is installed, so there is no Package Legitimacy Audit to run (`[VERIFIED: no install step in any recommended task]`).

### Core
| Module | Entry points used | Purpose | Why |
|--------|-------------------|---------|-----|
| `tools/ceps.py` | `record_error` (line 360), `propagate` (533), `distribute` (472), CLI `_main` (914) | write and read the error corpus | the repo's one writer for CEPS events |
| `modules/parallel_mesh/pm_03_bus.py` | `FindingsBus(state_dir=)`, `.publish`, `.query`, `.load`, `load_context_digest`, CLI `main` (422) | findings bus | append-only JSONL per repo, topic-keyed |
| `modules/fable_distillation/fd_07_flywheel.py` | `run_flywheel(repo, sid, findings=, state_dir=, record=)` (301) | classify NEW / STRONGER / DUP / DISCARD and queue UKDL candidates | the loop already exists; reuse it |
| `modules/fable_distillation/ukdl_queue.py` | candidate queue | Owner-gated promotion | worker must not promote |
| `modules/gsd_x/recall.py` | `refresh(sources, db)` (288), `query(prompt, cwd, db)` (393), `main` (561) | BM25 retrieval, MIN_MATCHED=3 | fresh-query retrievability |

### Supporting
| File | Purpose |
|------|---------|
| `tools/ceps_test_gen.py` | emits a SKIP stub for regression, security and drift events (side effect to isolate or avoid) |
| `tools/test_ceps_full_cycle.py`, `tools/test_ceps_closed_loop.py` | the hermetic isolation pattern (monkeypatch module path globals) to copy |
| `modules/usie/ratchet.py:146-165` | the `t_discoverability` template for a recall-based gate |
| `tools/test_human_first_value.py`, `tools/test_orcax_reference_slice.py` | output contract to copy: two-space `OK|FAIL|UNKNOWN` lines, final `..._PASS=n/m`, exit 0/1/2 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| driving the real APIs | hand-writing JSONL rows | rejected: T-CCF-BUILT-NOT-ACTIVATED-001 in the project CLAUDE.md says only the real call path may produce those records |
| new flywheel module | extend nothing | HR-NOVELTY-001: the five modules above already own every step; Phase 4 adds one gate and three records, no new subsystem |

**Version verification:** not applicable (stdlib, in-repo). Python is `/usr/bin/python3`.

## Architecture Patterns

### System Architecture Diagram

```
Phase 3 evidence (fix shas, V-OXRS gate ids)  [read-only input]
        |
        v
 observed incident (F6: constant measured field, schema accepts it)
        |
        +--> ceps.record_error(category, subsystem, root_cause, evidence_path)
        |         |-> events.jsonl + patterns.db (FTS5)  --distribute--> session_lessons.md / ukdl-universal.md
        |
        +--> FindingsBus.publish(repo, topic, claim, evidence)   (state_dir= tmp in the gate)
        |         |-> findings_bus_<enc(cwd)>.jsonl --digest--> next SessionStart
        |
        +--> fd_07.run_flywheel(findings=[...], state_dir=tmp, record=False)
        |         |-> NEW/STRONGER/DUP/DISCARD, UKDL candidate (Owner promotes)
        |
        +--> UKDL T-entry appended at the tail of ukdl-universal.md (the distilled lesson)
                  |
                  v
        recall.refresh(explicit sources, tmp db)  ->  recall.query(<fresh paraphrase>, "", tmp db)
                  |
                  v
        gate V-FLY-*: entry at rank 1 for N paraphrases; unrelated query abstains;
                      planted mutant (entry removed / terms scrubbed) turns the gate RED
```

### Recommended Project Structure
```
tools/test_hfpe_flywheel.py                       # V-FLY-* gate (new, hermetic)
vault/knowledge_base/ukdl-universal.md            # + one T-entry at the tail
vault/ceps/events.jsonl                           # + one event, written by record_error (tracked file)
.planning/phases/04-.../04-EVIDENCE.md            # shas, command outputs, Owner-side residual list
```

### Pattern 1: hermetic cycle (copy the existing isolation pattern)
**What:** the gate monkeypatches `ceps.EVENTS_PATH`, `DB_PATH`, `LESSONS_PATH`, `UKDL_PATH`, `DRAFTS_DIR`, `REJECTIONS_PATH`, `PROMOTED_PATH` to a tmp dir before calling `record_error`, constructs `FindingsBus(state_dir=tmp)`, calls `run_flywheel(..., findings=[...], state_dir=tmp, record=False)`, and builds the recall index from explicit `sources` into a tmp db. **When:** every gate run. **Source:** `tools/test_ceps_full_cycle.py`, `tools/test_ceps_closed_loop.py` (read this session); path constants at `tools/ceps.py:43-54, 699`.

```python
# Sketch (shape verified against the signatures read this session)
ceps.EVENTS_PATH = tmp / "events.jsonl"; ceps.DB_PATH = tmp / "patterns.db"
ceps.LESSONS_PATH = tmp / "lessons.md"; ceps.UKDL_PATH = tmp / "ukdl.md"
ceps.DRAFTS_DIR = tmp / "drafts"; ceps.REJECTIONS_PATH = tmp / "rejections.jsonl"
ev = ceps.record_error("scaffold", "telemetry-emitter", root_cause, evidence_path=...)
bus = FindingsBus(state_dir=tmp / "bus"); bus.publish(repo, topic, claim, evidence=...)
db = tmp / "r.db"; recall.refresh([(ukdl_path, "ukdl", "global")], db)
hits = recall.query(fresh_paraphrase, "", db)
```

### Pattern 2: retrievability as a three-pole gate
Positive: three paraphrases that share no distinctive literal with the title (they must not contain the entry id or the string `F6`) retrieve the new entry at rank 1. Negative: an unrelated design query returns no hit for the entry (the MIN_MATCHED=3 gate abstains). Mutant: remove the entry's distinctive body terms and re-run; the positive leg must go RED. A gate that cannot go red is not a gate (instrument-before-claim).

### Anti-Patterns to Avoid
- **Writing the records by hand.** Use the real entry points; the records then carry real signatures, ids and FTS rows.
- **Running the CLIs against default paths in the gate.** `FindingsBus()` and `run_flywheel(state_dir=None)` write under `~/.claude/state`.
- **Querying with the entry's own title or id.** That proves the index can find a string it was given, not that a fresh query reaches the lesson (HF-22 requires the owner not naming it).
- **Claiming session injection.** See Pitfall 8.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| error record with signature and dedup | a JSONL row writer | `ceps.record_error` | validation, admission, signature, distribute are already there |
| cross-pane note | a custom file | `FindingsBus.publish` | `_enc(repo)` keying and the SessionStart digest reader expect its format |
| novelty classification | token-overlap code | `fd_07_flywheel.classify_delta` | exists, tested |
| retrieval | grep-based search | `recall.refresh` + `recall.query` | BM25, folding, MIN_MATCHED gate |
| gate output format | a new reporter | the V-OXRS / V-HF output contract | one parser for all HFPE gates |

**Key insight:** the repo already built the flywheel. The missing piece is one real incident driven through it with a proof that the end of the pipe (retrieval) returns it.

## Runtime State Inventory

Phase 4 is not a rename or migration, but it writes to stores that outlive the repo, so each is answered explicitly.

| Category | Items Found | Action Required |
|----------|-------------|-----------------|
| Stored data | `vault/ceps/events.jsonl` (79 lines, tracked although `vault/ceps` is gitignored at `.gitignore:79`); `vault/ceps/patterns.db` (FTS5, ignored); bus file `~/.claude/state/parallel_mesh/findings_bus_<enc(cwd)>.jsonl`; recall db under the recall state dir | repo files: code edit via the real API. Global files: flagged, Owner-side |
| Live service config | None - verified: no external service holds CEPS, UKDL or bus state | none |
| OS-registered state | Hook registration (`hooks/pm03_publish_stop.js`, `hooks/session_start_hub.js:796-862`) lives in the Owner's `~/.claude/settings.json`; HR-001 forbids the worker writing it | list as Owner residual, do not write |
| Secrets/env vars | `CPP_RECALL_DIR` (isolation only), `PP_FRONTIER_SESSION` (FD-07 gating); no secrets | none |
| Build artifacts | `vault/ceps/patterns.db` is a derived index; a stale db will not contain the new event until `record_error` writes it | use the real API so both are written together |

## Pure CPP-repo work versus outward-facing

| Action | Class | Handling |
|--------|-------|----------|
| Append UKDL T-entry to `vault/knowledge_base/ukdl-universal.md` | pure repo | do |
| `record_error` into repo `vault/ceps/events.jsonl` | pure repo (tracked file) | do, but expect the regression-category stub side effect (Pitfall 4); choose `scaffold` |
| `tools/test_hfpe_flywheel.py`, evidence file | pure repo | do |
| Link Phase 3 shas and gate ids | pure repo (reads `.planning`) | do |
| Publish to the real bus under `~/.claude/state/parallel_mesh` | global write | flag; the gate uses a tmp bus; a real publish is one Owner command |
| Promote the FD-07 UKDL candidate | Owner-gated | never; queue only |
| Refresh the shared recall index under the global state dir | global write | flag; the gate uses an explicit tmp db |
| Register hooks / patch `~/.claude` | global, HR-001 | Owner residual |
| Push, merge to main, close or comment on issues #26/#15 | outward-facing | not done; hand-back is the branch (`GEX44-PLANE.md`) |
| Anything in Orca X | outside this repo | none needed; Phase 3 already landed it |

## Common Pitfalls

### Pitfall 1: "F6" is an ambiguous token
**What goes wrong:** other items in this repo are also called F6, so a recall query containing "F6" matches the wrong entries and a gate keyed on it proves nothing.
**How to avoid:** the T-entry title and body carry distinctive generic terms (measured field, constant, placeholder, schema accepts, elapsed, dashboard); queries in the gate must not use "F6" at all.

### Pitfall 2: tail-append merge conflicts
**What goes wrong:** many parallel branches append to the tail of `ukdl-universal.md` (it ends with `P-DONE-GATE-FIVE-STATES-001`), so the hand-back merge conflicts.
**How to avoid:** append exactly one contiguous block, nothing else in that file, and note in the evidence that a conflict at merge is expected and mechanical.

### Pitfall 3: a CEPS bullet joins an unrelated recall chunk
**What goes wrong:** `ceps.distribute` writes a bullet into the lessons or UKDL file; the chunker can merge it into the preceding section, so retrieval returns the wrong title.
**How to avoid:** in the gate, assert on the hit's title, not only on its presence; run `distribute` against tmp copies, and only the real UKDL entry goes to the real file.

### Pitfall 4: regression-category stub side effect
**What goes wrong:** `record_error("regression"|"security"|"drift", ...)` triggers `tools/ceps_test_gen.py`, which writes a SKIP stub test file into the repo. A SKIP stub is a placeholder, which this very phase is about.
**How to avoid:** classify F6 as `scaffold` (a placeholder that escaped a scaffold check) so no stub is generated; if the Owner prefers `regression`, delete or complete the generated stub in the same commit.

### Pitfall 5: `REJECTIONS_PATH` and friends not isolated
**What goes wrong:** `_record_rejection` (line 119) writes to `vault/ceps/rejections.jsonl`; a gate that patches only `EVENTS_PATH` still dirties the repo when an admission check rejects.
**How to avoid:** patch every path constant listed in Pattern 1 and assert `git status --porcelain` is unchanged after the gate in a final leg.

### Pitfall 6: bus is exact-topic and cwd-keyed
**What goes wrong:** `FindingsBus.query(repo, topic)` matches the topic exactly and the file is keyed by `_enc(repo)`; a worktree path differs from the main checkout path, so a finding published from one is invisible from the other.
**How to avoid:** the gate publishes and queries with the same explicit `repo` string and the same topic; document the cwd-keying in the evidence so nobody expects cross-worktree visibility. The SessionStart digest (`hooks/session_start_hub.js:796-862`) reads the same per-cwd file.

### Pitfall 7: `run_flywheel` default-state leak
**What goes wrong:** `run_flywheel(..., state_dir=None)` resolves `_state_dir()` to the global state and `record=True` also records telemetry signals (`_record_deposit_signal`, line 392).
**How to avoid:** always pass `findings=`, `state_dir=tmp`, `record=False` in the gate; the Owner-gated candidate queue then stays in the tmp dir.

### Pitfall 8: recall injection divergence
**What goes wrong:** the installed clone's `modules/gsd_x/cli.py:223-224` calls `recall_block`; this worktree's `cli.py` has no reference to recall and nothing outside `recall.py` calls `recall_block`. A claim "the lesson is injected into fresh sessions" would be true on the installed clone only.
**How to avoid:** state the gate's scope as "recall.query over the repo's ledgers returns it". List the injection wiring as an Owner-side check on the installed clone.

### Pitfall 9: do not grep `vault/hard_rules/compiled/rules_db.json`
Output is enormous and truncates tool results. Use `rg -l` or targeted file reads.

## Code Examples

### Recall probe actually run this session (draft entry vs the real ledger)
Index = `vault/knowledge_base/ukdl-universal.md` plus the draft entry (978 chunks). Observed:

| Fresh query (no id, no "F6") | Rank-1 hit | matched terms |
|------------------------------|-----------|---------------|
| "why does my analytics column show the same value on every row even though the schema validates" | the draft T-entry (score 9.43), then `T-PRODUCERLESS-FIELD-001` (7.66) | column, schema, value |
| "a duration property in our events is always zero, how do we check the instrumentation is real" | the draft T-entry (11.61) | instrumentation, duration, property, zero |
| "a dashboard metric looks healthy but the emitter sends a hard-coded number" | the draft T-entry (12.09) | emitter, dashboard, healthy |
| "tune the pixel perfect hero typography grid spacing of the restaurant landing page" | no hit for the entry (abstains) | n/a |

[VERIFIED: ran `python3 -B /tmp/hfpe-p4-scratch/probe.py` from the worktree this session; output above is the tool output, scores rounded]. A baseline run before the entry existed returned no F6-pattern hit [VERIFIED: same probe, earlier this session]. The scratch draft at `/tmp/hfpe-p4-scratch/draft-ukdl.md` is a suitable starting point for the real entry (title `T-CONSTANT-MEASUREMENT-PASSES-SCHEMA-001`, fields TRIGGER, REGLA, POR QUE, ORIGEN; entry format matches the existing `## T-ID -- title` blocks and `T-PRODUCERLESS-FIELD-001` at `ukdl-universal.md:4559`).

### CEPS CLI surface (read this session)
`tools/ceps.py:914-925` usage lines: `record <category> <subsystem> <root_cause...>`, `propagate <prompt>`, `from-verify <path>`, `promote`, `drafts`, `confirm`, `dismiss`. `VALID_CATEGORIES` at `tools/ceps.py:56-59`, verbatim:
`"regression", "security", "drift", "scaffold", "incomplete-shell", "integration", "spec-violation", "tooling", "env"`.
`record_error` signature (`tools/ceps.py:360-370`): `category, subsystem, root_cause, affected_modules=None, evidence_path=None, confidence="high", confidence_score=None, scope="project", project_id=None`.

### Bus CLI surface (read this session)
`modules/parallel_mesh/pm_03_bus.py:422-466`: flags `--repo --publish --topic --claim --evidence --sid --query --digest --stage --drain --json`. `FindingsBus.__init__(self, state_dir=None)` at line 131; `path_for` yields `findings_bus_{_enc(repo)}.jsonl` (line 134).

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| scaffold-auditor flags marker comments only (`hooks/scaffold-auditor.js` ~34-62) | the F6 class (a literal that looks like a value) needs a distinct-value or source-walk check | the T-entry should name the detection method, not just the symptom |
| a lesson is "learned" when written | a lesson is learned when a fresh query retrieves it (HF-22) | V-FLY gate |

**Deprecated/outdated:** nothing in the recommended stack.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | repo-native gate scripts (plain Python, no pytest dependency), same output contract as `tools/test_human_first_value.py` |
| Config file | none |
| Quick run command | `python3 -B tools/test_hfpe_flywheel.py` |
| Full suite command | `python3 -B tools/test_hfpe_flywheel.py && python3 -B tools/test_human_first_value.py` and `HFPE_ORCAX_WORKTREE=/home/kobii/missions/hfpe-orcax-reference-slice python3 -B tools/test_orcax_reference_slice.py` |

### Phase Requirements to Test Map
| Req | Behavior | Gate | Command | File exists |
|-----|----------|------|---------|-------------|
| HF-18 | CEPS event for the incident exists, category valid, evidence links the Phase 3 sha and gate id | V-FLY-CEPS | `python3 -B tools/test_hfpe_flywheel.py` | Wave 0 gap |
| HF-18 | bus finding round-trips through publish then query (tmp bus) | V-FLY-BUS | same | Wave 0 gap |
| HF-18 | FD-07 classifies the claim NEW against the real ledger and queues a candidate in tmp (not promoted) | V-FLY-FD07 | same | Wave 0 gap |
| HF-22 | three fresh paraphrases retrieve the T-entry at rank 1; none contains the id or "F6" | V-FLY-RECALL-POS | same | Wave 0 gap |
| HF-22 | unrelated query abstains | V-FLY-RECALL-NEG | same | Wave 0 gap |
| HF-25 | planted mutant (entry body terms scrubbed in a tmp copy) turns RECALL-POS red; control proves the scrubber changes bytes | V-FLY-MUTANT | same | Wave 0 gap |
| isolation | `git status --porcelain` unchanged and no write under `~/.claude` by the gate | V-FLY-HERMETIC | same | Wave 0 gap |
| linkage | the cited Phase 3 shas exist in the downstream clone when `HFPE_ORCAX_WORKTREE` is set, else UNKNOWN (never PASS) | V-FLY-LINK | same | Wave 0 gap |

### Sampling Rate
- Per task commit: `python3 -B tools/test_hfpe_flywheel.py`
- Per wave merge: the full suite command above
- Phase gate: all legs OK, exit 0; any UNKNOWN leg exits 2 and is reported, never rounded to pass

### Wave 0 Gaps
- [ ] `tools/test_hfpe_flywheel.py` - covers every row above
- [ ] a hermetic helper inside that file (path patching, git-status bracket); no new module

## Security Domain

`security_enforcement` is not disabled in `.planning/config.json`, so this section applies.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication / V3 Session / V4 Access Control | no | no network surface or accounts in this phase |
| V5 Input Validation | yes | CEPS `record_error` validation and admission (`ADMISSION_REV`, `VALID_CATEGORIES`); gate treats bus and recall text as data |
| V6 Cryptography | no | none used |
| V7/V8 Logging and data protection | yes | HR-SECRET-002: route any emitted text through the redactor; evidence and records contain no Orca X source and no secrets |

### Known Threat Patterns
| Pattern | STRIDE | Mitigation |
|---------|--------|------------|
| private downstream detail leaking into a public-by-default repo | Information disclosure | records carry only the field name, two file paths and shas already present in `vault/specs/human-first-value-realization.md`; reuse the V-OXRS-NOPRIVATE scan over the new files |
| poisoned lesson retrieved into future sessions | Tampering | UKDL promotion stays Owner-gated; worker queues candidates only |
| global-state write from a gate run | Tampering | V-FLY-HERMETIC bracket |

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| python3 (stdlib sqlite3 with FTS5) | recall, CEPS | yes | `/usr/bin/python3` (probe ran) | none needed |
| Orca X reference clone | V-FLY-LINK sha existence | yes | `/home/kobii/missions/hfpe-orcax-reference-slice` (git log read this session) | leg reports UNKNOWN if absent |
| node | none for this phase | yes (v18) | n/a | n/a |
| network / GitHub credentials | issue comments | not needed in Phase 4 | n/a | Phase 5 concern |

**Missing dependencies with no fallback:** none.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Classifying the incident as CEPS `scaffold` (not `regression`) is the better fit | Pitfall 4 | low; Owner can reclassify, but `regression` generates a SKIP stub that must then be completed |
| A2 | A new T-entry (not an amendment of `T-PRODUCERLESS-FIELD-001`) is warranted because the failure shape differs (producer present, value constant) | Summary | medium; if the Owner prefers one entry, merge the TRIGGER and REGLA and keep the gate unchanged |
| A3 | Several parallel branches append to the UKDL tail, so a merge conflict is likely | Pitfall 2 | low; mechanical |
| A4 | Hook registration for the bus publish-at-Stop is Owner-side on this host's `~/.claude` | Pure-vs-outward table | medium; if already registered the Owner residual list shrinks |

## Open Questions

1. **Should the CEPS event and bus finding be written to the real repo and global stores, or only exercised in tmp?**
   - Known: the repo `events.jsonl` is tracked, so a real event is a normal in-repo commit; the real bus and recall db are global.
   - Unclear: whether the Owner wants the global stores touched at all from a mission worker.
   - Recommendation: write the real CEPS event and UKDL entry (both in-repo, reviewable in the diff); prove the bus and recall legs in tmp; list the single global command per store in `04-EVIDENCE.md` for the Owner to run.
2. **Where does the lesson become session-visible?**
   - Known: injection lives in the installed clone, not this worktree (Pitfall 8).
   - Recommendation: gate at the recall level; add an Owner residual "verify `recall_block` injection on the installed clone"; do not edit `modules/gsd_x/cli.py` in this phase unless the Owner asks (that is a new wiring decision and a liveness-standard item).
3. **Is the Phase 3 downstream sha stable?**
   - Known: the slice branch tip is `958926324`; fix commits are `d1c7a1ee9` and `cd0b17ab5`.
   - Unclear: the Owner may squash on merge.
   - Recommendation: cite shas as "as of the reference-slice branch" and key the gate's linkage leg on existence, with UNKNOWN when the clone is absent.

## Recommended plan split

1. **04-01 records:** append the UKDL T-entry; drive `ceps.record_error` for the incident (category `scaffold`, evidence path pointing at `.planning/phases/03-*/03-EVIDENCE.md`); publish a bus finding to a tmp bus and record the exact command for the real one; run `run_flywheel` hermetically.
2. **04-02 gate:** `tools/test_hfpe_flywheel.py` with the legs in the Validation table, including the planted mutant and the git-status bracket; run it RED first (entry absent) then GREEN.
3. **04-03 evidence and residuals:** `04-EVIDENCE.md` with the commands and outputs, the Owner-side residual list (real bus publish, shared recall refresh, `recall_block` injection check on the installed clone, hook registration), and a note that no push, merge or issue closure occurred. Run `python modules/liveness/reachability.py` only if a new module is added (none is planned).

## Sources

### Primary (HIGH confidence, read or run this session)
- `vault/specs/human-first-value-realization.md:15`, `vault/specs/HFPE-PHASES.md:6`, `vault/specs/hfpe-owner-matrix.md`
- `tools/ceps.py` (lines 43-59, 119, 166, 360, 472, 533, 699, 914), `tools/ceps_capture.py`, `tools/ceps_test_gen.py`, `commands/ceps.md`
- `modules/parallel_mesh/pm_03_bus.py` (21-466), `modules/cdio/bus_bridge.py`, `hooks/pm03_publish_stop.js`, `hooks/session_start_hub.js:796-862`
- `modules/fable_distillation/fd_07_flywheel.py` (93-400), `ukdl_queue.py`
- `modules/gsd_x/recall.py` (78-561), `modules/usie/ratchet.py:146-165`
- `vault/knowledge_base/ukdl-universal.md` (entry format; `T-PRODUCERLESS-FIELD-001` at 4559)
- `.planning/phases/03-*/03-VERIFICATION.md`, `03-EVIDENCE.md`, `03-DISPOSITIONS.md`, `.planning/STATE.md`, `.planning/GEX44-PLANE.md`
- downstream reference-slice git log (`git -C /home/kobii/missions/hfpe-orcax-reference-slice log`), shas only
- recall probe run, output above

### Secondary / Tertiary
- None. No web search was needed; the phase is internal to this repo.

## Project Constraints (from CLAUDE.md)

- Hard rules are binding: HR-NOVELTY-001 (no new mega-system; this plan adds one gate and three records), HR-001 (do not write `~/.claude` or settings; document Owner-side registration), HR-SECRET-001..007 (no secrets, redact emissions), HR-CASCADE-002/003 (no destructive deletes, verify before commit), HR-OUTPUT-002 (DONE needs an observed passing run), HR-003 (commit bodies via a file, `git commit -F`).
- Reality Contract: no placeholders, mocks or empty catches in shipped code; the gate must carry a red-branch control (guard-without-a-test is a rumour).
- Liveness Standard: a new module must be reachable or declared; this phase adds a test script and data only.
- Owner-gated actions: no push, no merge, no issue closure, no UKDL promotion; hand-back is the branch.
- Privacy: no Orca X private detail in this repo; reuse only what `human-first-value-realization.md` already states.
- Known false positives: check `governance/KNOWN_FALSE_POSITIVES.md` first on any confusing hook signal (a CEPS "REJECTED capture-subprocess" advisory appeared on an unrelated sed command this session; it is tooling noise, not a Phase 4 finding).
- Gate output contract and exit codes: 0 all OK, 1 any FAIL, 2 any UNKNOWN; an unrun leg is never green.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - every module and entry point read, the recall path executed
- Architecture: HIGH for the hermetic path; MEDIUM for which global stores the Owner wants touched
- Pitfalls: HIGH for 1-7 (read in code), MEDIUM for 2-3 (merge and chunker behaviour not exercised with a real conflict)

**Research date:** 2026-12-05
**Valid until:** 2026-12-19 (the UKDL tail and `events.jsonl` move on every branch)
