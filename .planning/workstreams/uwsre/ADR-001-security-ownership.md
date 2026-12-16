# ADR-001: Security ownership, evidence binding, closed state set, exit contract

status: Accepted (unattended auto mode; decisions D-01..D-10 from 02-CONTEXT.md)
date: 2026-12-06
contract_sha256: 0447a76e125be062501f37cbb9c736b766e3db0631c98076da56c23c1af7c033
audit_status: AUDITED
audit_raw_sha256: d96f43dad066f2bc123abc7fdbd33d0eb63ea6df3336f709b00d75e4875cdfea

Machine-readable half: `.planning/workstreams/uwsre/ADR-001-contract.json`. This prose restates it and never introduces a value that is not in that file. If a decision must change, the contract changes first and this text follows. Depth: ULTRA-PLAN (SDD-OS class T2).

## 1. Context and drivers

UWSRE makes web-security work a gate that a coding agent cannot talk its way past. The drivers, by brief section:

- Constitutive law (brief III): a claim is as strong as the evidence that a check could have returned the other answer.
- Activation boundaries (X): security work must start from repo evidence, not from prompt words.
- Evidence integrity (XIX): evidence is bound to the tree it describes; stale evidence satisfies nothing; no score can average away a critical failure.
- Production Reality Gate (XX): "done" is observed behaviour, not a statement.
- Ratchet (XXVIII): the baseline only moves forward, through the existing Tower family-baseline ratchet.
- Final done-gates (XXXIV): the end gate reads files, not prose.

Findings from `REALITY.md` (Phase 1) that shape this ADR:

1. Portability debt: Windows-absolute paths live in `security_scan.py` defaults, the B0 origins and the anchor gates' subject repos. Anything new resolves paths per host (D-10).
2. Activation is by prompt words and five repo markers: a Django auth portal and a plain "web" prompt differ in outcome. Profiles must derive from repo evidence (Phase 3).
3. No component links `security_scan` to done or deploy. `block_deploy_without_owasp_scan` is a statement, not an enforcement.
4. Post-quantum / CBOM coverage is "probably absent"; Phase 7 re-checks with a bounded search.

## 2. Q&A (unattended)

The ULTRA-PLAN Q&A stop is answered by the locked CONTEXT decisions; there is no human in this run.

| Open question | Answer | Source |
|---|---|---|
| Who owns baseline entries? | The Tower family-baseline ratchet | D-01 |
| Who owns the verdict? | `done_gate`; `tools/test_uwsre.py` is only the campaign gate | D-02 |
| Where does scan evidence come from? | `tools/security_scan.py` | D-03 |
| Does UWSRE touch secret handling? | No | D-04 |
| What is evidence? | JSON files bound to tree, dependencies, policy and tools | D-05 |
| What happens to old evidence? | STALE, satisfies nothing | D-06 |
| Which states exist? | Nine, closed | D-07 |
| How are checks proven? | Synthetic fixtures, both poles | D-08 |
| What does the skeleton do on this tree? | Exits 1; Windows-bound anchors are UNKNOWN | D-09 |
| Paths? | Per host, no drive literals | D-10 |

Residual questions for the Owner: (a) approve registry baselining or per-module wiring for the 65 pre-existing unreachable modules (EXT-REACH-BASE); (b) install scanners where `tool_resolution` can find them (EXT-SCANNERS); (c) run the Windows rows (W-01..W-06); (d) decide whether Phase 6 CI re-execution is acceptable infrastructure (OWNER-3 if it is a new persistent service).

## 3. Decision 1: ownership (D-01, D-02, D-03, D-04)

| Concern | Owner (existing path) | What UWSRE adds | What it must NOT create |
|---|---|---|---|
| Baseline entries and profiles | Tower ratchet: `modules/tower`, `tools/family_baseline.py`, `vault/tower` | Security entries under the key `security` in `vault/tower/baselines/web_surface`; profiles are a derivation (Phase 3) feeding the ratchet | A second registry; a profile store |
| Verdict authority | `tools/done_gate.py`, `modules/done_gate` | Phase 6 `security_evidence.py` judge inside done_gate. `tools/test_uwsre.py` is the campaign gate only; it chains the anchor gates and `modules/liveness/reachability.py` | A second verdict authority |
| Scan evidence | `tools/security_scan.py` (semgrep, osv-scanner) | Tree-bound evidence records produced from its output (Phase 6) | A second scanner or scheduler |
| Agent governance | `modules/agent-governance` | A real check, extended in Phase 8 | A second governance authority |
| Secrets | `modules/secret_firewall`, `hooks/secret_firewall_gate.js` | Nothing | Anything |

