# UKDL and Knowledge Vault candidates (ACT-COMP-01)

Status of every entry: CANDIDATE, scope-limited. Nothing here is promoted to the shared UKDL or Vault (that tree is shared and not edited from this worktree); promotion is the laptop-sync step. Evidence is what this mission observed; "ratchet" says whether it clears universal promotion. A learning counts as institutional only when future behaviour changes because of it (brief L), so most entries stay candidates.

## Hard rules (invariants)
| ID | Rule | Evidence in this mission | Scope / status |
|---|---|---|---|
| HR-C1 | An applicable, mandatory capability must not depend on the user remembering to invoke it. | Phase 5 `activation.decide` activates by intent and changed surface; benchmark recall 1.0 (0 misses of 12 expected activations) | CANDIDATE, library-level only (hook not wired, no fresh-agent run) |
| HR-C2 | Activation authority respects the effective permissions of the operation. | Phase 5 contracts carry read-only posture; Phase 2 rejects indexnow_submit and installers for autonomous use | CANDIDATE |
| HR-C3 | An approval never extends to a materially different artifact. | Phase 4 ApprovalStore digest binding (24 tests) and Phase 8 transfer test on an independent fixture | CANDIDATE, strongest: mechanism executes and transfers to a new fixture |
| HR-C4 | External content gains no privileged authority by being placed in a skill or pack. | Phase 3 FLOW pack is data under attribution, retrieved with rights metadata; Phase 4 keeps url_safety.py equivalent as the only fetch path | CANDIDATE (no adversarial injection test run on pack content) |
| HR-C5 | A capability declared operational must show a causal path to a real consumer. | Phase 7 search_intel_query is declared PENDING_REAL_VALIDATION, not operational, because no real account has consumed it; phase5.patch declared unapplied | CANDIDATE, as the honest-status practice rather than a verified checker |

## Process rules
- PR-C1 Pre-register scenarios in a commit before the first run, never edit expectations afterwards (Phase 6: 9340cfd precedes 9d47290). Reusable.
- PR-C2 Judge third-party repos from pinned, read-only metadata and `git show`, execute nothing (Phases 2 and 7).
- PR-C3 When the single-process full test run stalls on a host, run suites per file and say so in the verification (Phases 3, 4, 7).
- PR-C4 A sync-to-shared-tree change ships as new files plus a patch and a README stating what is NOT wired (Phase 5).

## Traps
- T-C1 A pre-registered expectation that omits a design choice (flow_retrieval co-activating on SEO prompts) reads as a defect: 6 of the 6 false positives came from that plus generic trigger words. Check the surface map before writing expectations, but never retune after the run.
- T-C2 Bare generic triggers (`audit`, `build`, `kb`) over-activate (N05 fired seo_audit on a login security audit).
- T-C3 Supervisor state read from the wrong tree reports a finished phase as missing (this run: the supervisor said Phase 6 verification was missing while the file existed in the worktree). Verify against the bound worktree.
- T-C4 Pinned-evaluator files (src/knowledge/pack.ts) break many tests when edited; add a new module instead (Phase 3).

## Vault note candidates
VN-C1 `how to add a pack reader without touching pinned files` (flow.ts pattern). VN-C2 `GSC/GA4 access via a supplied token, no OAuth flow, PENDING_REAL_VALIDATION semantics`. VN-C3 `activation benchmark rerun recipe` (overlay build, see 06-VERIFICATION).

Candidates not promoted universally: all of them, for lack of a fresh-agent run (see TRANSFER-PROOF.md).
