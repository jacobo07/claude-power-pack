# Architecture Spec -- `modules/deep-research/evidence_ledger.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> evidence_ledger.py — claim-level evidence for deep_research (DRX U1).

**Files:** 1  ·  **LOC:** 410  ·  **Public symbols:** 9

### Public interface
- `now_iso()` (function, `modules/deep-research/evidence_ledger.py`)
- `sha256_text(text: str)` (function, `modules/deep-research/evidence_ledger.py`)
- `normalize_with_map(text: str)` (function, `modules/deep-research/evidence_ledger.py`)
- `normalize(text: str)` (function, `modules/deep-research/evidence_ledger.py`)
- `locate_quote(snapshot: str, quote: str)` (function, `modules/deep-research/evidence_ledger.py`)
- `numbers_in(text: str)` (function, `modules/deep-research/evidence_ledger.py`)
- `EvidenceLedger` (class, `modules/deep-research/evidence_ledger.py`)
- `audit_ledger(path: Path)` (function, `modules/deep-research/evidence_ledger.py`)
- `render_evidence_md(ledger: EvidenceLedger, max_claims: int=60)` (function, `modules/deep-research/evidence_ledger.py`)

### Dependencies
`__future__`, `datetime`, `hashlib`, `json`, `os`, `re`, `sys`, `pathlib`, `typing`, `research_engines`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
