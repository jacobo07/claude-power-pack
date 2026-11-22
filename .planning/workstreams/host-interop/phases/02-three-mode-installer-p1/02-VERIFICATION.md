---
phase: 02-three-mode-installer-p1
verified: 2026-11-23T00:00:00Z
status: gaps_found
score: 3/4 roadmap success criteria verified
covered_files:
  - ".planning/workstreams/host-interop/REQUIREMENTS.md"
  - "modules/host_interop/agents_md.py"
  - "modules/host_interop/codex_home.py"
  - "modules/host_interop/codex_installer.py"
  - "modules/host_interop/manifest.py"
  - "modules/host_interop/run_cap.py"
  - "modules/host_interop/skills.py"
  - "tools/_inventory/skills.json"
  - "tools/host_installer_gates_live.py"
  - "tools/host_installer_live_runs.py"
  - "tools/install_global_core.py"
  - "tools/test_host_installer.py"
covered_digest: "v1:sha256:70526335d15c34091882b59656c645f4238fe5e5bf1525ed4aa128999af41330"
behavior_unverified: 1
gaps:
  - truth: "SC4: A real codex exec session lists and uses one CPP skill without claude (counted run)"
    status: failed
    reason: "Run A (skill list + SKILL.md read) was BLOCKED: no model ran (config.toml model gpt-5.5 rejected by the account, HTTP 400). No rollout shows a skill being listed or read. Run B only proves AGENTS.md context delivery (and used an unauthorised per-invocation model override). The Phase 2 run budget (2 of 2) is spent, so the gap cannot close without a budget decision."
    artifacts:
      - path: ".planning/workstreams/host-interop/phases/02-three-mode-installer-p1/receipts/run-a-verdict.json"
        issue: "verdict BLOCKED, wall_s 0.0, exit_code 1"
      - path: "tools/host_installer_live_runs.py"
        issue: "HI_RUN_MODEL override exists but was only used for Run B; no skill-use run ever completed"
    missing:
      - "One counted real codex exec run (via run_cap.run_real, claude off PATH) whose rollout shows a shell read of skills/<name>/SKILL.md for an installed CPP skill, using a per-invocation model override (-c model=...) or an Owner-fixed config.toml model"
      - "Owner decision to raise PHASE_BUDGETS['02'] (or authorise the run as gap-closure) and to choose option (a)/(b) on the config.toml model"
behavior_unverified_items:
  - truth: "R6: compatible skills are really executed by Codex"
    test: "Run one counted codex exec that names an installed CPP skill and reads its SKILL.md"
    expected: "Rollout contains a shell call reading skills/<name>/SKILL.md and the reported description line equals the projected file"
    why_human: "Presence + manifest + quick_validate prove the files are valid; only a real model session shows Codex discovers them"
---

# Phase 2: Three-mode installer (P1) Verification Report

**Phase Goal:** One command installs CPP for Claude only, Codex only, or both; idempotent and reversible.
**Verified:** 2026-11-23
**Status:** gaps_found
**Re-verification:** No, initial verification

## Goal Achievement

The installer half of the goal is achieved and independently re-verified: `--host claude|codex|both` exists, the Claude path is byte-identical to the baseline, the Codex path is idempotent, drift-aware and byte-for-byte reversible on temp homes and was observed on the real `~/.codex`. The roadmap contract also demands a real `codex exec` session that lists and uses a CPP skill (SC4). That was not delivered: Run A was BLOCKED, so no evidence exists that Codex actually discovers or executes a projected skill.

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| SC1a | `--host codex` works with `claude` absent from PATH | VERIFIED | V-HI-NO-CLAUDE-ON-PATH, V-HI-TRACER pass (fresh run). Real-home apply OBSERVED (receipts step-03, exit 0; Run B child PATH `claude_on_child_path: false`). My own `--host codex --check` against real `~/.codex`: "check: clean (0 finding(s), 8 owned file(s))", exit 0. |
| SC1b | `--host claude` unchanged with `codex` absent | VERIFIED | V-HI-CLAUDE-UNCHANGED: dry-run stdout byte-identical to baseline 26853b25 after ISO_TS normalisation, codex absent from PATH rc 0, real settings.json hash unchanged, two mutants RED. Code: `_run_codex_half` lazy-imports `modules.host_interop`; default flow never references it (`install_global_core.py` 507-523, 578-579). |
| SC2 | Skills projected from SSOT inventory (host-compatible only, declared per skill); global + repo AGENTS.md compiled within byte budget; ownership manifest; 2nd run is a no-op | VERIFIED | V-HI-SKILLS-DECLARATION/-VALID/-FAILCLOSED/-UPDATE, V-HI-AGENTS-BUDGET/-DERIVED/-DETERMINISM/-GLOBAL/-REPO/-REFUSE, V-HI-MANIFEST, V-HI-IDEMPOTENT all OK. Exact set 7 of 33 projected, 26 undeclared absent, `quick_validate` passes with a stripped-frontmatter control failing. V-HI-IDEMPOTENT: zero writes on the second run and no mtime change, manifest-rewrite mutant RED. Real home holds 7 skills + `.system` and AGENTS.md. |
| SC3 | `--rollback` restores config.toml and every touched file byte-for-byte; drift detected | VERIFIED | V-HI-ROLLBACK, V-HI-DRIFT (check exit 1 naming the path, repair backs up edited bytes, silent-overwrite mutant RED), V-HI-ATOMIC (failed apply restores tree hash), V-HI-CONFIGBLOCK (rollback-bytes), V-HI-LIVE-HOME/GUARD over receipts. Real-home rollback OBSERVED with empty pre/post snapshot diff. config.toml was never edited on the real home, so that row is OBSERVED, PROVEN only on the synthetic temp-home edit. |
| SC4 | A real `codex exec` lists and uses one CPP skill without `claude` (counted run) | FAILED | Run A verdict BLOCKED (exit 1, wall_s 0.0): `model = "gpt-5.5"` rejected, no model ran. No rollout shows a skill listing or SKILL.md read. Run B (OBSERVED) shows only AGENTS.md context delivery, and used `-c model="gpt-6-astra"`, which the plan did not authorise. Budget 2/2 spent. |

