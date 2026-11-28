# Constitution -- `tools/test_design_render_url.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `ok(name: str, cond: bool, detail: str='')`
- `png(w: int, h: int)`
- `site()`
- `serve(root: str)`
- `cli(*args)`
- `app(name: str, body: str='export default function Page() { return null }\n')`
- `record(files: list)`
- `failed(row: dict)`
- `hook(script: Path, payload: dict)`
- `transcript(writes: list)`
- `main()`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
