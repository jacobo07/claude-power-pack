# PRD (Tier 1 -- Standard Task) -- `tools/analyze_transcripts.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> analyze_transcripts.py -- retrospective analysis of real agent sessions (/analyze-transcripts).

**Files:** 1  ·  **LOC:** 662  ·  **Public symbols:** 5

### Public interface
- `is_hook_block(text: str)` (function, `tools/analyze_transcripts.py`)
- `analyze(proj_base=None, project: str | None='', since=None, until=None, session: str | None=None, last: bool=False, max_files: int=400, max_bytes: int=4000000000, max_seconds: float=600.0, known: set | None=None)` (function, `tools/analyze_transcripts.py`)
- `te_usage_keys()` (function, `tools/analyze_transcripts.py`)
- `render(r: dict, top: int=5, focus: str='all')` (function, `tools/analyze_transcripts.py`)
- `main(argv=None)` (function, `tools/analyze_transcripts.py`)

### Dependencies
`__future__`, `argparse`, `json`, `os`, `re`, `sys`, `time`, `collections`, `datetime`, `pathlib`, `transcript_events`, `ceps`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
