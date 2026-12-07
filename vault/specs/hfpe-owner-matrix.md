# HFPE owner matrix (HF-01)

Pinned revision: fc5b677cbb2e5d67a41215db463abc7eac8ebff0
Measured: 2026-12-04 on main (pin 5726eae11), by `git grep` (fixed strings), `git ls-tree`, `git merge-base` and `git log` in the working tree of that revision. Re-measured 2026-12-06 for the port onto feature/knowledge-acquisition: the pin is feature fc5b677cb, the base of the port, and rows 34-37 state what is true on feature (on main, design_donegate_stop.py is absent and rendered_checks.py present; on feature it is the other way round).

Rows 32-33 were re-measured in the working tree of the plan 02-01 port commit; every other row keeps the pinned measurement.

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
| Stop-event enforcement of a family done-gate | hooks | hooks/hook-dispatcher.js | family_donegate_stop.py | LIVE | On feature the repository Stop chain has run tools/family_donegate_stop.py since 47aec8ee5 (2026-11-16, Taste Skill absorption), after output_contract_stop.js; its comment now names both suites, tools/test_taste_absorption.py and tools/test_tower_hf_candidate.py. On main the same stanza was PORTED in plan 02-01 from 4597c444c:hooks/hook-dispatcher.js:297-302. The installed dispatcher under ~/.claude/hooks is Owner-side. |
| Family done-gate Stop script | tower | tools/family_donegate_stop.py | def main | LIVE | On feature since 47aec8ee5; the committed file is byte-identical to 4597c444c:tools/family_donegate_stop.py, sha256 2f171c22f07fb33616c7d182208b21be7c4fa13fa3534304342824f69598819f (V-TCAND-PORT-SHA pins it), so the main-side port and feature's own copy are the same bytes. Called by the row-above stanza. |
| Design done-gate Stop script (requires a cdio-reviewer APPROVE) | cdio | tools/design_donegate_stop.py | def main | LIVE | On feature since 00401fa7f (2026-11-17, design surface router + design done-gate); the repository Stop chain runs it right after tools/family_donegate_stop.py. On main it is absent (UNKNOWN there; revisions a9db1d434 and 4597c444c hold it). |
| Rendered-page checks (epic: an existing verification authority) | cdio | modules/cdio/rendered_checks.py | def evaluate | UNKNOWN | Absent at HEAD on feature. Present on main since 55edd3a70 (rendered-page checks as a warning-only CANDIDATE), which is not an ancestor of feature; the epic links it as an existing owner. |
| Tower family done-gate judge | tower | modules/tower/donegate.py | def judge | PARTIAL | Judges every ACTIVE entry of a family generation and states `would_block`; the module header says it has no enforce mode. MISSING symbol=def enforce in=modules/tower/donegate.py |

## Facts the next phase starts from

1. **tools/family_donegate_stop.py was UNKNOWN and is now ported.** Phase 2 (plan 02-01) materialised it byte-identical from 4597c444c (sha256 pinned in row 33), not by merge or cherry-pick, so a CANDIDATE obligation can be enforced through the existing Stop script. Live activation is Owner-side: the installed dispatcher and the live skill install under ~/.claude are not written by any plan and stay UNJUDGED on this host.
2. **tools/design_donegate_stop.py differs by branch.** On main it is UNKNOWN (revisions a9db1d434 and 4597c444c hold it); on feature it is LIVE (row 36). The checks read the row's status instead of assuming either.
3. **hooks/hook-dispatcher.js references tools/family_donegate_stop.py** in the repository Stop chain on both branches; on feature it also references tools/design_donegate_stop.py. The repository dispatcher is not the one Claude Code runs until the Owner copies it into ~/.claude/hooks.
3a. **modules/cdio/rendered_checks.py is UNKNOWN on feature** (row 37): the epic links it as an existing owner, but it exists only on main.
4. **The value path still has no enforcing caller on real data.** The value contract is parsed and reported by `tools/design_gate.py`; `verify_receipt` has no caller until a product's server uses it, and no stored family entry carries an evaluable value check yet (fact 6).
5. **modules/tower/donegate.py is report-only.** It reports `would_block` and cannot refuse anything; enforcement is a separate decision.
6. **At HEAD every stored B0 check is prose or empty.** `tools/test_tower_checks.py` measures the real population: UNRUNNABLE_PROSE 41, EMPTY 29, evaluated 0. The ported gate therefore has never blocked on real data, and no existing family enforces anything today; only a fixture family (V-TCAND-STOP-*) has been seen to block.
