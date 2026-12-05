# Phase 2: Tower candidate and inheritance (HF-11, HF-23 partial) - Research

**Researched:** 2026-12-05
**Domain:** modules/tower (constitutive family baselines, ratchet, done-gate) + Stop-hook enforcement
**Confidence:** HIGH on what exists at HEAD 3025165ab (every claim below was read or run this session); MEDIUM on the recommended design (a design choice, Claude's discretion)

<user_constraints>
## User Constraints (from 02-CONTEXT.md)

### Locked Decisions
None. (02-CONTEXT.md has no locked decisions; `## Implementation Decisions` holds only "Claude's Discretion".)

### Claude's Discretion
"No new enforcement hook: reuse family_donegate_stop (hooks/hook-dispatcher.js:304). Obligation applies only to families whose surface is user-facing (reuse Phase 1 applicability) and stays CANDIDATE until promoted. Depends on Phase 1 contract."

### Deferred Ideas (OUT OF SCOPE)
None.

Phase boundary (verbatim): "CANDIDATE obligation in modules/tower, enforced only through the existing tools/family_donegate_stop.py after promotion; a fresh-scaffold inheritance test; a weakening generation refused." Done-gate (verbatim): "fresh scaffold inherits the candidate; a weakening generation is refused; existing tower tests stay green."
</user_constraints>

## BLOCKING PREMISE CORRECTION (read first)

The phase text says "existing tools/family_donegate_stop.py" and "hooks/hook-dispatcher.js:304". **Neither exists at HEAD.** Measured this session:

- `tools/family_donegate_stop.py` is absent (`git ls-tree -r HEAD` has no match; `wc -l` -> No such file). [VERIFIED: filesystem + git]
- `hooks/hook-dispatcher.js` has no `family_donegate_stop` / `donegate` / `tower` string. [VERIFIED: grep]
- Phase 1 already recorded it: `vault/specs/hfpe-owner-matrix.md:32-34,39-40` ("UNKNOWN ... Phase 2 depends on this row"). [VERIFIED: Read]
- The script lives on a **history-unrelated lineage**: `git merge-base 4597c444c HEAD` and `git merge-base 4597c444c origin/main` both return nothing (rc=1). 4120 commits are reachable from 4597c444c and not HEAD; 2280 the other way. 4597c444c is on `origin/mission/humanistic-copy`, `mission/progexec`, `mission/uwre`, `mission/uwre-p1`, `mission/storage-deflation`, `origin/worktree-oi-autonomous`; bb4db9f45 on `origin/feature/host-interop`, `mission/anti-slop-web`, `mission/bcap-2*`. [VERIFIED: git]
- The spec's "line 304" is that line in **4597c444c**: `4597c444c:hooks/hook-dispatcher.js:304` is `{ exe: PY_EXE, script: '../skills/claude-power-pack/tools/family_donegate_stop.py', timeoutMs: 8000 },` and `:309` is `design_donegate_stop.py`. [VERIFIED: `git grep -n donegate 4597c444c -- hooks/hook-dispatcher.js`]

"No new enforcement hook" is still achievable, but Phase 2 must first **land the existing hook script and its dispatcher stanza from the other lineage**. Plans MUST label that work PORTED and everything else NEW.

## Summary

At HEAD, `modules/tower` already has everything the HF candidate needs except the candidate state itself: immutable per-family generations (`baselines.py`), a ratchet that detects weakening between generations (`ratchet.py`), a runnable check grammar (`checks.py`), a report-only judge (`donegate.py`), family membership (`families.py`), and the prompt-side writer of the `kind: family` consumption rows the Stop script reads (`modules/gsd_x/cli.py:99-146`). Missing: (1) the Stop script + dispatcher stanza (port), (2) any `candidate` entry status, (3) any write-time refusal of a weakening generation (today only detected afterwards by `verify_chain`), (4) any scaffold/inheritance path for a new family, (5) any tie to Phase 1's classifier.

I probed the port on a scratch copy (repo untouched): the 4597c444c script, loaded with only its root path changed, **runs correctly against HEAD's modules**. `cli.family_block(...)` wrote a `kind: family` row, `families_shown("S1") == ['web_surface']`, `decide()` judged web_surface/B4 and wrote a ledger row, and returned `None` (no block) because every B4 check at HEAD is prose/empty -> UNJUDGED (the Stop script never blocks on UNJUDGED). The stanza inserted after `output_contract_stop.js` (HEAD `hooks/hook-dispatcher.js:275`) lands at line 276 and `node --check` passes. [VERIFIED: ran in a /tmp scratch dir]

**Primary recommendation:** (1) Port `tools/family_donegate_stop.py` from 4597c444c byte-for-byte (sha256 `2f171c22f07fb33616c7d182208b21be7c4fa13fa3534304342824f69598819f`) plus the dispatcher stanza and the 3-line `cli._tower_dir` env fix, record all three as PORTED with source SHA, and re-test with a NEW hermetic suite (the ported `V-TASTE-STOP-*` gates cannot be copied verbatim). (2) Store the candidate as a `status: "candidate"` entry **inside a generation (hash-anchored, ratcheted) but excluded from `active_entries` (never judged, never blocks)**; promotion = a new generation written only by a new ratchet function with reason+authority that flips it to `auto`. (3) Make weakening refusal a write-time check in a NEW checked-write function (not by changing raw `write_generation`, which existing tests depend on). (4) Inheritance = a new-family scaffold function that seeds B0 from a candidate registry, gated by the Phase 1 classifier.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Candidate/promoted obligation record | modules/tower (baselines/ratchet) | vault/tower/baselines JSON | generations are the only persisted obligation record |
| Applicability (user-facing only) | modules/capability_runtime/human_first.py `classify` (Phase 1) | modules/tower caller | Phase 1 owns the one classifier; tower calls it |
| Enforcement at turn end | tools/family_donegate_stop.py (ported) via Stop-chain | modules/tower/donegate.judge | spec forbids a new hook |
| Weakening refusal | modules/tower/ratchet (new checked write) | tools/family_baseline.py CLI | ratchet owns the diff taxonomy (ratchet.py:72-91) |
| Scaffold inheritance | modules/tower (new scaffold fn) | tools/family_baseline.py | B0 construction already lives in `family_baseline.build_b0` |

## Standard Stack

No external packages: stdlib Python 3 (`json os hashlib re dataclasses`) + in-repo modules. Node only for `node --check hooks/hook-dispatcher.js`. Package legitimacy gate: not applicable (nothing installed).

### Core (in-repo, read this session)
| Module | Role | Key lines |
|--------|------|-----------|
| `modules/tower/baselines.py` | generations, `active_entries`, `write_generation` | `REQUIRED` :34; `active_entries` :122-127; `write_generation` :164-222 |
| `modules/tower/ratchet.py` | `diff`, `verify_chain`, `revert`, `promote` | `check_rung` :50-57; `_active` :68-69; `diff` :72-91; `_recorded` :94-99; `verify_chain` :120-136; `promote` :164-183 |
| `modules/tower/checks.py` | check grammar | `STATIC_KINDS` :53; `_evaluate` :108-156 |
| `modules/tower/donegate.py` | report-only `judge()` | :45-80 |
| `modules/tower/families.py` | `load_families`, `classify_prompt`, `repo_family_report` | :65-99, :136-175 |
| `modules/tower/select.py` | injection ceiling 8 entries/1400 chars | :26-27; `_rank` :46-50 |
| `modules/gsd_x/cli.py` | `family_block` writes `kind: family` rows | :99-146 (row :135-137) |
| `modules/capability_runtime/human_first.py` | `classify(description, changed_files=None, declared_kind="") -> Surface(state, kind, reasons, evidence)`; states `applicable`/`not_applicable`/`unknown`; kill switch `CPP_HF_VALUE` | :31-33, :51-54, :154 |

### Ported (absent at HEAD)
| File | Source | Notes |
|------|--------|-------|
| `tools/family_donegate_stop.py` | `4597c444c` (history: bb4db9f45 -> 7e56cf5c9 member-only fix -> 4597c444c ASCII JSON), sha256 `2f171c22...819f` | stdlib only; imports donegate/families lazily |
| dispatcher stanza | `4597c444c:hooks/hook-dispatcher.js:297-304` | one `{ exe: PY_EXE, script: '../skills/claude-power-pack/tools/family_donegate_stop.py', timeoutMs: 8000 }` + comment |
| `cli._tower_dir` honouring `CPP_TOWER_STATE_DIR` | `4597c444c:modules/gsd_x/cli.py` | 3 lines |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Candidate inside a generation (`status: candidate`) | Candidate outside generations (doc/JSON under `vault/tower/candidates/`; precedent `4597c444c:vault/tower/candidates/ecommerce_storefront.md`, prose only) | Outside = no judge change but unanchored, so "weakening refused" has nothing to protect. Recommend inside. |
| `git cherry-pick bb4db9f45..4597c444c` | file-level port | cherry-pick on unrelated histories drags in the Taste/CDIO lineage (see below) |

## Port feasibility (script + dispatcher stanza + tests onto HEAD)

**Verdict: feasible as a file-level port; NOT as cherry-pick/merge.** [VERIFIED by probe]

1. **History.** No merge base. `git show bb4db9f45 --stat` touches 13 files: `modules/cdio/taste.py` (478 lines, absent at HEAD), `vendor/skills/design-taste-frontend/*`, `modules/tower/checks.py` (`taste:` kind), `modules/tower/families.py` (`skills` field), `modules/gsd_x/cli.py`, `vault/tower/families/web_surface.json`, `tools/test_taste_absorption.py`, `tools/family_donegate_stop.py`, dispatcher. Do not cherry-pick.
2. **What the script needs from HEAD (all present).** `donegate.judge(fam, cwd, not_applicable=na)` returning `entries[].{entry_id,verdict,requirement,detail}` + `judged_under` (HEAD donegate.py:45-80); `families.repo_family_report(cwd, [Family...])` -> `{"in","unjudged"}` (HEAD families.py:136); `donegate.VIOLATED`; `consumption.jsonl` rows `kind=="family"` + `sid` (HEAD cli.py:135-137).
3. **What HEAD lacks from the other lineage and does not need:** `baselines.record_retrieval/retrieved_ids`, `donegate.knowledge_unmet/content`, `ratchet.promote_with_evidence`, `checks taste:`, `families.skills`. The script does not touch them.
4. **One real incompatibility.** The script's `_state_dir()` honours `CPP_TOWER_STATE_DIR`; HEAD's writer `modules/gsd_x/cli.py:39-42` hard-codes `Path.home()/.claude/state/tower`. 4597c444c's cli.py fixes it (review finding L1: writer and reader disagreeing on the directory lets a test write the live ledger while asserting on a private one). Port that change, or tests must monkeypatch `cli._tower_dir` as `tools/test_tower_inheritance.py:73-75` does.
5. **Dispatcher.** HEAD's Stop-chain begins at `hooks/hook-dispatcher.js:166`; `output_contract_stop.js` is :275; the stanza lands at :276. It will NOT be line 304. Key tests on the script-path string, not a line number (the other lineage's `V-TASTE-WIRED` does `"tools/family_donegate_stop.py" in disp[i:i+20000]` after `'Stop-chain': [`). Do NOT port the `design_donegate_stop.py` stanza (:309): it needs `modules/cdio/taste` and a cdio-reviewer record.
6. **Live activation is Owner-side.** The live dispatcher is `~/.claude/hooks/hook-dispatcher.js` ("Live only after Copy-Item canonical->live (T-HOOK-DISPATCHER-DRIFT-001)" in the dispatcher comments). Project HR-001 forbids the agent writing under `~/.claude/`; the plan documents the registration step. The Phase summary must say "wired in the repo dispatcher; live after the Owner copies it".
7. **Tests cannot be ported verbatim.** The stop gates are `V-TASTE-STOP-*` inside `4597c444c:tools/test_taste_absorption.py` (imports `modules.cdio.taste`; relies on web_surface B5+ entries `web_surface-privacy-page-linked` / `-terms-page-linked`, absent at HEAD). `V-HSA-*` in `test_hook_stdout_ascii.py` exercises design scripts too (FAMILY is one of three scripts, :27, :88). The BEHAVIOURS are portable; write a new suite. Behaviours to re-create (from `test_taste_absorption.py:330-366`): reads rows from the real writer (READS-WRITER); blocks a VIOLATED turn (BLOCKS); a second identical Stop does not block (NO-LOOP); `stop_hook_active` -> None (ACTIVE); unrelated session -> None (UNRELATED); repo proven outside family -> skipped + ledgered (NON-MEMBER-SKIPPED); `NO APLICA: <id>: <reason>` yields NOT_APPLICABLE verdicts and the same repo without the lines blocks (NA / NA-CONTROL); ledger has block rows (LEDGER); cp1252 stdout survives (V-HSA, `ensure_ascii=True`).

