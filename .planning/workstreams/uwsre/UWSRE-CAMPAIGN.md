# UWSRE campaign: security inherited by construction (approved 2026-12-06)

Owner approval: 2026-12-06, "sí" to the inline plan: run on GEX44, authority 160M + 3 auto top-ups of 40M,
12 cycles, 24 h. The Owner's full brief (38 sections) is stored verbatim next to this file:
`UWSRE-BRIEF.md` (sha256 in `UWSRE-BRIEF.md.sha256`). It is binding. Read its sections III, X, XIX, XX, XXVIII
and XXXIV before Phase 1; read the rest when its phase starts. This file carries what a fresh worker needs.

## Where the work lives

- GEX44 repo `/home/kobii/missions/uwsre-wt`, branch `mission/uwsre`. Base commit = an exact snapshot of the
  laptop's Claude Power Pack at `6a4fc532c` (branch `feature/knowledge-acquisition`). GEX44's own PP clone
  (`~/.claude/skills/claude-power-pack`) has a DIFFERENT history: never commit there, never treat it as this
  mission's tree. This repo has no remote: never push. Commits reach the laptop as `git format-patch` series
  relayed by a Windows session.
- GSD milestone: the ROOT `.planning/` of THIS repo (scaffolded 2026-12-06 from `UWSRE-PHASES.md`; the
  previous root milestone was ALL_COMPLETE and is archived under `.planning/milestones/auto-archived-*`).
  Campaign files stay in `.planning/workstreams/uwsre/`. When commits are relayed to the laptop, the root
  `.planning/{ROADMAP,STATE,PROJECT}.md` and `.planning/phases/` changes are NOT applied there (the laptop
  root milestone belongs to another track); everything else is.
- The laptop had 0.65 GB RAM free at approval; that is why the run is here. Heavy tests run on GEX44.

## What the reality scan found (laptop, 2026-12-06, read-only)

- Constitutive Baseline Ratchet EXISTS: family baselines (Tower), `vault/tower/families/*.json`,
  `vault/tower/baselines/<family>/B<n>.json`, `tools/family_baseline.py`, gates `tools/test_family_baselines.py`,
  `tools/test_baseline_generations.py`, `tools/test_tower_inheritance.py`. web_surface is at B7 with 27 entries;
  only one is security (`web_surface-repo-private-by-default`).
- Family activation = Owner-word triggers + 5 repo markers (next.config.*, astro.config.mjs, vercel.json).
  Static HTML, Vite, Express, Django, Remix etc. are not detected from the repo; no reclassification when a
  project gains auth, a DB, uploads or agents.
- secret_firewall: ENFORCING (`hook-dispatcher.js` registers `secret_firewall_gate.js` critical; deny tested by
  `~/.claude/hooks/tests/test-secret-firewall-failopen.js`).
- `tools/security_scan.py` (semgrep + osv-scanner, spec `vault/specs/security-scan.md`): implemented with a test,
  but DISCONNECTED: only the manual `/security-scan` command reaches it. On GEX44 the scanners themselves may be
  absent: check, install only into a venv under ~/missions, record it.
- No spec or module for post-quantum, CBOM or crypto agility was found by name; the repo-wide grep timed out,
  so that absence is probable, not proven.
- `~/missions/uwre` is the Universal Web RECONSTRUCTION Engine, an unrelated finished mission.

## Done-gate

`python tools/test_uwsre.py` (built in Phase 2, failing first, extended each phase). Exit 0 = complete and
proven; 10 = autonomous scope complete with a named Owner/external action outstanding; 1 = failing. It reads
evidence files bound to the tree hash, never prose or agent-written PASS lines, and it chains the anchor gates
plus `python modules/liveness/reachability.py`.

## Windows lane

Rows a GEX44 worker cannot run go in `.planning/workstreams/uwsre/WINDOWS-LANE.md` (id, exact commands,
expected evidence, why Windows) and the phase records them PENDING-WINDOWS, never PASS. Expected rows: apply the
patch series to the laptop repo; the installed-runtime (~/.claude) hook-to-host proof; the fresh-agent test on
the Owner's real install; any ~/.claude/settings.json or dispatcher registration (Owner command, HR-001).

## Laws (from the brief, binding)

Extend owners, never build a parallel one (no second firewall, ratchet, registry, scheduler or evidence store).
Security comes from repo evidence, not prompt words. Missing evidence is never NOT_APPLICABLE and never PASS.
A file, hook file, registration or green test is not activation: prove each boundary. No custom crypto, no
"quantum-safe" claims from config, hybrid TLS is not PQ authentication. Synthetic fixtures and credentials only;
no scanning of third-party or production systems; TLS probes only against the Owner's own domains
(jacobolopezcortijo.com first). Tenant C is a synthetic reference profile only. Every bug: vault incident +
UKDL seed (iteration protocol `UWSRE-ITERATION.md`, a copy of the Owner's iteration standard). Two identical
failures: pivot. UNKNOWN / INCONCLUSIVE / BLOCKED are never promoted to PASS. Micro-commits.

## Owner-only actions (name them in one line when reached)

1. Writing ~/.claude/settings.json, the global hook dispatcher, or permissions.
2. Landing the patch series on the laptop's shared branch, pushing, merging.
3. Any paid service, new persistent service, or probe beyond the Owner's own domains.