**Score:** 3/4 roadmap SCs verified (SC4 failed; the R6 "executed" aspect is present-but-behavior-unverified).

### Requirements Coverage

| Req | Description | Status | Evidence |
|-----|-------------|--------|----------|
| R1 | CPP usable from Codex without `claude` executable | PARTIAL | Install, check, rollback with claude absent: VERIFIED. Actual use from a Codex session: only AGENTS.md (Run B, OBSERVED once, via model override). Skill use not shown. Closes with SC4. |
| R2 | Claude Code keeps its capabilities without Codex | SATISFIED | V-HI-CLAUDE-UNCHANGED, V-HI-NOCLAUDEWRITE, V-HI-HOST-BOTH (claude half failure skips codex half). The real Claude-half apply is an unperformed Owner step, so on-host Claude apply is not exercised (non-blocking, see caveats). |
| R4 | Adapters share capabilities without unnecessary duplication | SATISFIED | Single inventory `tools/_inventory/skills.json` plus kernel-derived AGENTS.md (V-HI-AGENTS-DERIVED, V-HI-REGISTRY, V-HI-SKILLS-DECLARATION); projection is SKILL.md-only (V-HI-SKILLS-VALID:only-skill-md). |
| R6 | Compatible skills/agents really discovered and executed | NOT MET (behavior unverified) | Discovery-side contract validated by `quick_validate`; execution by a real session never observed (Run A BLOCKED). Agents are not projected in this phase. |
| R15 | Releases can be updated and rolled back | SATISFIED | V-HI-SKILLS-UPDATE, V-HI-ROLLBACK, V-HI-LIVE-HOME (apply, rollback, re-apply tree hash equal, apply#3 no-op). |
| R16 | Automatic sync validated within supported scopes | SATISFIED | V-HI-CONFIGBLOCK refusals (model key, `[projects`, duplicate table, bare key) with mutants; V-HI-LIVE-GUARD config.toml and `.system` byte-unchanged; V-HI-DRIFT. |
| R20 | Owner security/control preserved (no auth.json, no push, no credential change) | SATISFIED | V-HI-AUTHGUARD zero opens of auth.json with hashing-mutant RED; V-HI-LIVE-GUARD auth stat-only (size 4397); target guard refuses auth.json, token-named files, and `~/.claude`. No push performed (branch local). Run B model override is a deviation but does not touch credentials or config. |

No orphaned requirements: REQUIREMENTS.md has no additional Phase 2 IDs beyond the roadmap list.

### Behavioral Spot-Checks and Evidence Commands (run by me)

| Command (PowerShell, repo root) | Observed | Status |
|---|---|---|
| `$env:HI_MOCK_LEDGER=<02-mock-exec-ledger.jsonl>; python tools/test_host_installer.py *> hi_suite.txt` | **EXIT=0**, 92.5 s; 351 `[PASS]` lines, 0 `[FAIL]`/`[SKIP]`; 38 `GATE ... : OK` lines (V-HI-AGENTS-* x7, ATOMIC, AUTHGUARD, CLAUDE-UNCHANGED, CONFIGBLOCK, DRIFT, HOST-BOTH, IDEMPOTENT, LIVE-GUARD/HOME/RUNS, LIVENESS, LOADER, MANIFEST, MOCK-DISCOVERY, NO-CLAUDE-ON-PATH, NOCLAUDEWRITE, PS1, PS1-PASSTHROUGH, REGISTRY, ROLLBACK, RUNCAP-x6, SKILLS-x4, SUBSET, TRACER) | PASS |
| `python tools/install_global_core.py --host codex --check` (real `~/.codex`, read-only) | `check: clean (0 finding(s), 8 owned file(s))`, CHECK_EXIT=0. Cosmetic: banner prints "(APPLY)" for a read-only check. | PASS |
| Real `~/.codex/skills` listing | `.system` + 7 projected skills (agent-architecture-audit, agent-eval, agent-harness-construction, agent-introspection-debugging, intent-driven-development, mobile-app-ui-design, recursive-decision-ledger) | PASS |
| `codex-run-ledger.jsonl` row count | 4 (2 reserved + 2 finished), matches 02-EVIDENCE "2 of 30"; mock ledger 12 rows matches evidence | PASS |
| `python tools/test_install_population.py` | **EXIT=1**, 8/9: `[FAIL] V-INSTALL-DIGEST-TRUTH ... commands/kclear.md` (digest mismatch), matches recorded CRLF drift | known caveat |
| Grep for `V-HI-EVIDENCE` under `tools/` | no matches: gate not implemented | known caveat |

Side effect disclosure: running the suite appends 2 rows to the tracked `02-mock-exec-ledger.jsonl` by design (12 to 14). I restored it to the committed 12 rows with `git checkout -- <that file>` (it was clean at session start, so only my own two appended rows were discarded). Working tree otherwise untouched; no code modified, nothing committed.

### Anti-Patterns / Quality Notes

- No debt-marker scan of each modified file was performed separately; the gate suite's negative controls (mutants RED) cover the behavioral risk. Not a finding.
- Gates are not hollow: every positive arm is paired with a mutant that goes RED (observed by name in the suite output, e.g. mutant-dryrun, mutant-no-restore, mutant-hash-everything, mutant-rewrite-on-noop, mutant-default-codex).
- Honesty of evidence: 02-EVIDENCE.md does not upgrade verdicts (Run A BLOCKED, Run B OBSERVED not PROVEN) and records the receipt-hash correction and the model-override deviation. Good.

## Known Caveats: classification

| Caveat | Classification | Reason |
|---|---|---|
| Run A BLOCKED / SC4 skill-use unmet | **BLOCKING** | It is a ROADMAP success criterion and the only evidence for R6 "executed" and the skill half of R1. The plan's own "failure is recorded, not fatal" wording governs the plan, not the roadmap contract. Environmental cause (account-rejected model) is real but the criterion is unmet, and a working model (`gpt-6-astra`) demonstrably exists on this account, so closure is cheap. |
| Run B used an unauthorised `-c model=` override | Non-blocking (deviation, documented) | Config untouched, no credential effect; but it should get an explicit Owner ratification when the budget decision is made. |
| V-HI-EVIDENCE not implemented (plan 02-06 must-have) | Non-blocking for the roadmap goal, WARNING for plan fidelity | No roadmap SC requires it, but the plan declared it and its anti-upgrade/count-vs-ledger guarantees are now only hand-checked. I hand-verified run counts (ledger 4 rows, mock 12) and verdict honesty. Also 02-EVIDENCE.md lacks the per-requirement (R1..R20) table the plan specified; this report supplies it. Recommend implementing the gate during gap closure or in the Phase 7 ratchet. |
| V-MOCK-TRACER cap (Phase 1 script) | Non-blocking | Phase 1 mock script cannot pass on a full ledger by design; use `HIP_MOCK_LEDGER`; not part of Phase 2 SCs. |
| V-INSTALL-DIGEST-TRUTH CRLF drift | Non-blocking | Reproduced (8/9). Pre-existing, environmental (`core.autocrlf=true`), on files unchanged since before baseline, in the Claude-side population test, not the Phase 2 installer. Needs a deliberate inventory refresh; must not be "fixed" by picking the green digest. |
| Real `--host both` Claude-half apply not performed | Non-blocking (Owner step, HR-001) | Correctly withheld; behavior covered by V-HI-HOST-BOTH and V-HI-CLAUDE-UNCHANGED on temp homes. Residual: real-host Claude half stays UNVERIFIED until the Owner runs the documented sequence. |
| `~/.codex` left in installed state | Informational | Authorised end state; roll back with `--host codex --rollback`. |

## Gaps Summary

One blocking gap. SC4 / R6: no counted real Codex session has listed or read a CPP skill. To close: Owner decides (a) edit `~/.codex/config.toml` model or (b) per-run `-c model=` override (the evidence's own recommended pick), extends `PHASE_BUDGETS['02']` by 1 (or authorises a gap-closure run), then run one counted `codex exec` through `run_cap.run_real` with `claude` off PATH and check from the rollout that a shell call read `skills/<name>/SKILL.md`. Not deferred: Phase 3 (hooks) and Phase 4 (CCR) success criteria do not cover skill use; Phase 5 (real-run conformance matrix) might, but is too vague to defer against. Recommended follow-up (non-blocking): implement V-HI-EVIDENCE.

---

_Verified: 2026-11-23_
_Verifier: Claude (gsd-verifier)_
