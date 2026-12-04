# HFPE mission: execution plane = GEX44 (Owner 2026-12-04: "start it on GEX44")

The laptop arm was refused by resource_admission (831 MB < 3000 MB floor), so the mission runs on GEX44.

- PP clone: `~/missions/hfpe`, from the laptop branch `hfpe/value-realization` (head 08ffb24be + this note).
- Orca X: `~/missions/hfpe-orcax`, cloned from a bundle of the private repo's origin/main `60dfe963` (the
  ORCA-HFPE-001 intake commit). The OX-HF-01..18 list is `.planning/BACKLOG-INTAKE-2026-12-04-human-first-product-experience.md`
  in that clone. Do Phase 3 work on a NEW branch there (`hfpe/reference-slice`). Never copy Orca X source, names
  or private paths into this PP repo; only generic patterns and sanitized results.
- Orca X has no node_modules on GEX44: install with its own lockfile manager. An e2e that needs a display may run
  under xvfb if present. If it cannot run, the verdict is UNKNOWN with the reason, never PASS.
- Laptop-only (judge as UNJUDGED here): anything that reads the live `~/.claude` install (hook registration of
  family_donegate_stop / design_donegate_stop on the laptop, laptop transcripts). Repo code and tests run here.
- Hand-back: the laptop fetches the worker's branch over ssh. Do not push from the worker.
- No merge to main, no deploy, no GitHub issue closure. Comments on issues #26/#15 need network credentials;
  if absent, write the comment text into `.planning/` for the Owner.
- P5 (second-family pilot) is BLOCKED: the Owner has named no product.
