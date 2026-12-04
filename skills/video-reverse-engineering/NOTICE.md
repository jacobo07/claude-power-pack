# NOTICE: video-reverse-engineering

Source: Owner's own skill (VRE W1-W3), user-level install
Version: W1-W3 as installed 2026-12-01
Licence: Owner-authored, no external licence. Its own licence wall (vre/deps.py) excludes non-commercial engines; unchanged.
Vendored 2026-12-01 (GEX44 mission uwre, Phase 2) from the Owner's laptop user-level install, staged in `~/missions/uwre-stage/skills/video-reverse-engineering/`.
Content hash (recipe in modules/uwre/adapters.py::vendored_hash, NOTICE.md and cache dirs excluded): `9f4eefe2032b52a91606002113d7d07cc995b3e93513de17b24c0e6b9bec31a7`.
(Corrected 2026-12-03: the first recorded hash, `e28248c2...`, was taken over a stray untracked `.ruff_cache/` in the mission
worktree, so no clean checkout could ever match it. The committed files are unchanged; the new value is over a clean GEX44 checkout.)

## Divergences
None. Files copied verbatim; `__pycache__`, `*.pyc`, `.pytest_cache` and `.ruff_cache` excluded.

## Wiring
Called by `modules/uwre/adapters.py` with a presence + content-hash check at runtime. Not edited by UWRE; changes go upstream or
into a documented divergence here first.
