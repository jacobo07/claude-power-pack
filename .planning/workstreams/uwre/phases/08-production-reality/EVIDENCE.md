# Phase 8 evidence (2026-12-02, GEX44, worker epoch 14)

Every figure below was printed by the command in its row during this epoch. Nothing is carried over from memory.

| # | Instrument | Command | Result |
|---|---|---|---|
| 1 | Phase 8 gates (reality scan, documented tools, fiction, metrics, ratchet, PP regression) | `python3 tools/uwre_pw_shim.py tools/test_uwre_p8.py` | SUMMARY 25/25, wall 3.9 s |
| 2 | Phase 2 gates (DNA, store, resume, interruption, tamper, route) | `python3 tools/uwre_pw_shim.py tools/test_uwre_p2.py` | TOTAL 55 PASS 55 FAIL 0 |
| 3 | Phase 3 gates (acquire, rebuild, rights withheld, filler) | `python3 tools/uwre_pw_shim.py tools/test_uwre_p3.py` | 21/21, wall 29 s |
| 4 | Phase 6 gates (template, library, provenance, licence) | `python3 tools/uwre_pw_shim.py tools/test_uwre_p6.py` | 24/24, wall 16 s |
| 5 | PP baseline inheritance | inside row 1 (PP-02) | INHERITANCE_PASS=31/31 |
| 6 | PP reachability | inside row 1 (PP-03) | offenders=65, main baseline=65, no UWRE module among them |
| 7 | PP additive-only diff | inside row 1 (PP-01) | 3 files outside UWRE paths changed (design_routes.json, ukdl-universal.md, reachability_registry.json), additions only |
| 8 | Repo due diligence | `tools/uwre_repo_diligence.py` output kept in phases/01-discovery/repo-diligence.json | 23 repos, metadata only, nothing cloned or executed |

## Limits that stay true

- `tools/test_uwre.py` runs the whole done-gate inside GATE-07 (about 40 min under load) and exceeds a 300 s bound; it is therefore not a probe of any claim (it would recurse into UWRE-26). It is run once by hand per release.
- UWRE-09 and UWRE-12 are EXPERIMENTAL. VID-05, VID-06, VID-07, VID-09 fail on measurement. VID-05/06 sit in a falsified region (see STATE.md method pivot 2).
- Screenshot and video holdouts were never registered, so they were never spent. This is a gap, not a pass.
- The fresh-agent test spent holdout_url; the rebuilt geometry-only site reached judge FAIL at width 375 (instrument blind width, boxes 0.556 after heal). Not a golden-path pass at 375.
- No second project adopted the ratchet candidate, so it is promoted at project level only.