### Ported vs New ledger (record in SUMMARY and the owner matrix)
| Item | Status | Source |
|------|--------|--------|
| `tools/family_donegate_stop.py` | **PORTED**, byte-identical | 4597c444c, sha256 `2f171c22...819f` |
| dispatcher Stop-chain stanza | **PORTED** (new line number) | 4597c444c:hooks/hook-dispatcher.js:297-304 |
| `cli._tower_dir` env honouring | **PORTED** | 4597c444c:modules/gsd_x/cli.py |
| `candidate` status, exclusion from enforcement, promotion fn | **NEW** | this phase |
| write-time refusal of weakening | **NEW** | this phase |
| scaffold + inheritance | **NEW** | this phase |
| HF entry, evaluable check, applicability tie | **NEW** | this phase |
| stop-hook behavioural tests | **NEW** (behaviours derived from V-TASTE-STOP-*) | this phase |
| `design_donegate_stop.py`, `taste:` kind, `skills`, `knowledge_unmet` | NOT ported | out of scope |

## Architecture Patterns

### How obligations are represented today (HF-11 anchor)
- **Family** = `vault/tower/families/<id>.json` (`id, name, triggers, anti_triggers, repo_markers, delegate`), loaded by `families.load_families` (families.py:65-80). Five at HEAD: business_round, kobiicraft_mode, persistent_state, web_surface, wii_homebrew. [VERIFIED: ls]
- **Generation** = `vault/tower/baselines/<family>/B<n>.json`, immutable, create-if-absent by hard link (baselines.py:164-222). Core fields `_CORE = ("family","generation","parent","parent_sha256","created_at","reason","entries")` (baselines.py:160-161); `extra` cannot override them.
- **Entry** requires `REQUIRED = ("id", "requirement", "why", "origin", "class")` (baselines.py:34); optional `check`, `status`. Real example (web_surface B4): `"class": "D"`, `"check": "curl -s -o /dev/null -w '%{http_code}' https://<real-domain> == 200"` (prose -> UNJUDGED), `"status": "reviewed"`. [VERIFIED: printed from B4.json]
- **Status values in use:** `reviewed` (B0, `family_baseline.py:70`), `auto` (ratchet.promote default, ratchet.py:177 `dict({"status": "auto", "check": ""}, **e)`), `reverted` (ratchet.revert :156). Code branches only on `reverted` (`baselines.active_entries` :127, `ratchet._active` :69) and on `reviewed`-vs-other in `select._rank` (:49). **`candidate` appears nowhere in modules/tower or its tests** (only prose at baselines.py:68,73). [VERIFIED: git grep]
- **Enforcement set** = `active_entries` = newest generation, `status != "reverted"` (baselines.py:122-127); `judge` judges every one (donegate.py:54-70).
- **Verdicts:** APPLIED_VERIFIED / VIOLATED / DELEGATED / NOT_APPLICABLE (caller-declared with reason) / UNJUDGED (prose, empty, unreadable, N/A without reason) (donegate.py:8-16, `_FROM_CHECK` :42). `would_block` counts VIOLATED **and UNJUDGED** (:78) but the Stop script blocks **only on VIOLATED** (script docstring).
- **Check grammar:** `file:` `glob:` `regex:<relpath>::<pattern>` can PASS/FAIL; `registry:` `test:` -> DELEGATED (checks.py:10-26,53-54). `regex:` on a missing file -> UNREADABLE (checks.py:131-135) -> UNJUDGED -> does not block; `file:` on a missing file -> FAIL -> VIOLATED -> blocks (checks.py:156).

