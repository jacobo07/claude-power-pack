# HFPE owner matrix (HF-01)

Pinned revision: 5726eae11184a566269672eeb59a43863a6b7801
Measured: 2026-12-04, by `git grep` (fixed strings), `git ls-tree`, `git merge-base` and `git log` in the working tree of that revision.

This matrix is a measured fact at the pinned revision and not a plan. Every status below was derived from the repository, never copied from `vault/specs/human-first-value-realization.md`; where the spec and the repository disagree the disagreement is in the Evidence column. The gate `V-HF-MATRIX-PREMISES` in `tools/test_human_first_value.py` re-checks every row against the repository and fails when a row stops matching, so a stale row cannot sit here silently.

## Status vocabulary (machine-checked)

| Status | Meaning | What the gate checks |
|---|---|---|
| LIVE | The owner exists and something on a real path calls it | Path exists and Symbol is found in it (`git grep -F`) |
| PARTIAL | Part of the owner exists, part is missing | The present part (Path, Symbol) is found AND every `MISSING path=...` or `MISSING symbol=... in=...` token in Evidence is really absent |
| ORPHAN | Defined and tested but nothing outside tests calls it | Path and Symbol exist AND no file under modules, tools or hooks (other than the defining file and `tools/test_*`) mentions the symbol as a word |
| UNKNOWN | Not present at HEAD, so what it does cannot be asserted | Path is absent from the working tree and from `HEAD` |

## Matrix

| Obligation | Owner | Path | Symbol | Status | Evidence |
|---|---|---|---|---|---|
| Applicability engine selects a capability for a mission | capability_runtime | modules/capability_runtime/applicability.py | def evaluate | LIVE | Gate sequence in `evaluate`; the surface_gate step (plan 01-01) sits after the anti-trigger veto. Called by `evaluate_all` and by `modules/gsd_x/tier.py`. |
| Contract loader keeps `surface_gate` | capability_runtime | modules/capability_runtime/contract.py | def from_dict | LIVE | `surface_gate` is a loaded field (V-HF-CONTRACT-LOADED fails when it is dropped). |
| Tier classifier passes changed files to the engine | gsd_x | modules/gsd_x/tier.py | def classify_prompt | LIVE | `changed_files` pass-through added in plan 01-01; invariance gates V-HF-TIER-PASSTHROUGH and V-HF-TIER-INVARIANT. |
| human_first_value contract declares its own relevance question | capability_runtime | vault/capability_runtime/contracts/human_first_value.json | surface_gate | LIVE | Contract JSON, loaded from the real contracts directory by `load_contracts`. |
| Surface classifier answers applicable / not_applicable / unknown | capability_runtime | modules/capability_runtime/human_first.py | def classify | LIVE | Reached by the engine through the contract's dotted `surface_gate` path (`_run_surface_gate` in applicability.py) and by `tools/design_gate.py`. The liveness scanner does not follow a dotted path inside contract JSON and flags the module ORPHAN at this revision; plan 01-03 task 3 declares it in the registry. |
| Experience block parser | design_gate | tools/design_gate.py | def parse_experience | LIVE | Absent block gives `experience_state` unassessed at tools/design_gate.py:856 (`out["experience_state"] = "unassessed" if parsed["experience"] is None else "declared"`). The spec cites tools/design_gate.py:700 for this; at this revision line 700 is not that assignment, so the spec line number is stale (the behaviour it describes is confirmed). |
| Experience contract hard filter | cdio | modules/cdio/scorer.py | def check_experience_contract | LIVE | Report-only filter: a breach withholds `is_done`, never moves score or verdict (CDIO-07 Lens 7). |
| Done verdict reads the hard filters | cdio | modules/cdio/scorer.py | def is_done | LIVE | `GateResult.is_done` at modules/cdio/scorer.py:711 withholds done on a breached filter. |
| Value block parser | design_gate | tools/design_gate.py | def parse_value | LIVE | Top-level `value:` sibling of `experience:` (plan 01-02); called from `_human_first_value` in `design_gate`. |
| Value contract hard filter | cdio | modules/cdio/scorer.py | def check_human_first_value | LIVE | Called by `_human_first_value` in tools/design_gate.py:325; states unassessed, declared, breached. |
| Effect receipt verifier | capability_runtime | modules/capability_runtime/value_receipt.py | def verify_receipt | ORPHAN | Pure function defining `hfpe.value_receipt/1`; no caller outside `tools/test_*` and no store, by plan 01-02. A product's own server is the intended caller (HF-05, a later phase). |
| Stop-event enforcement of a family done-gate | hooks | hooks/hook-dispatcher.js | Stop-chain | PARTIAL | The Stop chain exists. The spec (F4) says hooks/hook-dispatcher.js:304 runs tools/family_donegate_stop.py and blocks on a VIOLATED entry; at this revision the dispatcher does not reference it, so that claim is false here. At bb4db9f45 the dispatcher did (line 304). MISSING symbol=family_donegate_stop in=hooks/hook-dispatcher.js |
| Family done-gate Stop script | tower | tools/family_donegate_stop.py | def main | UNKNOWN | Absent at HEAD. Present on revisions bb4db9f45, a9db1d434 and 4597c444c, which are not ancestors of HEAD (they live on other branches). Phase 2 depends on this row. |
| Design done-gate Stop script (requires a cdio-reviewer APPROVE) | cdio | tools/design_donegate_stop.py | def main | UNKNOWN | Absent at HEAD. Present on revisions a9db1d434 and 4597c444c, which are not ancestors of HEAD. The spec cites dispatcher line 309 for it; absent here. |
| Tower family done-gate judge | tower | modules/tower/donegate.py | def judge | PARTIAL | Judges every ACTIVE entry of a family generation and states `would_block`; the module header says it has no enforce mode. MISSING symbol=def enforce in=modules/tower/donegate.py |

## Facts the next phase starts from

1. **tools/family_donegate_stop.py is UNKNOWN.** It does not exist at HEAD. Phase 2's plan to enforce a CANDIDATE obligation through the existing stop script has no existing script to enforce through in this repository. Resolving it takes one of: a merge or cherry-pick of bb4db9f45 and its successors (4597c444c) from the branch that holds them, or a new script written in Phase 2 and recorded as new.
2. **tools/design_donegate_stop.py is UNKNOWN.** Same situation; revisions a9db1d434 and 4597c444c hold it.
3. **hooks/hook-dispatcher.js has no reference to either script at HEAD.** The Stop-event enforcement path the spec calls "already existing" is not wired in this tree. Resolving it takes the same revisions, since the dispatcher reference landed with them.
4. **The value path has no enforcing caller.** The value contract is parsed and reported by `tools/design_gate.py`; whether anything blocks on it at Stop depends on facts 1 to 3. `verify_receipt` has no caller until a product's server uses it.
5. **modules/tower/donegate.py is report-only.** It reports `would_block` and cannot refuse anything; enforcement is a separate decision.
