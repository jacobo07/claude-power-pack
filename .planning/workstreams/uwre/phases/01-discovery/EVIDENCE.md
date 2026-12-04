# Phase 1 evidence (2026-12-01, GEX44)

| # | Step | Command | Result | Verdict |
|---|---|---|---|---|
| 1 | Repo due diligence | `python3 -I tools/uwre_repo_diligence.py .../repo-diligence.json` | first run: 16/23 ok, exit 1, 7 x HTTP 403 rate limit (60/h unauthenticated); after the reset (waited ~25 min): `repos=23 ok=23 failed=[]` | PASS (metadata only) |
| 2 | Done-gate checker | `python3 -I tools/uwre_done_gate.py` | `SUMMARY PENDING=41` (no claims exist yet) | PASS as instrument; the project is 0/41 closed |
| 3 | Gate tests with negative controls | `python3 -I tools/test_uwre.py` | `TOTAL 10 PASS 10 FAIL 0` | PASS |
| 4 | GP1 baseline, first attempt | `python3 tools/verify.py` in the template | `Executable doesn't exist at ~/.cache/ms-playwright/chromium-1140/...` (pip playwright 1.48 vs installed chromium-1148) | FAIL, cause identified (R2) |
| 5 | GP1 baseline via shim | `python3 tools/uwre_pw_shim.py tools/verify.py` (cwd = GP1 template) | `27/27 PASS`, exit 0, wall 81.7 s (`time`, includes browser start for 4 viewports) | PASS |
| 6 | VRE tests | `pytest -q tests/test_text.py tests/test_track.py` in a venv (`~/missions/uwre-data/venv`) | killed by `timeout 100` twice, exit 143, no test output | UNVERIFIED (method changed, not retried) |
| 7 | image-calco on GEX44 | `python3 -I scripts/detect_scale.py <png>` | runs, printed `image 1440x900`; interface takes positional args, `--help` is read as a filename | runs; fidelity of its answer UNVERIFIED |

## Baseline (UWRE-22/golden path 1)
- Measured: GP1 behaviour suite 27/27 PASS in 81.7 s on GEX44, with the shim. Log: `~/missions/uwre-data/gp1-baseline-run.log` (outside git).
- NOT measured: fidelity of the template against the third-party reference video (the video is not compared here; the earlier
  design-gate APPROVE 88 was produced on the laptop and is not re-observed). The phone-filmed source bounds any fidelity claim.
- Time-to-reconstruct for GP1 is a laptop figure from 2026-12-01 (one long session) and is not re-measured: the by-hand run is not repeatable as a timing.

## Not done in Phase 1 (honest)
- No external repo was cloned or executed. Classification of the 23 is licence-measured, behaviour-claimed.
- `iteracion-avanzada-universal.txt` read (6,862 bytes): a fix-iteration protocol (read source, classify error CLASE 0-6, minimal fix with a pasted done-gate, UKDL seed). It governs repairs; adopt as the Phase 4 repair-round protocol.
- `knowledge-vault/UKDL/universal-knowledge.md` is absent; canonical equivalent `vault/knowledge_base/ukdl-universal.md` is used.
- Token spend for this phase was not measured by tooling; no figure is claimed (UWRE-40).

## Owner items (HR-001, nothing changed)
None this phase.