### What "promotion" means
`ratchet.promote(family, new_entries, reason, authority)` (ratchet.py:164-183): `_need` requires non-empty reason and authority (:139-143); refuses entries lacking REQUIRED fields, duplicate ids, or an empty list; writes **B<n+1> = current entries + new entries with `status: auto`** and `extra={"promoted_by": authority}`. The entry is then in `active_entries` and judged immediately. `family_baseline.py review` lists `auto` entries awaiting Owner review (:96-111). `vault/tower/HANDOFF_W14_CONSTITUTIVE.md:12` documents it. Today there is no "known but not enforced" tier: a rule is absent or enforced. Phase 2 adds that tier.

### What a "weakening generation" is, and where refusal fits
`ratchet.diff(parent, child)` (ratchet.py:72-91), for every entry ACTIVE in the parent:
- WITHDRAWN (id gone), REVERTED (status -> reverted), WEAKENED (`check_rung` rises: 0 evaluable -> 1 delegated -> 2 prose/empty; :85-86), CHECK_CHANGED (check string changed at same/higher rung; :87-88), REWORDED (requirement text changed; :89-90), plus DUPLICATE_ID (:124-125).
Each is a regression unless the child's `changes[<id>]` has a `kind` plus non-empty `reason` and `authority` (`_recorded` :94-99). The parent's bytes are anchored via `parent_sha256` (TAMPERED if edited later; LF and CRLF both accepted, baselines.py:147-156).

