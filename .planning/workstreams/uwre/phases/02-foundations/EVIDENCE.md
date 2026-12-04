# Phase 2 evidence (2026-12-01, GEX44)

| # | Step | Command | Result |
|---|---|---|---|
| 1 | Licences before vendoring | GitHub API licence + LICENSE file | anydesign MIT; REA MIT (staged copy had no LICENSE, fetched upstream); VRE, image-calco Owner-authored |
| 2 | Vendor 4 skills | rsync into `skills/`, NOTICE.md each with content hash | 92 files; hash verified by `adapters.check_all()` |
| 3 | ULTRA DNA decision | spec `vault/specs/uwre-web-dna.md`, auditor `oneshot-architect-auditor` | 10 gaps (3 BLOCKER) found by 9 of 12 hand-built bad documents passing v0; all applied, record `phases/02-dna-audit.md` |
| 4 | Gates | `python3 -I tools/test_uwre_p2.py` | `TOTAL 55 PASS 55 FAIL 0` (31 mutation negatives) |
| 5 | Gates phase 1 | `python3 -I tools/test_uwre.py` | 10/10 |
| 6 | CLI smoke | `tools/uwre.py init` on a URL and on a project folder, then `validate` | ok=true |

Limits: no owner skill was executed (presence + hash only); playwright is found but launching needs `tools/uwre_pw_shim.py`;
liveness reachability does not list modules/uwre as ORPHAN but no registry entry was added; token spend not measured.
Owner items (HR-001): none.