UWSRE never builds: a second registry, a second firewall, a second ratchet, a second scheduler, a second evidence store.

## 4. Decision 2: evidence binding (D-05, D-06; reversibility: costly)

Evidence is one JSON file per check at the contract `evidence_dir`. Required fields (`evidence_required_fields`): schema, check_id, kind, claimed_state, claim, command, exit_code, observations, output_tail, absence_evidence, outstanding, binding, producer, produced_at. Schema string: `uwsre-evidence/1`. The `binding` object carries `binding_fields`:

| Field | Computation |
|---|---|
| subject | "repo:" plus the repository directory name |
| head_commit | `git rev-parse HEAD` (informational) |
| head_tree | `git rev-parse HEAD^{tree}` |
| dirty_digest | sha256 over sorted records of `git status --porcelain -z --untracked-files=all` (the gate evidence dir excluded by pathspec); each record is the path and the sha256 of the working-file bytes, or DELETED (the porcelain status code is not hashed, so staging does not change the digest); the literal CLEAN when there are none |
| dependency_digest | sha256 over sorted (relative path, file sha256) of tracked files named like a lockfile (the `security_scan.LOCKFILES` set, imported not copied) or `package.json` or `pyproject.toml`, excluding `tests/fixtures/`; the literal NO_LOCKFILES when none |
| policy_version | contract `policy_version` plus "+" plus the first 12 hex of the sha256 of the contract file, so editing the contract makes older evidence STALE |
| tool_versions | first line of `--version` for the tools this gate itself executes (python, git), never PATH-order dependent tools; a phase that runs a scanner binds its version per check |
| ruleset_digest, advisory_snapshot, artifact_digest | the literal NOT_USED until a phase that runs a scanner or builds an artifact binds them; all three are in `binding_stale_on` so later phases never change the schema |

Why `head_tree` plus `dirty_digest`, not the commit hash alone: an amend or rebase with identical content keeps the tree (evidence stays valid), while a dirty or untracked change is invisible to the commit hash. `binding_stale_on` lists exactly head_tree, dirty_digest, dependency_digest, policy_version and tool_versions; head_commit and produced_at are informational and never make evidence stale. Freshness is never time-based.

Self-reference: the gate's own evidence directory is excluded from the dirty digest and is git-ignored. Committing it would change `head_tree` and invalidate the evidence it holds.

Trust boundary: the judge derives state from evidence fields and binding, and `claimed_state` is only a hypothesis to be confirmed. PASS needs exit_code 0 and a non-empty all-ok observation list; FAIL needs a failing observation; an outstanding state needs `outstanding.action_id`, `probe` and `observed` and an action the check lists in its `allowed_actions`; NOT_APPLICABLE needs positive absence evidence and a check that declares it; anything else is INCONCLUSIVE. Prose, markdown or a handwritten PASS satisfies nothing; only `.json` files are read. The Phase 2 claim is "detects stale or malformed evidence", not "an independent verdict": `--judge-only` against any directory is a diagnostic and a Phase 6 consumer must invoke full mode. In full mode the binding is recomputed after production, so a tree that moved during the run makes the fresh evidence STALE.

Residual risk, stated honestly: a full-schema forged record with ok observations and a current binding passes the Phase 2 judge, because producer and verifier share a user account. Planned answers: independent re-execution of the check in CI, and a done-gate verdict that recomputes rather than reads (both Phase 6). The Phase 2 judge does not claim to resist forgery by an actor with write access. Judging point: post-commit on a clean tree, or pre-commit against the index tree; untracked files of another pane change `dirty_digest` and make evidence STALE by design.

## 5. Decision 3: closed state set (D-07)