**Refusal today: nowhere at write time.** `bl.write_generation` runs no ratchet check (baselines.py:164-222). `tools/test_tower_ratchet.py:110-135` deliberately writes weakening generations with raw `bl.write_generation` to prove `verify_chain` DETECTS them (V-TRAT-WITHDRAWN, -REVERTED-UNRECORDED, -WEAKENED, -REWORDED). Only `revert/promote` refuse, and they cannot weaken. `judge()` computes `chain_ok` (donegate.py:76) but nothing consumes it and the Stop script ignores it.

**Consequence:** "a weakening generation is refused" needs a NEW checked-write path. Do NOT make `write_generation` refuse (it would break the four V-TRAT raw-write gates and V-BGEN-*). Add e.g. `ratchet.write_checked(family, entries, reason, authority, changes, root)`: build the child, run `diff(parent, child)`, raise `RatchetRefusal` and write NOTHING if any change lacks a recorded reason+authority. Mirror the existing refusal idiom (test_tower_ratchet.py:100-104: `refused and bl.generations(fam, root=root) == before`). Because `diff()` iterates only parent-**active** entries (`_active`, ratchet.py:68-69), candidates must be tracked by `_active` (exclude only `reverted`) or a candidate can be silently withdrawn.

### Recommended design (discretion area; prescriptive so tasks can be tied to it)
1. **Entry shape.** An HF entry with `"status": "candidate"`, REQUIRED fields, an evaluable `check` (a `file:DESIGN.md` entry and/or `regex:DESIGN.md::(?m)^value:` -- see Pitfall 3), and an `applies_when` marker naming `modules.capability_runtime.human_first.classify`. `origin` must cite a real repo-relative file+line with `origin.quote` (baselines.verify_origin :62-97); the planner re-opens the cited line, do not cite from this document.
2. **Enforcement split.** `baselines.active_entries` (:122-127) excludes `status in ("reverted","candidate")`; add `baselines.candidate_entries(family)`; `ratchet._active` (:68-69) keeps candidates (excludes only `reverted`) so `diff` tracks them. `judge()` never sees candidates, so they cannot VIOLATE and the Stop script cannot block on them: "enforced only after promotion" holds structurally, not via a flag the hook must remember. `select_for_injection` must not inject candidates. **Audit every `active_entries` caller first** (`select`, `donegate`, `gsd_x/cli.py:112`, `tools/family_baseline.py`, `tools/test_tower_*`, `tools/test_founder_os_ratchet.py`) -- I only enumerated by name (A3).
3. **Promotion.** New `ratchet.promote_candidate(family, entry_id, reason, authority)`: writes B<n+1> flipping `candidate`->`auto`, requires reason+authority, requires a rung-0 check (so it can actually VIOLATE), records `changes[id]`.
4. **Applicability (only user-facing).** Call Phase 1's `classify(description, changed_files, declared_kind)`; map `not_applicable` AND `unknown` to a NOT_APPLICABLE verdict with the state in the detail (Phase 1 decision, 01-01-SUMMARY: "unknown, absent, unavailable and unrecognised gate states all map to NOT_APPLICABLE ... applicable without evidence is refused as unknown"). `judge` already accepts `not_applicable={id: reason}` (donegate.py:45-47,56-62), so the HF applicability can be passed in as a caller-built N/A map and **judge's contract does not change**. Inputs: the Stop payload has no prompt text; use `git status --porcelain`/`git diff --name-only` in `cwd` (bounded; classify caps at `_MAX_FILES=500`, `_MAX_PATH=500`, human_first.py:38-40). Option (open Q4): have `family_block` (which sees the prompt) record the classifier verdict in its `kind: family` row so Stop reads a verdict computed from real prompt text. Honour `CPP_HF_VALUE` (human_first.py:51-54).
5. **Which family carries it.** The Stop script judges only families the session was *shown* (a `kind: family` row, written only when `fm.classify_prompt` matched the prompt, cli.py:112-137). The HF obligation must live in a family whose triggers match real prompts. (A) NEW family `human_first_value` (EN/ES end-user triggers, headless anti-triggers) -- recommended. (B) web_surface B5 -- avoid (Pitfall 2).
6. **Inheritance (HF-23 partial).** There is no scaffold code in modules/tower (`git grep -i scaffold -- modules/tower tools/test_tower_*.py` is empty). A new family is built by hand today: families JSON + `family_baseline.build_b0(family, src)` (family_baseline.py:38-82; gen 0, entries `reviewed`). **Recommended meaning:** a new function (e.g. `scaffold_family`) writes the family JSON and B0, **seeding B0 with every registered candidate whose applicability holds for the new family's surface** (classifier on the family description/kind). Inheritance test: scaffold a user-facing family in a temp root -> B0 contains the HF candidate, `status == "candidate"`, not in `active_entries`; scaffold a headless family -> absent (negative pole); kill switch off -> absent; resulting chain verifies OK. Candidate registry: a small versioned file under `vault/tower/` read by the scaffold function. Open Q1 flags the alternate reading (project/DESIGN.md scaffold, which Phase 1 plan 03 already covered inertly via `modules/design-md/DESIGN.md.template`).

