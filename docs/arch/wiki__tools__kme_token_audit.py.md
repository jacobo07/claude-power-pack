# Architecture Spec -- `wiki/tools/kme_token_audit.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> KME token audit: scan Claude Code transcripts, attribute token usage.

**Files:** 1  ·  **LOC:** 263  ·  **Public symbols:** 8

### Public interface
- `text_of(content)` (function, `wiki/tools/kme_token_audit.py`)
- `user_text(sess, tx)` (function, `wiki/tools/kme_token_audit.py`)
- `tool_key(name, inp)` (function, `wiki/tools/kme_token_audit.py`)
- `scan_file(path, sess)` (function, `wiki/tools/kme_token_audit.py`)
- `new_sess(proj, sid)` (function, `wiki/tools/kme_token_audit.py`)
- `scan_project(pdir)` (function, `wiki/tools/kme_token_audit.py`)
- `classify(s)` (function, `wiki/tools/kme_token_audit.py`)
- `main()` (function, `wiki/tools/kme_token_audit.py`)

### Dependencies
`argparse`, `collections`, `json`, `os`, `re`, `sys`

### Module type
- single-file module
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Design decisions: _(Owner-defined; fill in during planning.)_
- Tradeoffs: _(Owner-defined; fill in during planning.)_
- What this module does NOT do: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
