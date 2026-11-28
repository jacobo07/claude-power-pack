# Constitution -- `modules/product_demo`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `Refusal(Exception)`
- `pii_findings(text: str, fixture: list)`
- `Capture`
- `main(argv=None)`
- `native_crash(rc)`
- `capture(spec_path: Path, viewport: str, out: Path, probe: bool=False)`
- `revise(tel: dict, output: dict)`
- `encode_extras(mp4: Path, formats: list, poster_t: float)`
- `run_viewport(spec, spec_path: Path, vp, out_root: Path, app_repo: Path | None)`
- `cmd_run(a)`
- `cmd_probe(a)`
- `main(argv=None)`
- `sha256_file(p: Path)`
- `git_commit(repo: Path | None)`
- `tool_versions()`
- `build(*, spec, viewport: str, capture_dir: Path, telemetry: dict, timeline: dict, outputs: dict, verdict: dict, app_repo: Path | None, revisions: list)`
- `staleness(manifest: dict, probe: dict)`
- `write(manifest: dict, path: Path)`
- `RunResult`
- `run_bounded(argv: list, *, timeout_s: float, cwd: str | None=None, env: dict | None=None, observe_pids=None)`
- `pid_alive(pid: int)`
- `SpecError(ValueError)`
- `Target`
- `Step`
- `Viewport`
- `Output`
- `DemoSpec`
- `parse(data: dict, source_path: Path | None=None)`
- `load(path: str | Path)`
- `screen_rect(stage: str, vp_w: int, vp_h: int)`
- `callout_rect(box: dict, text: str, n: int, scr: dict, avoid: list | None=None)`
- `compose(timeline: dict, capture_dir: Path, *, stage: str, fps: int, title: str, accent: str, host: str='')`
- `Segment`
- `Timeline`
- `read_ms(text: str)`
- `build(telemetry: dict, output: dict, hold_overrides: dict | None=None)`
- `cursor_at(tl: Timeline | dict, t_ms: float)`
- `Verdict`
- `ffmpeg_exe()`
- `probe(path: Path)`
- `frame_stats(path: Path, duration_s: float, n: int=SAMPLE_FRAMES)`
- `check_layout(layout: dict)`
- `validate(video: Path, *, layout: dict, timeline: dict, telemetry: dict, output: dict, canvas: tuple)`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