### System data flow
```
prompt -> UserPromptSubmit -> gsd_x.cli.family_block (classify_prompt on family triggers)
            writes {"kind":"family","sid",family,...} -> $CPP_TOWER_STATE_DIR/consumption.jsonl
turn end -> Stop-chain -> tools/family_donegate_stop.py [PORTED]
            families_shown(sid) <- consumption.jsonl
            repo_family_report(cwd): skip family proven OUT of repo (ledger "skipped")
            NO APLICA lines (last assistant message) -> not_applicable map
            donegate.judge(family, cwd, not_applicable)
                active_entries(family)  <- excludes candidate/reverted        [NEW]
                checks.evaluate -> PASS/FAIL/DELEGATED/UNJUDGED
            VIOLATED -> {"decision":"block"} once per (session,family,violated-set); never if stop_hook_active
            every judgement -> donegate_stop.jsonl
Promotion:   ratchet.promote_candidate -> B<n+1> (candidate -> auto), reason+authority   [NEW]
Weakening:   ratchet.write_checked -> diff(parent, child) -> RatchetRefusal, nothing written [NEW]
Inheritance: scaffold_family -> B0 seeded with applicable candidates (Phase 1 classify)  [NEW]
```

### Anti-Patterns
- A flag the hook must remember (e.g. `candidate: true` filtered in the Stop script). Put the exclusion in `active_entries`.
- Making `write_generation` refuse (breaks the raw-write drills).
- Re-deriving "user-facing" inside modules/tower. Call `human_first.classify`.
- A prose check on the HF entry (UNJUDGED never blocks; the obligation would be decorative).
- Asserting dispatcher line numbers in tests.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Detecting a weakened rule | second diff | `ratchet.diff` / `check_rung` | taxonomy + `changes[id]` record already tested (V-TRAT-*) |
| Immutable generation write | custom file write | `baselines.write_generation` | hard-link create-if-absent, parent anchor, duplicate-id refusal, race-proof |
| Evaluating a rule | new check kind | `file:` / `regex:` | only static kinds PASS/FAIL; root-confined (`_inside`, checks.py:82-91) |
| "Is this user-facing" | new lexicon | `human_first.classify` | Phase 1 owns it; three-state, bounded, kill-switched |
| Blocking at turn end | new hook | ported `family_donegate_stop.py` + Stop-chain | once-per-set, no-loop, fail-open already solved |
| Hashing a generation | `sha256(raw)` | `baselines.generation_sha256` (:135-144) | LF-normalised; raw hashing made verdicts checkout-dependent |

## Runtime State Inventory (phase creates persisted state)

| Category | Items Found | Action Required |
|----------|-------------|-----------------|
| Stored data | `vault/tower/baselines/<family>/B<n>.json` (git-tracked); live ledgers `~/.claude/state/tower/{consumption,donegate_stop}.jsonl`, `donegate-stop-<sid>.seen` (untracked) | new generations = code edits; tests redirect via `CPP_TOWER_STATE_DIR` (needs the `_tower_dir` port) |
| Live service config | None -- verified: no external service | none |
| OS-registered state | live `~/.claude/hooks/hook-dispatcher.js` lacks the stanza until the Owner copies it | Owner step, documented not performed (HR-001) |
| Secrets/env vars | optional switches `CPP_FAMILY_DONEGATE` (ported script), `CPP_HF_VALUE`, `CPP_TOWER_STATE_DIR`; no secrets | document |
| Build artifacts | `__pycache__` only | run python with `-B` |

## Common Pitfalls

### Pitfall 1: Landing the port turns a Phase 1 gate red
`tools/test_human_first_value.py:1476-1509` asserts the two stop scripts are UNKNOWN/absent and checks the matrix text including `MISSING symbol=family_donegate_stop in=hooks/hook-dispatcher.js`. Adding the script/stanza without editing `vault/specs/hfpe-owner-matrix.md` rows 32-34 AND that gate fails `V-HF-MATRIX-PREMISES`. Update both in the same commit; keep `design_donegate_stop.py` UNKNOWN.