| State | Meaning and assignment rule |
|---|---|
| PASS | Non-empty observations, every one ok, binding current |
| FAIL | The check ran and the defect or absence it asserts was observed |
| BLOCKED | The check cannot run because a named external action is outstanding |
| UNKNOWN | No evidence, or a claim that lacks its proof (for example NOT_APPLICABLE without absence evidence) |
| INCONCLUSIVE | The instrument misbehaved: unreadable evidence, wrong schema, claim contradicting its observations, exception |
| UNSUPPORTED | The check does not apply to the platform or tool at hand and a named action exists |
| NOT_APPLICABLE | Positive evidence of absence: non-empty `absence_evidence` with probe and observed |
| STALE | Binding differs from the current tree, dependencies, policy or tools |
| AUTHORIZATION_REQUIRED | An Owner decision gates the check |

Promotion matrix: only PASS, and NOT_APPLICABLE derived from non-empty positive absence evidence, count toward completion. UNKNOWN, INCONCLUSIVE, BLOCKED, STALE, AUTHORIZATION_REQUIRED and UNSUPPORTED never promote. Missing evidence is UNKNOWN, never NOT_APPLICABLE. No score, ratio or percentage exists anywhere, so one critical failure cannot be averaged away (brief XIX).

## 6. Decision 4: exit contract

`exit_contract`: complete 0, outstanding_named 10, failing 1. Predicate (`decide_exit`):

1. any FAIL, STALE or INCONCLUSIVE gives 1;
2. any outstanding state (UNKNOWN, BLOCKED, UNSUPPORTED, AUTHORIZATION_REQUIRED) whose `outstanding.action_id` is absent or not a valid action id gives 1;
3. otherwise any outstanding state gives 10; otherwise 0.

Action ids are tied to the check and the state (`action_rules`): AUTHORIZATION_REQUIRED names an OWNER-*, BLOCKED, UNSUPPORTED and UNKNOWN name an EXT-* or a Windows row, and a W-id is valid only as that check's contract `windows_row` while the row is PENDING-WINDOWS. A check with no `allowed_actions` (the meta checks) can never be outstanding. A judge run over zero checks exits 1. A subset or `--judge-only` exit code is a diagnostic, not a campaign verdict. Valid action ids: the contract `named_actions` keys (OWNER-1 settings or hook dispatcher or permissions; OWNER-2 land and push the patch series; OWNER-3 paid or persistent service or probe beyond the Owner's domains; EXT-SCANNERS install scanners; EXT-REACH-BASE pre-existing unreachable modules) plus the ids of rows in `WINDOWS-LANE.md` whose status cell is PENDING-WINDOWS.

Worked examples: this tree after plan 02-02 exits 1 because four capabilities are absent; a tree with all capabilities built but Windows rows pending exits 10; exit 0 is attainable only when no named action is outstanding.

## 7. Decision 5: capability contracts asserted now (D-08, D-09)

Four capabilities, all status PROPOSED: profile-derivation (Phase 3, `modules/tower/families.py`, `repo_security_profiles`), baseline-security-entries (Phase 4, `modules/tower/baselines.py`, `vault/tower/baselines/web_surface`, entry ids starting `web_surface-sec-`), activation (Phase 5, `modules/gsd_x/cli.py`, `family_block`), donegate-security-evidence (Phase 6, `modules/done_gate/security_evidence.py`, `judge`).

A security entry carries an object under the key `security` with `security_entry_fields`: standard, standard_version, control, defect_classes, applicability, supersedes. It is additive to the ratchet's existing REQUIRED fields. Provenance travels through the ratchet's `origin` (repo-relative path) and verification through its `check: registry:<verifier-id>` grammar, so there is one source of truth for each.

Bridge to the live done-claim path (audit G-03, G-04): the Stop hook runs `tools/family_donegate_stop.py`, which calls `modules.tower.donegate.judge`. Security entries use `check: registry:<verifier-id>` with the Phase 6 verifier `modules/done_gate/security_evidence.judge`. Mapping: PASS and NOT_APPLICABLE give APPLIED_VERIFIED and NOT_APPLICABLE; FAIL, STALE and INCONCLUSIVE give VIOLATED; outstanding states give UNJUDGED plus the action id; done_gate reports exit 10 as NOT DONE with the named action. `web_surface-sec-*` ids are excluded from the `NO APLICA` prose channel; their not-applicable status needs `absence_evidence` JSON. If the Owner rejects the bridge, D-02 would itself create a parallel authority and returns to the Owner.

