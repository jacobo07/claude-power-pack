# Constitution -- `modules/decision_review`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `score_predictions(record: DecisionRecord, realized: dict[str, object])`
- `attribute(record: DecisionRecord, *, execution_ok: bool=True, context_changed: bool=False, failed_risk_was_accepted: bool | None=None)`
- `calibrate(records: list[DecisionRecord | dict])`
- `classify_reversibility(obj: DecisionObject)`
- `compute_blast_radius(obj: DecisionObject)`
- `compute_dcs(obj: DecisionObject)`
- `in_scope(obj: DecisionObject, reversibility: Reversibility, blast: dict, precedent: dict | None)`
- `route_tier(obj: DecisionObject, reversibility: Reversibility, blast: dict)`
- `evidence_burden_met(obj: DecisionObject, reversibility: Reversibility)`
- `adversarial_pass(obj: DecisionObject)`
- `review_decision(obj: DecisionObject, *, precedent: dict | None=None, placement: dict | None=None, registry: Registry | None=None, ts: str='')`
- `EvidenceType(str, Enum)`
- `Reversibility(str, Enum)`
- `ReviewTier(str, Enum)`
- `Verdict(str, Enum)`
- `Evidence`
- `DecisionObject`
- `DecisionRecord`
- `Registry`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
