# PRD (Tier 1 -- Standard Task) -- `modules/product_demo`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Product demo capability: real software flows -> reproducible, validated demo videos.

**Files:** 9  ·  **LOC:** 1607  ·  **Public symbols:** 43

### Public interface
- `Refusal(Exception)` (class, `modules/product_demo/capture.py`)
- `pii_findings(text: str, fixture: list)` (function, `modules/product_demo/capture.py`)
- `Capture` (class, `modules/product_demo/capture.py`)
- `main(argv=None)` (function, `modules/product_demo/capture.py`)
- `native_crash(rc)` (function, `modules/product_demo/cli.py`)
- `capture(spec_path: Path, viewport: str, out: Path, probe: bool=False)` (function, `modules/product_demo/cli.py`)
- `revise(tel: dict, output: dict)` (function, `modules/product_demo/cli.py`)
- `encode_extras(mp4: Path, formats: list, poster_t: float)` (function, `modules/product_demo/cli.py`)
- `run_viewport(spec, spec_path: Path, vp, out_root: Path, app_repo: Path | None)` (function, `modules/product_demo/cli.py`)
- `cmd_run(a)` (function, `modules/product_demo/cli.py`)
- `cmd_probe(a)` (function, `modules/product_demo/cli.py`)
- `main(argv=None)` (function, `modules/product_demo/cli.py`)
- `sha256_file(p: Path)` (function, `modules/product_demo/manifest.py`)
- `git_commit(repo: Path | None)` (function, `modules/product_demo/manifest.py`)
- `tool_versions()` (function, `modules/product_demo/manifest.py`)
- `build(*, spec, viewport: str, capture_dir: Path, telemetry: dict, timeline: dict, outputs: dict, verdict: dict, app_repo: Path | None, revisions: list)` (function, `modules/product_demo/manifest.py`)
- `staleness(manifest: dict, probe: dict)` (function, `modules/product_demo/manifest.py`)
- `write(manifest: dict, path: Path)` (function, `modules/product_demo/manifest.py`)
- `RunResult` (class, `modules/product_demo/runner.py`)
- `run_bounded(argv: list, *, timeout_s: float, cwd: str | None=None, env: dict | None=None, observe_pids=None)` (function, `modules/product_demo/runner.py`)
- `pid_alive(pid: int)` (function, `modules/product_demo/runner.py`)
- `SpecError(ValueError)` (class, `modules/product_demo/spec.py`)
- `Target` (class, `modules/product_demo/spec.py`)
- `Step` (class, `modules/product_demo/spec.py`)
- `Viewport` (class, `modules/product_demo/spec.py`)
- `Output` (class, `modules/product_demo/spec.py`)
- `DemoSpec` (class, `modules/product_demo/spec.py`)
- `parse(data: dict, source_path: Path | None=None)` (function, `modules/product_demo/spec.py`)
- `load(path: str | Path)` (function, `modules/product_demo/spec.py`)
- `screen_rect(stage: str, vp_w: int, vp_h: int)` (function, `modules/product_demo/stage.py`)
- `callout_rect(box: dict, text: str, n: int, scr: dict, avoid: list | None=None)` (function, `modules/product_demo/stage.py`)
- `compose(timeline: dict, capture_dir: Path, *, stage: str, fps: int, title: str, accent: str, host: str='')` (function, `modules/product_demo/stage.py`)
- `Segment` (class, `modules/product_demo/timeline.py`)
- `Timeline` (class, `modules/product_demo/timeline.py`)
- `read_ms(text: str)` (function, `modules/product_demo/timeline.py`)
- `build(telemetry: dict, output: dict, hold_overrides: dict | None=None)` (function, `modules/product_demo/timeline.py`)
- `cursor_at(tl: Timeline | dict, t_ms: float)` (function, `modules/product_demo/timeline.py`)
- `Verdict` (class, `modules/product_demo/validate.py`)
- `ffmpeg_exe()` (function, `modules/product_demo/validate.py`)
- `probe(path: Path)` (function, `modules/product_demo/validate.py`)
- `frame_stats(path: Path, duration_s: float, n: int=SAMPLE_FRAMES)` (function, `modules/product_demo/validate.py`)
- `check_layout(layout: dict)` (function, `modules/product_demo/validate.py`)
- `validate(video: Path, *, layout: dict, timeline: dict, telemetry: dict, output: dict, canvas: tuple)` (function, `modules/product_demo/validate.py`)

### Dependencies
`__future__`, `argparse`, `hashlib`, `json`, `os`, `re`, `sys`, `time`, `datetime`, `pathlib`, `subprocess`, `dataclasses`, `tempfile`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