### Pitfall 2: The real web_surface chain is already TAMPERED at HEAD
`python3 tools/family_baseline.py verify web_surface` -> `TAMPERED B3`, `TAMPERED B4`, "REGRESSED". Measured: B3's recorded `parent_sha256` `ee3d132d7d05...` != current B2 `623d58f04eeb...`; B4's `db89f3c2c604...` != current B3 `63f0b3fff68d...`; files are LF in index and worktree. This is the cause of the pre-existing `V-TRAT-REAL-CHAINS` failure. Do NOT add the candidate as web_surface B5, do NOT fix the chain here, do NOT make `chain_ok` a blocking input.

### Pitfall 3: UNJUDGED and UNREADABLE never block
The Stop script blocks only on VIOLATED. `regex:DESIGN.md::...` on a repo with no DESIGN.md is UNREADABLE -> UNJUDGED -> silence. To violate on "applicable surface without `value:`", pair a `file:DESIGN.md` entry (FAIL when absent) with the `regex:` entry, or state that no-DESIGN.md is unjudged. At HEAD every stored B0 check is prose/empty (`test_tower_checks` real-population line: `UNRUNNABLE_PROSE: 41, EMPTY: 29, evaluated: 0`) and my probe `decide()` returned None for web_surface/B4: **the gate has never blocked on real HEAD data**. The Phase 2 proof needs a hermetic family with an evaluable HF check, and the SUMMARY must say honestly that no existing family enforces anything today.

### Pitfall 4: The Stop script judges only families the session was shown
No `kind: family` row -> `families_shown` empty -> `decide` returns None. A candidate/promoted HF entry in a family whose triggers never match prompts is unreachable. Prove reach through the real `cli.family_block` writer (rows never hand-shaped, per V-TASTE-STOP-READS-WRITER).

### Pitfall 5: Hermetic state dir
Until `cli._tower_dir` honours `CPP_TOWER_STATE_DIR`, a test sets one directory and the writer uses another. Port the fix.

### Pitfall 6: Baseline-red tests are Windows-path artifacts, not Phase 2 regressions
"Existing tower tests stay green" must be measured as NO CHANGE from this baseline (HEAD 3025165ab, this host, run one at a time):

| Command | Result at HEAD |
|---------|---------------|
| `python3 -B tools/test_tower_capsule.py` | 16/16, rc 0 |
| `python3 -B tools/test_tower_checks.py` | 23/23, rc 0 |
| `python3 -B tools/test_tower_donegate.py` | 10/10, rc 0 |
| `python3 -B tools/test_tower_select.py` | 15/15, rc 0 |
| `python3 -B tools/test_tower_o4.py` | rc 0 (8 PASS lines; contains "CLAIM NOT PROVEN" prose, not a failure) |
| `python3 -B tools/test_tower_ratchet.py` | **21/22, rc 1**: FAIL `V-TRAT-REAL-CHAINS` (Pitfall 2) |
| `python3 -B tools/test_tower_inheritance.py` | **rc 1**: `IndexError` at line 264 (`drive[0]` on a POSIX path; Windows-only MSYS gate) |
| `python3 -B tools/test_family_injection.py` | 26/26, rc 0 |
| `python3 -B tools/test_family_baselines.py` | **rc 3 INVALID** (subjects are `C:\Users\...` paths missing here) |
| `python3 -B tools/test_baseline_generations.py` | **15/16, rc 1**: `V-BGEN-REAL-B0-CITATIONS-HOLD` FILE_MISSING for 70 Windows-path origins |
| `python3 -B tools/test_founder_os_ratchet.py` | **5 failures** (`business_round` B0 citation test) |

The gate = identical pass/fail set before and after. Do not try to fix these here.

### Pitfall 7: Existing origins are Windows paths
Real entries cite `C:\Users\User\.claude\skills\...`, so `verify_origin` returns FILE_MISSING on this host. A new entry must cite a repo-relative existing file and carry `origin.quote`, or `build_b0`-style verification drops it (family_baseline.py:55-61).

### Pitfall 8: Never edit a generation after writing
Immutability + child anchor: hand-fixing B0 after B1 exists reads TAMPERED. Write each generation once, from a function.

### Pitfall 9: Liveness standard
`python3 -B modules/liveness/reachability.py` already lists `tower/donegate` and `tower/ratchet` as ORPHAN at HEAD. The wired Stop script makes donegate reachable. A new tower module must be reachable or declared in `vault/liveness/reachability_registry.json`; prefer adding functions to existing modules.

## Code Examples

Port probe (read-only, scratch dir; confirms HEAD compatibility):
```python
# Source: executed this session against HEAD; script from `git show 4597c444c:tools/family_donegate_stop.py`
os.environ['CPP_TOWER_STATE_DIR'] = D + '/state'
cli._tower_dir = lambda: pathlib.Path(D + '/state')   # needed only until the _tower_dir fix is ported
cli.family_block("build a landing page for the website", {"session_id": "S1"})  # writes kind=family row
m.families_shown("S1")                                  # -> ['web_surface']
m.decide({"session_id": "S1", "cwd": repo, "transcript_path": ""})  # -> None (all B4 checks UNJUDGED)
```
Dispatcher stanza to port (4597c444c:hooks/hook-dispatcher.js:297-304, comment shortened):
```js
// Family done-gate at turn end ... Kill switch: CPP_FAMILY_DONEGATE=off.
{ exe: PY_EXE, script: '../skills/claude-power-pack/tools/family_donegate_stop.py', timeoutMs: 8000 },
```
Existing refusal-test idiom (tools/test_tower_ratchet.py:100-104): assert `refused and bl.generations(fam, root=root) == before`.
Existing weakening fixture (test_tower_ratchet.py:122-127): parent from `_e()` entries, then `bl.write_generation(fam, g, "soften c", root=root)`, assert `_kinds(rt.verify_chain(...)) == [("c", rt.WEAKENED)]`.