Synthetic defect classes: xss-reflected (CWE-79), hardcoded-secret (CWE-798), missing-authz (CWE-862), vulnerable-dependency (CWE-1395). Both-pole rule: the vulnerable fixture must FAIL and the safe fixture must PASS. Instrument self-proof: a conformant reference implementation must pass the check; an always-pass mutant and an always-fail mutant must both be rejected.

## 8. Decision 6: anchor chain and reachability (D-02)

An anchor failure is UNKNOWN naming its Windows row only when the host platform is not Windows AND the failure matches the recorded Windows-bound signature (W-03: exit 3 with the repo-subjects-missing message; W-04: exactly one FAIL, id V-BGEN-REAL-B0-CITATIONS-HOLD, every origin FILE_MISSING; W-05: the traceback frame in `main` at the drive-split index). Every signature also requires zero other `FAIL` lines and the exact preceding PASS count (12 for W-03, 15 for W-05), so a real regression among the runnable checks is FAIL, not UNKNOWN. Any other failure is FAIL, and a Windows host never gets the UNKNOWN downgrade.

The `security_scan` anchor runs through a harness that re-binds `scan.__defaults__` (its defaults bind at definition time), with scanners resolved per `tool_resolution`. Unresolved scanners are BLOCKED with EXT-SCANNERS.

Reachability: the tree-wide gate currently exits 1 with 65 pre-existing offenders on the base tree. A frozen named set (not a count, per the liveness standard), sha256-pinned in the contract and verified by the judge (a mismatch is INCONCLUSIVE), in `evidence/p2/reachability_base_offenders.json` is a temporary mirror of the owner's own debt set, removed when EXT-REACH-BASE resolves through `reachability.py --baseline`; it is the reference: exit 0 is PASS; an offender set contained in the frozen set is BLOCKED naming EXT-REACH-BASE; any offender outside it is FAIL (a new orphan); unparseable output is INCONCLUSIVE. Limitation: the aperture of that gate is `modules/` only.

## 9. Decision 7: portability (D-10)

Tool resolution order per tool: environment variable (UWSRE_SEMGREP, UWSRE_OSV), PATH lookup, then home-relative candidate paths. No drive-letter literal appears in anything new; Windows-absolute paths are described in words and home-relative paths are written `~/...`. Secret-shaped fixture values are assembled at run time from fragments and never stored in a file (HR-SECRET-005).

## 10. Rejected alternatives

- **R-1 A parallel security registry beside the Tower ratchet** - two stores drift; D-01 requires profiles to be a derivation.
- **R-2 A separate UWSRE verdict authority beside done_gate** - two authorities can disagree and the weaker one gets cited; D-02.
- **R-3 Evidence as markdown or log PASS lines** - prose is writable by the agent being judged; the judge reads JSON only.
- **R-4 Commit hash alone as the tree binding** - misses dirty and untracked changes and needlessly invalidates on amend.
- **R-5 A numeric security score or threshold** - a score is satisfied by deleting a check or adding an easy one; states and named sets only (brief XIX).
- **R-6 A continuous scanning daemon or scheduler** - a second scheduler with its own cardinality problem; scans run on demand and in CI.
- **R-7 Using `vault/done_gate/receipts.jsonl` as the evidence store** - receipts record verdicts, not tree binding.
- **R-8 Committing gate evidence to git** - changes `head_tree`, so the evidence invalidates itself.

## 11. Consequences

What Phases 3-9 must honor: each phase extends one named check and one named owner; none adds a store. Reversibility:

| Item | Rating |
|---|---|
| Evidence field names (`binding_fields`, `evidence_required_fields`) | costly |
| Entry id prefix `web_surface-sec-` | costly |
| State names | one-way in practice (the brief fixes them) |
| Check ids | reversible |

Risks: signature-based UNKNOWN for the three Windows-bound anchors can mask a real regression on Linux until row W-06 runs on Windows; the new gate is a deliberately failing `tools/test_*.py` and any runner that globs those files will report it (it defines no module-level `test_` callable, so bare pytest collects nothing from it). Windows rows W-01..W-06 stay PENDING-WINDOWS until the Owner runs them.

## Appendix A: Architect audit

audit_status: AUDITED (oneshot-architect-auditor, one dispatch, 17 gaps G-01..G-17, none OPEN)
raw return: `.planning/workstreams/uwsre/evidence/p2/adr_audit_raw.md` sha256 d96f43dad066f2bc123abc7fdbd33d0eb63ea6df3336f709b00d75e4875cdfea

