# PRD (Tier 1 -- Standard Task) -- `tools/video_audio_audit.py`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

> Acoustic audit of a finished video: what a machine can say about its audio, and nothing it cannot.

**Files:** 1  ·  **LOC:** 125  ·  **Public symbols:** 8

### Public interface
- `run(cmd)` (function, `tools/video_audio_audit.py`)
- `probe(path)` (function, `tools/video_audio_audit.py`)
- `loudness(path)` (function, `tools/video_audio_audit.py`)
- `silences(path, noise_db=-38, min_d=0.5)` (function, `tools/video_audio_audit.py`)
- `mean_volume(path, t0, t1)` (function, `tools/video_audio_audit.py`)
- `transcribe(path)` (function, `tools/video_audio_audit.py`)
- `norm_words(text)` (function, `tools/video_audio_audit.py`)
- `main()` (function, `tools/video_audio_audit.py`)

### Dependencies
`argparse`, `difflib`, `json`, `re`, `subprocess`, `sys`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
