# Constitution -- `modules/deep-research/evidence_ledger.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `now_iso()`
- `sha256_text(text: str)`
- `normalize_with_map(text: str)`
- `normalize(text: str)`
- `locate_quote(snapshot: str, quote: str)`
- `numbers_in(text: str)`
- `EvidenceLedger`
- `audit_ledger(path: Path)`
- `render_evidence_md(ledger: EvidenceLedger, max_claims: int=60)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
