# PRD (Tier 1 -- Standard Task) -- `tools/test_design_render_url.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> V-DRU-*: app surfaces are reviewed on their RUNNING route, never on an arbitrary PNG (spec design-surface-router.md,

**Files:** 1  ·  **LOC:** 239  ·  **Public symbols:** 11

### Public interface
- `ok(name: str, cond: bool, detail: str='')` (function, `tools/test_design_render_url.py`)
- `png(w: int, h: int)` (function, `tools/test_design_render_url.py`)
- `site()` (function, `tools/test_design_render_url.py`)
- `serve(root: str)` (function, `tools/test_design_render_url.py`)
- `cli(*args)` (function, `tools/test_design_render_url.py`)
- `app(name: str, body: str='export default function Page() { return null }\n')` (function, `tools/test_design_render_url.py`)
- `record(files: list)` (function, `tools/test_design_render_url.py`)
- `failed(row: dict)` (function, `tools/test_design_render_url.py`)
- `hook(script: Path, payload: dict)` (function, `tools/test_design_render_url.py`)
- `transcript(writes: list)` (function, `tools/test_design_render_url.py`)
- `main()` (function, `tools/test_design_render_url.py`)

### Dependencies
`__future__`, `functools`, `http`, `json`, `os`, `struct`, `subprocess`, `sys`, `tempfile`, `threading`, `time`, `zlib`, `pathlib`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
