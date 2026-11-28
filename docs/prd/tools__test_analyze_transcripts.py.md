# PRD (Tier 1 -- Standard Task) -- `tools/test_analyze_transcripts.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-AT-* -- /analyze-transcripts behaviour, hermetic (every fixture lives in a tmp proj_base).

**Files:** 1  ·  **LOC:** 305  ·  **Public symbols:** 13

### Public interface
- `ok(g, e)` (function, `tools/test_analyze_transcripts.py`)
- `bad(g, d)` (function, `tools/test_analyze_transcripts.py`)
- `check(g, cond, ev, diag)` (function, `tools/test_analyze_transcripts.py`)
- `owner(text, i=0, **kw)` (function, `tools/test_analyze_transcripts.py`)
- `asst(i, text='', tools=(), mid=None, usage=None)` (function, `tools/test_analyze_transcripts.py`)
- `result(i, tid, text, err=False)` (function, `tools/test_analyze_transcripts.py`)
- `hook(i, name, timed_out=False, ms=100)` (function, `tools/test_analyze_transcripts.py`)
- `write(base: Path, sid: str, recs, extra_lines=(), proj='proj')` (function, `tools/test_analyze_transcripts.py`)
- `session_with_findings()` (function, `tools/test_analyze_transcripts.py`)
- `second_session_same_failure()` (function, `tools/test_analyze_transcripts.py`)
- `clean_session()` (function, `tools/test_analyze_transcripts.py`)
- `run(base, **kw)` (function, `tools/test_analyze_transcripts.py`)
- `main()` (function, `tools/test_analyze_transcripts.py`)

### Dependencies
`__future__`, `io`, `json`, `os`, `sys`, `tempfile`, `time`, `contextlib`, `datetime`, `pathlib`, `analyze_transcripts`, `transcript_events`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
