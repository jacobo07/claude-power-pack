# Constitution -- `tools/test_analyze_transcripts.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ok(g, e)`
- `bad(g, d)`
- `check(g, cond, ev, diag)`
- `owner(text, i=0, **kw)`
- `asst(i, text='', tools=(), mid=None, usage=None)`
- `result(i, tid, text, err=False)`
- `hook(i, name, timed_out=False, ms=100)`
- `write(base: Path, sid: str, recs, extra_lines=(), proj='proj')`
- `session_with_findings()`
- `second_session_same_failure()`
- `clean_session()`
- `run(base, **kw)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
