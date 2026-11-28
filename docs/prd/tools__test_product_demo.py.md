# PRD (Tier 1 -- Standard Task) -- `tools/test_product_demo.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DEMO-* gates for modules/product_demo.

**Files:** 1  ·  **LOC:** 301  ·  **Public symbols:** 8

### Public interface
- `gate(name: str, ok: bool, evidence: str='')` (function, `tools/test_product_demo.py`)
- `base_spec()` (function, `tools/test_product_demo.py`)
- `tele(work_real_ms: int=6000, callout: str='Only the facts it needs')` (function, `tools/test_product_demo.py`)
- `Handler(http.server.SimpleHTTPRequestHandler)` (class, `tools/test_product_demo.py`)
- `spec_file(query: str='', name: str='spec.json', path: str | None=None)` (function, `tools/test_product_demo.py`)
- `capture(spec: Path, out: str, probe: bool, viewport: str='phone')` (function, `tools/test_product_demo.py`)
- `refusal_of(t: dict)` (function, `tools/test_product_demo.py`)
- `probe_state()` (function, `tools/test_product_demo.py`)

### Dependencies
`__future__`, `copy`, `functools`, `http`, `json`, `socketserver`, `subprocess`, `sys`, `tempfile`, `threading`, `time`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