## State of the Art

| Old | Current | Impact |
|-----|---------|--------|
| Done-gate informational ("run /family-done-gate", nothing ran it) | Stop-hook judges at turn end (other lineage, bb4db9f45, 2026-11-16) | needs porting here |
| Raw generation write, detect later | Phase 2 adds refuse-at-write | new |
| Prose checks in B0 | `file/glob/regex` evaluable | only evaluable checks can block |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | "Fresh scaffold" = a new tower-family scaffold (family JSON + B0), not a project/DESIGN.md scaffold | Design 6 / Open Q1 | inheritance test targets the wrong artifact |
| A2 | A new family `human_first_value` beats web_surface B5 | Design 5 | Owner may want it inside existing families |
| A3 | Excluding `candidate` from `active_entries` is safe for all callers | Design 2 | an un-audited caller may rely on the old set |
| A4 | Changed files from `git status` in cwd suffice for `classify` at Stop time | Design 4 | classifier often `unknown` -> obligation silently inert |
| A5 | Owner wants the stanza in the repo dispatcher only; live copy is Owner-side | Port 6 | if live activation is expected in-phase, HR-001 forbids the agent doing it |

## Open Questions

1. **What is the "fresh scaffold"?** Tower has no scaffold code. Recommended reading A1; confirm at plan time.
2. **Port fidelity.** Recommended: byte-identical file port + stanza + `_tower_dir` fix as plan wave 1, recorded PORTED with source SHA. Merging the unrelated lineage is infeasible (no merge base, 4120 foreign commits).
3. **Which family hosts the candidate** (new vs existing)? Recommend new (Pitfall 2).
4. **Applicability input at Stop time:** changed files only vs a verdict recorded at prompt time in the `kind: family` row (small `gsd_x/cli.py` writer change). Planner decision.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| python3 | all tests | yes | /usr/bin/python3 | -- |
| node | `node --check` | yes | v18 (`node --check` ran OK) | -- |
| git | history probes | yes | -- | -- |
| ripgrep | not used | unreliable (spec: times out) | -- | `git grep` |

Host constraint (spec): shared checkout with a live writer and tight RAM; run suites one at a time.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | standalone gate scripts (`_check(gate, cond, evidence, diagnostic)` + `TOWER_*_PASS=n/m` footer, exit 0 = all pass); Phase 1 suite `tools/test_human_first_value.py` |
| Config file | none; run `python3 -B tools/<file>.py` from repo root |
| Quick run | `python3 -B tools/test_tower_hf_candidate.py && python3 -B tools/test_tower_donegate.py && python3 -B tools/test_tower_ratchet.py` (ratchet: only the known V-TRAT-REAL-CHAINS failure) |
| Full suite | the 11-command table in Pitfall 6 + `python3 -B tools/test_human_first_value.py` + `python3 -B tools/test_gsd_x.py` + `node --check hooks/hook-dispatcher.js` |

### Behaviour -> Test Map
(No REQ-IDs supplied beyond HF-11 and HF-23 "partial"; behaviours come from the done-gate. New gates go in ONE new file `tools/test_tower_hf_candidate.py`, ids `V-TCAND-*`, hermetic temp roots, `CPP_TOWER_STATE_DIR` redirected.)

| Behaviour | Type | Command | Exists? |
|-----------|------|---------|---------|
| Port: script present, sha256 == 2f171c22...819f | structural | `python3 -B tools/test_tower_hf_candidate.py` (V-TCAND-PORT-SHA) | no, Wave 0 |
| Port: dispatcher Stop-chain contains the script path string; `node --check` passes | structural | same + `node --check hooks/hook-dispatcher.js` | no |
| Stop script: blocks VIOLATED turn of a shown session; once per set; not under `stop_hook_active`; silent for unrelated session; `NO APLICA` honoured with control; non-member repo skipped; ledger rows; cp1252 stdout | behavioural via real `cli.family_block` | same (V-TCAND-STOP-*) | no |
| Candidate stored with `status == "candidate"`; NOT in `active_entries`; not injected; judge omits it; Stop cannot block on it; positive control: same entry as `auto` DOES block | unit + drill | same (V-TCAND-INERT, -INERT-CONTROL) | no |
| Promotion: reason+authority required (refusal writes nothing); rung-0 check required; B<n+1> `auto` with `changes` record; after promotion Stop blocks when the HF check VIOLATES | unit + e2e | same (V-TCAND-PROMOTE-*) | no |
| Applicability: user-facing -> applies; headless/library/CLI -> NOT_APPLICABLE; `unknown` -> NOT_APPLICABLE with state visible; `CPP_HF_VALUE=off` -> inert | unit, real `human_first.classify` | same (V-TCAND-APPLIES-*) | no |
| Weakening refused: checked write that withdraws/reverts/weakens/check-changes/rewords the candidate or promoted entry without reason+authority raises `RatchetRefusal`, `generations()` unchanged; with a recorded reason+authority accepted (control) | unit | same (V-TCAND-REFUSE-*) | no |
| Raw `write_generation` weakening still detected by `verify_chain` | existing | `python3 -B tools/test_tower_ratchet.py` (V-TRAT-WITHDRAWN..REWORDED PASS) | yes |
| Fresh scaffold inherits: user-facing family B0 holds candidate; headless absent; kill switch absent; chain verifies OK | e2e temp root | same (V-TCAND-INHERIT-*) | no |
| Owner matrix + Phase 1 gate updated, not red | regression | `python3 -B tools/test_human_first_value.py` (47/47 per 01-02 summary; re-measure before editing) | yes |
| Existing tower suites unchanged | regression | Pitfall 6 table, compare pass/fail sets | yes |
| Mutation proof (Phase 1 idiom, harness in `tools/test_human_first_value.py`): sever the `active_entries` exclusion, the checked-write diff call, the applicability call, the dispatcher stanza; each must turn a named gate red | mutation | mirror 01-03 harness (SHA-256 restore, exactly-once anchors, positive control) | no |

