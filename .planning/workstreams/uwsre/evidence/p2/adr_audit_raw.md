# ADR-001 architect audit, raw return

dispatch_time: 2026-12-06 (one foreground-bounded dispatch, completed in ~337 s)
agent: oneshot-architect-auditor
bound: one pass, at most 25 minutes, at most 20 gaps, ordered by severity, read-only
note: the return is stored verbatim below the line; only the leading indentation added by the harness was removed.

---

## Audit Result

**Plan reviewed:** ADR-001, covering UWSRE security ownership, tree-bound JSON evidence, the closed 9-state set and the 0/10/1 exit contract, plus the tracer gate in `tools/test_uwsre.py`.
**Files in scope:** 7 (ADR-001-security-ownership.md, ADR-001-contract.json, tools/test_uwsre.py, 02-CONTEXT.md, REALITY.md, WINDOWS-LANE.md, and the specified UWSRE-BRIEF.md ranges), checked against tools/security_scan.py, modules/tower/{donegate,checks,baselines}.py, tools/family_donegate_stop.py, hooks/hook-dispatcher.js, modules/liveness/reachability.py, tools/done_gate.py and modules/done_gate/*.py.
**Gaps found:** 17

### Gaps

1. **[REALITY-CONTRACT] G-01 The judge trusts `claimed_state` for every non-PASS state, so the ADR's trust-boundary premise is false**
   - Where: ADR-001-security-ownership.md:78 says the state is "never from claimed_state". tools/test_uwsre.py:200-209 returns `claimed` unchanged for BLOCKED, UNKNOWN, UNSUPPORTED, AUTHORIZATION_REQUIRED and NOT_APPLICABLE.
   - Why this matters: I ran a probe with current-binding records in /tmp, calling `judge_dir`. Results: a claimed BLOCKED with empty observations and `action_id: OWNER-2` gave exit 10. A claimed UNKNOWN with `W-03` gave exit 10. A claimed NOT_APPLICABLE with `absence_evidence={"probe":"x","observed":"y"}` gave exit 0. A claimed PASS with `exit_code: 1` gave exit 0. A check can downgrade its own FAIL to "outstanding" or "not applicable" just by saying so. The printed reason, "derived from observations and binding", is untrue in all of these cases.
   - Suggested fix: Derive every state from evidence fields:
     - PASS needs `exit_code == 0` and all observations ok.
     - FAIL needs at least one observation with ok false.
     - Outstanding states need `outstanding.action_id` plus an `outstanding.probe`/`observed` showing the blocker.
     - NOT_APPLICABLE is allowed only for checks that declare it in the contract.
     - Anything else is INCONCLUSIVE.
     - Fix the ADR line 78 wording to match.

2. **[COMPLETION-GATE] G-02 Action ids are not tied to the check or the state, and an agent-editable markdown file creates valid ids**
   - Where: test_uwsre.py:212-222, 232-234, 261. ADR:106.
   - Why this matters: Any outstanding check can name any action. A meta check parked on OWNER-2 gives exit 10. Adding one row `| W-99 | ... | PENDING-WINDOWS |` to WINDOWS-LANE.md mints a new valid id, which contradicts R-3 (prose writable by the judged agent). AUTHORIZATION_REQUIRED can name EXT-SCANNERS, and BLOCKED can name an OWNER id.
   - Suggested fix:
     - Add `allowed_actions` per check to the contract. Anchors already carry `windows_row`.
     - Accept a W-id only if it is that check's contract `windows_row` AND the row is PENDING-WINDOWS.
     - Require OWNER-* for AUTHORIZATION_REQUIRED and EXT-*/W-* for BLOCKED/UNSUPPORTED.