### G-01
Judge trusted claimed_state for every non-PASS state.

Status: RESOLVED

Resolution: derive_state in tools/test_uwsre.py now derives every state from evidence fields (PASS needs exit_code 0 and all-ok observations; FAIL needs a failing observation; outstanding needs action_id, probe, observed and an allowed action; NOT_APPLICABLE only where the check declares it). ADR section 4 trust boundary reworded. Poles forged-BLOCKED, forged-PASS-exit-1, forged-NOT_APPLICABLE-undeclared pass through the real CLI.

### G-02
Action ids not tied to check or state; markdown can mint W-ids.

Status: RESOLVED

Resolution: Contract key action_rules; registry key allowed_actions per check (meta check has none, so it can never be outstanding); a W-id must also be in the check's allowed_actions. ADR section 6. Per-check allowed_actions for anchors land with their checks in plan 02-02.

### G-03
Live done-claim path is Tower donegate at Stop; no mapping from the 9 states.

Status: RESOLVED

Resolution: ADR section 7 adds the bridge: check: registry:<verifier-id>, mapping table to Tower verdicts, exit 10 reported as NOT DONE with the named action. D-02 is kept; Owner rejection of the bridge is recorded as returning to the Owner.

### G-04
Existing Stop gate accepts a NO APLICA sentence as NOT_APPLICABLE.

Status: RESOLVED

Resolution: ADR section 7: web_surface-sec-* ids are excluded from the NO APLICA prose channel and need absence_evidence JSON. Implementation is Phase 4/6 work; asserted by the Phase 6 check V-UWSRE-DONEGATE-NA-PROSE (not yet registered).

### G-05
security_entry_fields duplicate ratchet keys origin and check.

Status: RESOLVED

Resolution: Contract security_entry_fields now has standard, standard_version, control, defect_classes, applicability, supersedes; provenance goes via origin, verification via check registry. ADR section 7.

### G-06
Binding ignores ruleset, advisory snapshot and artifacts.

Status: RESOLVED

Resolution: Contract binding_fields and binding_stale_on gain ruleset_digest, advisory_snapshot, artifact_digest (literal NOT_USED until bound); compute_binding emits them; five-to-eight stale poles pass. ADR section 4 table.

### G-07
tool_versions depend on PATH order; permanent STALE across environments.

Status: RESOLVED

Resolution: Only python and git, which this gate executes, are bound (contract tool_versions_bound); scanner versions are bound per check by the phase that runs them (Phase 6, check V-UWSRE-SCAN-TOOLS-BOUND). ADR section 4.

### G-08
Frozen reachability set unpinned, untracked, and a second baseline.

Status: RESOLVED

Resolution: Offenders file committed, contract frozen_offenders_sha256 filled, ADR labels it a temporary mirror of the owner's debt set. Judge-side sha verification is DEFERRED to plan 02-02 check V-UWSRE-REACHABILITY (mismatch is INCONCLUSIVE); the check will parse reachability.py --json.

### G-09
Windows-bound signatures can mask a real Linux FAIL.

Status: RESOLVED

Resolution: ADR section 8 strengthens the signatures (zero other FAIL lines, exact PASS counts 12 and 15, W-04 exactly one named FAIL). Implementation is DEFERRED to plan 02-02 checks V-UWSRE-ANCHOR-* with a poles test where a regression precedes the signature.

### G-10
Zero checks exits 0; subset exit codes look like verdicts.

Status: RESOLVED

Resolution: decide_exit returns 1 for zero results (pole zero-checks-is-not-complete). Subset exit codes are ACCEPTED as diagnostics: the plan's own verify requires a subset run to exit 0; the UWSRE_SUBSET_EXIT label and the banner remain, and ADR sections 4 and 6 say only full mode is a campaign verdict. Residual: a consumer that ignores the label.

### G-11
Full mode grades its own output under a binding taken once.

Status: RESOLVED

Resolution: main recomputes the binding after production, so a moved tree makes fresh evidence STALE. ADR section 4 rewords the claim to detects stale or malformed evidence, not an independent verdict; independent re-execution stays Phase 6.

### G-12
Evidence output written unredacted.

Status: DEFERRED