### Sampling Rate
- **Per task commit:** quick run above.
- **Per wave merge:** full table, one suite at a time.
- **Phase gate:** pass/fail set identical to Pitfall 6 except the new suite fully green; `python3 -B modules/liveness/reachability.py` shows no NEW orphan; then `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tools/test_tower_hf_candidate.py` (all V-TCAND-*)
- [ ] hermetic temp-root helper in the `_e()`/`fresh()` shape of tools/test_tower_ratchet.py:44-57 (copy the shape, do not import the test file)
- [ ] `cli._tower_dir` env fix (hermetic Stop tests)
- [ ] owner-matrix rows 32-34 and `V-HF-MATRIX-PREMISES` update (Pitfall 1)

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2/V3 Authn/Session | no | -- |
| V4 Access Control | partly | promotion needs non-empty `authority` (ratchet `_need` :139-143); it is a recorded string, not an authenticated identity -- say so |
| V5 Input Validation | yes | `checks._inside` confines file/regex/glob to repo root and resolves symlinks (checks.py:82-91,137-147); Stop script parses payload in try/except, fail-open; classifier bounded; `NA_RX` parsing of model text |
| V6 Cryptography | no | SHA-256 via `hashlib` only |

| Threat | STRIDE | Mitigation |
|--------|--------|------------|
| Model writes `NO APLICA: <id>: <reason>` to dodge | Tampering/Repudiation | reason required; every verdict + `na` ledgered; reason is self-asserted (known limit) |
| Weakening via raw `write_generation` | Tampering | new checked write refuses; `verify_chain` still detects raw writes; chain_ok report-only (Pitfall 2) |
| Hostile `check` escaping repo root | Elevation | REFUSED_PATH already |
| State-dir env poisoning | Tampering | test-only use of `CPP_TOWER_STATE_DIR` |
| Stop hook costs the user their turn | DoS | fail-open, exit 0, once-per-set, timeout 8000 ms |

## Project Constraints (from CLAUDE.md)
- Global: Ley 26 (>1 file = plan first); Reality Contract (no placeholders/empty catch; every promoted entry has an evaluable check); Regla 12 (same failing call shape twice -> pivot); DONE needs observed evidence; after each commit check `git log -1 --format='%s'`; commit via `git commit -F file` (HR-003, never heredoc `-m`); end commits with the session's attribution line.
- Project: Liveness Standard (Pitfall 9); HR-001 (no writes under `~/.claude/`; document the Owner step); HR-CASCADE-003 / HR-OUTPUT-002 (no done claim or commit without observed test PASS); HR-PREMISE-001 (verify premises; this research found the central premise false); HR-CONTEXT-001 (verify planned outputs exist); HR-NOVELTY-001 (extend modules/tower, no new mega-system); KNOWN_FALSE_POSITIVES.md updated the same session a new one is found.
- `git grep`, not ripgrep, on this host; python with `-B`.
- Spec rollback: the obligation stays CANDIDATE until promoted; one commit per slice; nothing merges or deploys without the Owner.

## Sources

### Primary (HIGH: read or executed this session)
- modules/tower/{families,baselines,ratchet,checks,donegate,select,__init__}.py; modules/gsd_x/cli.py:36-146; modules/capability_runtime/human_first.py:1-60
- tools/family_baseline.py; tools/test_tower_ratchet.py; tools/test_tower_inheritance.py
- vault/specs/human-first-value-realization.md; vault/specs/HFPE-PHASES.md; vault/specs/hfpe-owner-matrix.md; vault/tower/HANDOFF_W14_CONSTITUTIVE.md
- .planning/phases/01-*/01-0{1,2,3}-SUMMARY.md; 02-CONTEXT.md
- git: `show bb4db9f45`; `show 4597c444c:tools/family_donegate_stop.py`, `:tools/test_taste_absorption.py`, `:tools/test_hook_stdout_ascii.py`, `:vault/tower/candidates/ecommerce_storefront.md`; diffs bb4db9f45..4597c444c and HEAD..4597c444c for modules/tower, gsd_x/cli.py, dispatcher; merge-base/branch probes
- Executed: the baseline test table, `family_baseline.py verify web_surface`, `node --check` on a scratch dispatcher copy, a scratch port probe

### Secondary / Tertiary
None. No web or Context7 lookups were needed (no external library).

## Metadata

**Confidence:** existing mechanism HIGH (read directly); port feasibility HIGH (probed); recommended design MEDIUM (design choice; A3 caller audit unfinished); pitfalls HIGH (each measured).
**Research date:** 2026-12-05. **Valid until:** ~7 days (shared checkout with a live writer; HEAD moves).