3. **[INTEGRATION] G-03 The ADR names the verdict owner but misses the live done-claim path, so there is a risk of two verdict authorities (premise gap under D-02, not a redesign)**
   - Where: ADR:53 and contract `owners.verdict`. The live path is hooks/hook-dispatcher.js:299-304, which registers tools/family_donegate_stop.py and calls `modules.tower.donegate.judge` at Stop. `tools/done_gate.py` has no hook consumer (grep over hooks/*.js finds nothing), and its exits are binary 0/1 (tools/done_gate.py:16).
   - Why this matters: Phase 4 security entries will be judged at Stop by Tower donegate, with verdicts APPLIED_VERIFIED/VIOLATED/DELEGATED/NOT_APPLICABLE/UNJUDGED (modules/tower/donegate.py:33-38). The Phase 6 `modules/done_gate/security_evidence.py::judge` is reached by nothing at done time. No mapping exists from the 9 states to Tower verdicts or to done_gate's 0/1, and exit 10 has no home in done_gate.
   - Suggested fix: Keep D-02 and name the bridge in the ADR:
     - Security entries use `check: registry:<verifier-id>`, so Tower donegate reports DELEGATED.
     - The registered verifier is `modules/done_gate/security_evidence.judge`.
     - Write a mapping table: PASS/NOT_APPLICABLE to APPLIED_VERIFIED/NOT_APPLICABLE, FAIL/STALE/INCONCLUSIVE to VIOLATED, outstanding states to UNJUDGED plus action id.
     - State that done_gate reports 10 as NOT DONE with the named action.
     - If the Owner rejects the bridge, D-02 itself creates a parallel authority and goes back to the Owner.

4. **[REALITY-CONTRACT] G-04 The existing Stop gate already accepts a sentence as NOT_APPLICABLE and never blocks on DELEGATED**
   - Where: tools/family_donegate_stop.py docstring (lines ~9-19): it honours `NO APLICA: <entry-id>: <reason>` in the assistant's last message, blocks only on VIOLATED, and fails open.
   - Why this matters: Once Phase 4 adds `web_surface-sec-*` entries, one sentence from the agent makes a security control NOT_APPLICABLE. This contradicts D-07 ("positive evidence of absence") and R-3. A `registry:` security entry (DELEGATED) is never blocked at Stop.
   - Suggested fix: Add an ADR consequence binding Phases 4 and 6:
     - `web_surface-sec-*` ids are excluded from the NO APLICA prose channel, and their N/A needs an `absence_evidence` JSON.
     - A DELEGATED security entry is resolved through the G-03 bridge, and VIOLATED is mapped from FAIL/STALE/INCONCLUSIVE.

5. **[INTEGRATION] G-05 `security_entry_fields` duplicate existing ratchet keys (costly names)**
   - Where: ADR:114 and contract:149-158, against modules/tower/baselines.py:34 (`REQUIRED = id, requirement, why, origin, class`), modules/tower/checks.py:1-32 (the `check` grammar), and the B7 entry keys `['check','class','evidence','id','origin','requirement','status','why']`.
   - Why this matters: `provenance` duplicates `origin`, which `verify_origin` re-reads. `verification` duplicates `check`, which Tower donegate evaluates. The entry `evidence` key already exists. Two sources of truth would drift, and Tower would never look inside `security.verification`.
   - Suggested fix:
     - Before Phase 4, drop `provenance` and `verification` from `security_entry_fields`.
     - Provenance goes through `origin`, using a repo-relative path because `verify_origin` calls `os.path.isfile` on the raw path (D-10).
     - Verification goes through `check: registry:<id>`.
     - Keep standard, standard_version, control, defect_classes, applicability, supersedes.

6. **[EDGE] G-06 The binding ignores the rule set, the advisory database and build artifacts, and "freshness is never time-based" makes that permanent (costly field names)**
   - Where: tools/security_scan.py:31 (`SEMGREP_CONFIG = "p/default"`, fetched from the semgrep registry at scan time). osv-scanner queries a live advisory database. ADR:74. Brief XIX lines 1227-1231 require binding to "configuration, verification environment and build artifacts".
   - Why this matters: A vulnerable-dependency or SAST PASS stays current forever, even after new advisories or rules publish, because no bound input changes. Adding binding fields later is a schema break after Phases 3-9 reference it.
   - Suggested fix: Add these to `binding_fields` and `binding_stale_on` now:
     - `ruleset_digest`: sha of the resolved semgrep rules, or a pinned local config.
     - `advisory_snapshot`: osv offline DB id/hash.
     - `artifact_digest`.
     - Each uses the literal NOT_USED when it doesn't apply.
     - Alternatively, record an explicit exception: advisory-based evidence carries a max age.

7. **[ENV] G-07 `tool_versions` depend on PATH, so producer and verifier environments disagree and evidence is permanently STALE**
   - Where: test_uwsre.py:137-143. Observed: `which -a node` gives ~/.local/opt/node-v22.23.3 first (the binding recorded `v22.23.3`), while /usr/bin/node is v18.19.1, which the global CLAUDE.md and the hooks' NODE_EXE use. semgrep resolution depends on `UWSRE_SEMGREP`, which may be unset in a hook or CI environment.
   - Why this matters: When a Phase 6 done-gate runs from a hook or CI, node/semgrep versions differ from the agent shell, every record goes STALE, and the gate exits 1 forever: a guaranteed repair loop. node is not used by any check yet still stales everything.
   - Suggested fix:
     - Bind only the tools the check executed, recording each tool's resolved absolute path and version in the evidence.
     - The verifier compares versions, not PATH order.
     - Drop node/python unless a check runs them.

8. **[INTEGRATION] G-08 The frozen reachability offender set is a second debt baseline and is not pinned**
   - Where: contract:186-189 (`frozen_offenders_sha256: null`). The file `.planning/workstreams/uwsre/evidence/p2/` is untracked (`git status` shows `??`). The owner's own named set is `known_orphans` in vault/liveness/reachability_registry.json (modules/liveness/reachability.py:628, `write_baseline` at :710).
   - Why this matters: This is the "second store" the ADR forbids. Unpinned and untracked, it can be edited to turn a new orphan from FAIL into BLOCKED/EXT-REACH-BASE.
   - Suggested fix:
     - Before plan 02-02 consumes the file: commit it, fill `frozen_offenders_sha256`, and have the judge verify the sha (mismatch = INCONCLUSIVE).
     - Label it a temporary mirror that is removed when EXT-REACH-BASE resolves through `reachability.py --baseline`.
     - Parse `reachability.py --json`, not the markdown output.

9. **[EDGE] G-09 Windows-bound anchor signatures can hide a real Linux FAIL**
   - Where: ADR:120.
     - W-03: tools/test_family_baselines.py:113-116 returns 3 after all mechanical checks, so an earlier `FAIL` line still ends in the exact signature.
     - W-05: test_tower_inheritance.py:264 crashes after 15 checks, and the same masking applies.
     - W-04: the signature is loosely worded.
   - Why this matters: A regression among the 12 or 15 runnable checks is downgraded to UNKNOWN, giving exit 10 instead of 1.
   - Suggested fix:
     - Every signature also requires zero `  FAIL ` lines and the exact preceding PASS count (12 or 15).
     - W-05 matches the traceback frame `main` at line 264 on `drive[0]`.
     - W-04 requires exactly one FAIL, id V-BGEN-REAL-B0-CITATIONS-HOLD, every value FILE_MISSING, and population == len(broken).

10. **[COMPLETION-GATE] G-10 Zero checks exits 0, and subset or judge-only exits are returned as real exit codes**
    - Where: test_uwsre.py:235-237 and 369-376, 404-409. Observed: `python3 tools/test_uwsre.py --judge-only --only "," --evidence-dir /tmp/...` printed all counts 0 and `UWSRE_SUBSET_EXIT=0`, process exit 0.
    - Why this matters: A gate that measured nothing reports complete, which violates the project rule "absence and collapse are not evidence". Any consumer reading the exit code of a subset or judge-only run against an arbitrary directory gets 0.
    - Suggested fix:
      - Empty results give exit 1.
      - A subset run never exits 0 (map to 1, or a distinct non-contract code).
      - The ADR states that `--judge-only`/`--evidence-dir` are diagnostics, and Phase 6 consumers invoke full mode only.

11. **[REALITY-CONTRACT] G-11 Self-referencing evidence: in full mode the gate grades its own output under a binding taken once, and the forgery residual is understated**
    - Where: test_uwsre.py:377-397 (binding computed once, evidence written, then read back with the same binding). ADR:80.
    - Why this matters: In a full run STALE cannot be reached, and "reads only files" adds no independence. Tree changes during the run are not detected. A concurrent writer modified WINDOWS-LANE.md during this audit (`git diff --stat` shows +1 line I did not write). Forgery needs no full-schema record: judge-only mode plus any directory is enough.
    - Suggested fix:
      - Recompute the binding after the checks finish, and mark every record STALE or INCONCLUSIVE if it moved.
      - Reword ADR:80 to cover the judge-only path, and state that Phase 2's claim is "detects stale or malformed evidence", not "an independent verdict".

12. **[AUTH] G-12 Evidence output is written unredacted, so the hardcoded-secret class will put secret-shaped literals on disk**
    - Where: test_uwsre.py:159-168 (`output_tail` up to 4000 chars, observations written raw). The ADR plans the CWE-798 fixtures (ADR:116).
    - Why this matters: Scanner output echoes the matched line, so the runtime-assembled secret ends up in evidence JSON. That breaks HR-SECRET-002/006 the first time the file is read into context or force-added.
    - Suggested fix: Pass `output_tail` and every observation string through `modules/secret_firewall/redactor.redact` before writing. This consumes the existing owner and stays consistent with D-04.

13. **[EDGE] G-13 The binding stales on commit, staging and foreign dirt, and the ADR does not say at what point evidence is judged**
    - Where: test_uwsre.py:119-126 (the record includes the porcelain XY code, and untracked foreign files like `.pp-capabilities` are included). D-05 locks the head_tree + dirty_digest pair.
    - Why this matters: "Verify, then commit" always stales the evidence: head_tree changes and dirty becomes CLEAN. `git add` alone changes the XY code and therefore the digest. Other panes' untracked files stale everything. The Phase 6 done-at-commit flow has no defined ordering.
    - Suggested fix:
      - Within D-05, hash only path and content in dirty records, without the XY code. This changes the computation, not the field name.
      - The ADR states the judging point: post-commit on a clean tree, or pre-commit against the index tree.

14. **[PATH] G-14 Evidence location and subject identity are tied to the Claude Power Pack repo, not the project being judged**
    - Where: test_uwsre.py:145 and 377 (`compute_binding(ROOT, ...)`, `subject = "repo:" + root.name`). `subject` is not in `binding_stale_on`, and `evidence_dir` is a single CPP-relative path (contract:6).
    - Why this matters: Phases 3-6 judge user projects. Directory-name identity collides across clones and worktrees, and evidence for project X would land inside the CPP repo. Changing this after the schema spreads is costly.
    - Suggested fix:
      - Define `subject` now as a stable id (root-commit sha or normalized remote).
      - Add it to `binding_stale_on`.
      - Resolve `evidence_dir` relative to the subject repo root.

15. **[INTEGRATION] G-15 The activation capability names an owner that does not contain its entry point**
    - Where: contract:134-139 (`activation` has owner `baseline_ratchet`, entry `modules/gsd_x/cli.py::family_block`), but `owners.baseline_ratchet` (contract:93-97) lists only modules/tower, tools/family_baseline.py and vault/tower. The hook is hooks/gsd_x_tier.js (REALITY.md:17).
    - Why this matters: The owner map is supposed to be authoritative, and here gsd_x is ownerless.
    - Suggested fix: Add `owners.activation: ["modules/gsd_x", "hooks/gsd_x_tier.js"]`, or declare gsd_x a consumer of the ratchet in ADR §3.

16. **[COMPLETION-GATE] G-16 The tracer's self-proof is weaker than ADR §7 promises, which is why G-01 passes**
    - Where: test_uwsre.py:277-285 and 336-341 (one mutant that ignores the binding, accepted by `any(...)`). ADR:116 promises always-pass and always-fail mutants. The poles never present a forged non-PASS claim.
    - Why this matters: The meta check is green while the judge accepts forged BLOCKED, UNKNOWN and NOT_APPLICABLE records.
    - Suggested fix:
      - Add always-pass and always-fail mutants, each rejected only if every relevant pole fails.
      - Add poles for forged BLOCKED+OWNER-2 (must exit 1), forged N/A (1), PASS with exit_code 1 (1), and zero checks (1).

17. **[INTEGRATION] G-17 The ADR cites row W-06, which exists only as an uncommitted edit by another writer**
    - Where: ADR:46, 152 (W-01..W-06). `git diff --stat` shows `WINDOWS-LANE.md | 1 +` uncommitted, and the committed file ends at W-05.
    - Why this matters: The committed tree has no W-06, so a judge on the committed tree cannot treat it as a valid action id. The edit belongs to a concurrent writer, so it must not be swept into another commit.
    - Suggested fix: Its owner commits W-06 before plan 02-02 relies on it, and the ADR records the commit that holds it.

### Audit clean items (informational, not blocking)
- Appendix B premises hold. `vault/tower/baselines/web_surface/B0..B7.json` and `vault/tower/families/web_surface.json` exist. `family_block` is at modules/gsd_x/cli.py:141. `security_scan.LOCKFILES` (line 34) and `scan(...)` with Windows default paths (lines 29-30, 203) exist as described. The contract sha256 in the ADR matches the file (`3e992e4a...`). The evidence `gate/` directory is git-ignored (`.gitignore:123`).
- STALE, FAIL and INCONCLUSIVE always give exit 1 (test_uwsre.py:228-229), and missing evidence gives UNKNOWN with no action, which exits 1. STALE cannot reach exit 0 or 10. Only UNKNOWN can, through G-01 and G-02.
- No numeric score exists anywhere. R-5 holds, and decisions D-01..D-10 were not reopened. G-03 is reported as a premise gap under D-02, not a redesign.
