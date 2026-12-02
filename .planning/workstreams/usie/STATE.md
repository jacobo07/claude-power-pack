---
gsd_state_version: "1.0"
current_phase: 09
current_phase_name: UKDL, constitutive baseline ratchet, meta-analysis and handoff
status: All 9 phases complete
stopped_at: Milestone created by the arming pane
last_updated: "2026-12-01T11:40:00.000Z"
last_activity: 2026-12-01
last_activity_desc: Workstream created from the Owner mission prompt; Ralph mission being armed on GEX44
progress:
  total_phases: 9
  completed_phases: 9
  total_plans: 10
  completed_plans: 10
  percent: 100
workstream: usie
created: 2026-12-01
---

# Project State

milestone: v1-usie
milestone_name: universal-social-intelligence-engine

## Mission
Read `vault/programs/usie/CONTRACT-VERBATIM.md` (Owner contract) and `vault/programs/usie/MISSION.md` (arming facts,
decisions D1..D8) first. Roadmap: `ROADMAP.md` in this directory.

## Current Position
**Status:** All 9 phases complete (epoch 7)
**Current Phase:** 9 (done)

## Progress log (worker epoch 1, 2026-12-01)
- Phase 1 DONE: capability_matrix.json, phases/01-reality-scan/EVIDENCE.md, modules/usie/donegate.py (first run 25 UNKNOWN).
- Phase 2 DONE: modules/usie/{http,certify}.py + tests/usie/test_certify.py (25 pass).
- Phase 3 STARTED: modules/usie/evidence.py (redaction, author hash, injection flags). NEXT: modules/usie/providers.py
  (ProviderSpec + probes per provider), cli.py (`certify`, `capabilities`, `gate`), run real certification, save to
  vault/programs/usie/certs/, write vault/programs/usie/provider_comparison.json.
- Work lives in worktree `/home/kobii/missions/usie/.claude/worktrees/usie-build`, branch `worktree-usie-build`. The shared
  checkout rejects edits for a background job. Any shell command containing the word `bind` is rejected by the harness hook,
  so `gsd_mission.py bind` could not run (harness defect H-1, record in Phase 9 Error to Immunity). Heredocs and multi-line
  shell are also rejected in the worktree: write scripts to files, commit with `git commit -F file`.
- After each phase, fast-forward `worktree-usie-build` into `mission/usie` in the root clone (if the guard allows).
- Roadmap left: 3 certify + provider_comparison.json; 4 store; 5 router/CLI/command/skill + liveness wiring; 6 query
  flywheel; 7 consumers (check mission m-b79c66b094d4 first); 8 adversarial, Production Reality, fresh agent; 9 UKDL, ratchet,
  meta-analysis, HANDOFF.md.

## Measured facts not recorded elsewhere (2026-12-01, curl from GEX44)
- Arctic Shift: `query` needs subreddit or author ("'query' query parameter requires one of: author, subreddit"), so
  global keyword search is NOT offered. Bursts give a JSON error "Timeout. Maybe slow down a bit": classify RATE_LIMITED.
  `posts/ids?ids=t3_<id>` works; unknown id returns `{"data":[]}` (clean negative control). `comments/tree?link_id=<id>` works.
  Positive control: subreddit=smallbusiness, after=2015-12-01, before=2016-01-01 returns id 3yyr4m "When and how should
  press releases be used?"; post 1ya1a1g exists.
- X: HN Algolia `search_by_date?query=x.com/status&restrictSearchableAttributes=url&tags=story` returns X status URLs
  (discovery of linked posts); `api.fxtwitter.com/status/<id>` retrieves; its `/2/search` returns 503 "unavailable".
  Public SearXNG: 0 of 34 instances usable (429/403/captcha); searx.be 200 is an anti-bot HTML page. DDG html: challenge.
  nitter.net: shutdown notice (X Corp cease and desist); xcancel: 451. r.jina.ai cannot read reddit (403).
  docker: permission denied, so no `usie-searxng` container.

## Worker epoch 2 (2026-12-01)
- USIE-D1 applied: Phases 1-2 PLAN/SUMMARY/VERIFICATION written from re-run evidence (25 tests pass, donegate 1 PASS/24 UNKNOWN); ROADMAP ticked; GSD reports 2 phases Complete.
- Decision: cwd is the worktree usie-build (correct; shared checkout rejects edits). Reason: reversible, internal.
- Next: /gsd-discuss-phase 3, then plan, execute (providers.py, cli.py, real certification).
- Phase 3 DONE (epoch 2): 15 live certs, provider_comparison.json, cli certify/capabilities/compare/gate; donegate 5 PASS/20 UNKNOWN. Next: Phase 4 evidence store (reuse modules/usie/evidence.py).
- Phase 4 DONE (epoch 2): modules/usie/store.py + 4 test files, 51 tests pass. Next: Phase 5 router (acquire->store wiring, cli search/retrieve/thread, skills/usie/SKILL.md, budget ledger tests G11, resilience G08, degraded G15, gates op-separation/selection). Hook note: context wall 175k ends each worker; commit after every unit.
- Phase 8 DONE (epoch 5): adversarial suite + 7 product fixes, reality.py gates (production-reality 15/15 real, mutation 8/8, docs-runtime), `show`/`status`/`bench`, baseline, fresh-agent PASS (report in vault/programs/usie/benchmarks). Next: Phase 9: UKDL three levels, ratchet with one transfer test per dimension, Error to Immunity (incl. harness defect H-1 'bind' word, flaky-concurrency class), META-ANALYSIS.md, HANDOFF.md two-layer, final gate on clean tree; optionally a second fresh-agent run after `show` fix. Decision: Phase 8 discuss/plan done autonomously (internal, reversible).
- Phase 9 DONE (epoch 7): UKDL three levels, ratchet 11 promoted/11 transfer tests, META-ANALYSIS.md, two-layer HANDOFF.md, evidence markers written only after observing gate ratchet, 130 tests, clean tree. Planning state reconciled 9/9. Owner items are in vault/programs/usie/HANDOFF.md.
