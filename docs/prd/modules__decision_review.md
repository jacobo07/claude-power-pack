# PRD (Tier 1 -- Standard Task) -- `modules/decision_review`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Decision Review Kernel (DRK) — the executable Decision axis of the Claude Power Pack.

**Files:** 4  ·  **LOC:** 850  ·  **Public symbols:** 19

### Public interface
- `score_predictions(record: DecisionRecord, realized: dict[str, object])` (function, `modules/decision_review/accountability.py`)
- `attribute(record: DecisionRecord, *, execution_ok: bool=True, context_changed: bool=False, failed_risk_was_accepted: bool | None=None)` (function, `modules/decision_review/accountability.py`)
- `calibrate(records: list[DecisionRecord | dict])` (function, `modules/decision_review/accountability.py`)
- `classify_reversibility(obj: DecisionObject)` (function, `modules/decision_review/decision_kernel.py`)
- `compute_blast_radius(obj: DecisionObject)` (function, `modules/decision_review/decision_kernel.py`)
- `compute_dcs(obj: DecisionObject)` (function, `modules/decision_review/decision_kernel.py`)
- `in_scope(obj: DecisionObject, reversibility: Reversibility, blast: dict, precedent: dict | None)` (function, `modules/decision_review/decision_kernel.py`)
- `route_tier(obj: DecisionObject, reversibility: Reversibility, blast: dict)` (function, `modules/decision_review/decision_kernel.py`)
- `evidence_burden_met(obj: DecisionObject, reversibility: Reversibility)` (function, `modules/decision_review/decision_kernel.py`)
- `adversarial_pass(obj: DecisionObject)` (function, `modules/decision_review/decision_kernel.py`)
- `review_decision(obj: DecisionObject, *, precedent: dict | None=None, placement: dict | None=None, registry: Registry | None=None, ts: str='')` (function, `modules/decision_review/decision_kernel.py`)
- `EvidenceType(str, Enum)` (class, `modules/decision_review/decision_record.py`)
- `Reversibility(str, Enum)` (class, `modules/decision_review/decision_record.py`)
- `ReviewTier(str, Enum)` (class, `modules/decision_review/decision_record.py`)
- `Verdict(str, Enum)` (class, `modules/decision_review/decision_record.py`)
- `Evidence` (class, `modules/decision_review/decision_record.py`)
- `DecisionObject` (class, `modules/decision_review/decision_record.py`)
- `DecisionRecord` (class, `modules/decision_review/decision_record.py`)
- `Registry` (class, `modules/decision_review/decision_record.py`)

### Dependencies
`__future__`, `decision_record`, `re`, `json`, `os`, `dataclasses`, `enum`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