Resolution: Phase 2 evidence holds no secret-shaped data. Plan 02-02 (the first plan with the CWE-798 fixture) must pass output_tail and observations through modules/secret_firewall redaction before writing; asserted by check V-UWSRE-EVIDENCE-REDACTED.

### G-13
Binding stales on commit, staging and foreign dirt; judging point undefined.

Status: RESOLVED

Resolution: dirty_digest hashes path and content only (not the porcelain code); ADR section 4 and contract judging_point state post-commit on a clean tree or pre-commit against the index tree, and that foreign untracked files make evidence STALE by design.

### G-14
subject and evidence_dir tied to this repo, not the judged project.

Status: DEFERRED

Resolution: Phase 2 judges only this repo. Before Phase 3 (first phase judging other projects) subject becomes a stable id (root-commit sha) and joins binding_stale_on, with evidence_dir resolved against the subject root; field names do not change. Asserted by Phase 3 check V-UWSRE-SUBJECT-IDENTITY.

### G-15
activation capability names an owner without its entry point.

Status: RESOLVED

Resolution: Contract owners.activation lists modules/gsd_x and hooks/gsd_x_tier.js.

### G-16
Self-proof weaker than ADR section 7 promises.

Status: RESOLVED

Resolution: Added an always-pass mutant (rejected by stale and forged poles), the forged poles, and the zero-checks pole to V-UWSRE-EVIDENCE-BINDING-STALE; 18 observations, all ok.

### G-17
W-06 was an uncommitted edit.

Status: RESOLVED

Resolution: W-06 is committed in the same commit as this resolution (see git log for subject docs(uwsre): ADR-001 audit gaps resolved...); the edit was this executor's own, not a concurrent writer.

## Appendix B: Premise verification

HR-PREMISE-001. EXISTING means `git ls-files PATH` listed it on tree e254be4 (2026-12-06); PROPOSED means this campaign creates it and `git ls-files` listed nothing.

| Path | Status | Command |
|---|---|---|
| `modules/tower` | EXISTING | `git ls-files modules/tower` |
| `modules/tower/families.py` | EXISTING | `git ls-files modules/tower/families.py` |
| `modules/tower/baselines.py` | EXISTING | `git ls-files modules/tower/baselines.py` |
| `tools/family_baseline.py` | EXISTING | `git ls-files tools/family_baseline.py` |
| `vault/tower`, `vault/tower/baselines/web_surface` | EXISTING | `git ls-files vault/tower` |
| `tools/done_gate.py`, `modules/done_gate` | EXISTING | `git ls-files tools/done_gate.py modules/done_gate` |
| `tools/security_scan.py` | EXISTING | `git ls-files tools/security_scan.py` |
| `modules/agent-governance` | EXISTING | `git ls-files modules/agent-governance` |
| `modules/secret_firewall`, `hooks/secret_firewall_gate.js` | EXISTING | `git ls-files modules/secret_firewall hooks/secret_firewall_gate.js` |
| `modules/liveness/reachability.py` | EXISTING | `git ls-files modules/liveness/reachability.py` |
| `modules/gsd_x/cli.py` (`family_block`, line 141) | EXISTING | `grep -n "def family_block" modules/gsd_x/cli.py` |
| `tools/family_donegate_stop.py`, `modules/tower/donegate.py` | EXISTING | `git ls-files tools/family_donegate_stop.py modules/tower/donegate.py` |
| `hooks/gsd_x_tier.js` | EXISTING | `git ls-files hooks/gsd_x_tier.js` |
| `tools/test_family_baselines.py`, `tools/test_baseline_generations.py`, `tools/test_tower_inheritance.py`, `tools/test_security_scan.py`, `tools/test_hook_boundary.py` | EXISTING | `git ls-files tools/test_*.py` |
| `vault/done_gate/receipts.jsonl`, `vault/liveness/reachability_registry.json` | EXISTING | `git ls-files vault/done_gate vault/liveness` |
| `modules/done_gate/security_evidence.py` | PROPOSED | `git ls-files modules/done_gate/security_evidence.py` returned nothing |
| `repo_security_profiles` in `modules/tower/families.py` | PROPOSED | `grep -rn repo_security_profiles modules` returned nothing |
| `.planning/workstreams/uwsre/evidence/gate/` | PROPOSED (git-ignored, generated per run) | `git check-ignore` |
