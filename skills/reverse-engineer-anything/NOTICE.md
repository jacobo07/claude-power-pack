# NOTICE: reverse-engineer-anything

Source: https://github.com/morluto/rea (head eac728f at 2026-12-01), skill only
Version: REA v42 skill card
Licence: MIT, Copyright (c) 2026 morluto; LICENSE fetched from upstream main 2026-12-01 (the staged copy had none). Third-party; licence verified before copy. The REA MCP server is NOT vendored and not registered.
Vendored 2026-12-01 (GEX44 mission uwre, Phase 2) from the Owner's laptop user-level install, staged in `~/missions/uwre-stage/skills/reverse-engineer-anything/`.
Content hash (recipe in modules/uwre/adapters.py::vendored_hash, NOTICE.md excluded): `db1655381a8875c2f0fdd3f19a2f5135ab4f3e21e2a85ea09551f45004a6db03`.

## Divergences
None. Files copied verbatim; `__pycache__`, `*.pyc` and `.pytest_cache` excluded.

## Wiring
Called by `modules/uwre/adapters.py` with a presence + content-hash check at runtime. Not edited by UWRE; changes go upstream or
into a documented divergence here first.
