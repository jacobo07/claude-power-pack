# Constitution -- `tools/test_gsd_mission_capsule_v2.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `check(gate, cond, ev='')`
- `git(root, *args)`
- `make_repo()`
- `io(children=CLEAR, transcript=True)`
- `R`
- `stop_run(argv)`
- `launch_run(argv, cwd)`
- `mission(mid, *, v2=True, epoch=1, state=None, note=None, **extra)`
- `host(mid, **row)`
- `run(sessions, now=NOW, children=CLEAR, transcript=True)`
- `row_of(rows, mid)`
- `events(mid)`
- `wipe()`
- `halt_run(sessions, now=NOW, children=CLEAR, transcript=True, gsd=GSD_OK, alive=gone, fp=None)`
- `sealed(key)`
- `quiet(fn, *a, **k)`
- `halt_section()`
- `sup(now, sessions, gsd, children=CLEAR)`
- `backoff_section()`
- `deadline_section()`
- `note_section()`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
