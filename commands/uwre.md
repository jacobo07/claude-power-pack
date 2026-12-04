---
name: uwre
description: "Universal Web Reconstruction Engine entry: classify a reference (URL/video/screenshots/component/project), open a run, check status, resume, validate Web DNA."
allowed-tools:
  - Read
  - Bash
argument-hint: "classify <ref> | init <run_id> <ref> | status <run_id> | resume <run_id> | adapters | validate <dna.json>"
---

# /uwre

Run: `python3 -I tools/uwre.py $ARGUMENTS` from the repo root (`UWRE_RUNS` sets the run store, default `~/.uwre/runs`).
Skill card: `skills/uwre/SKILL.md`. Evidence contract: `vault/specs/uwre-web-dna.md`.
`tools/uwre.py` classifies, opens runs, shows status and validates DNA. Acquisition, rebuild, judge and heal are separate tools run through the shim (URL mode, see `skills/uwre/SKILL.md`): `python3 tools/uwre_pw_shim.py tools/uwre_acquire.py URL RUN_ID --allowed-use owned`, then `uwre_rebuild.py RUN_ID OUT`, `uwre_judge.py RUN_ID OUT`, `uwre_heal.py RUN_ID OUT`.
Screenshots to a geometry-only site (UWRE-10): `python3 tools/uwre_pw_shim.py tools/uwre_shots.py --shots DIR --run-id ID --out OUT` (see the skill card for flags).
One element of an acquired run to a scoped fragment (UWRE-11): `python3 tools/uwre_pw_shim.py tools/uwre_component.py --run RUN_ID --selector footer --out OUT --score` (see the skill card for flags).
