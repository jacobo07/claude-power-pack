# USIE knowledge index (Universal Social Intelligence Engine)

Start here. What it is: a small Claude Power Pack capability, `modules/usie/`, that gives any agent real public social evidence
(Reddit communities and history, X posts by id or linked from elsewhere) with provenance, dedup, hashed authors, redacted PII,
explicit cost and degraded-state reporting. Entry for agents: `skills/usie/SKILL.md`. Entry for programs: `python3 -m modules.usie.cli`.

| Question | Where |
|---|---|
| Is it operational, what is certified? | `python3 -m modules.usie.cli status` and `capabilities` |
| How do I ask for evidence / get results back? | `skills/usie/SKILL.md` (commands, result contract, exit codes) |
| Which providers, why, licence and terms? | `vault/programs/usie/provider_comparison.json`, certificates in `vault/programs/usie/certs/` |
| What did the engine replace / reuse? | `vault/programs/usie/capability_matrix.json` |
| Limits and honest scope (no global X search, biased X discovery) | `skills/usie/SKILL.md` coverage line; `vault/programs/usie/MISSION.md` D3 |
| Measured baseline, targets | `vault/programs/usie/benchmarks/baseline.json`, `production_reality_last.json` |
| Contracts I must respect | `vault/programs/usie/CONTRACT-VERBATIM.md` (Owner text), `MISSION.md` decisions D1..D8 |
| What can I run to prove it works | `python3 -m pytest -q tests/usie`; `cli gate production-reality | adversarial | mutation | docs-runtime`; `cli gate` (25 done-gates) |
| How does query learning work | `vault/programs/usie/flywheel/RULE.json` (committed before each cycle), `CYCLE-1-NOTE.md`, `cycle-2*.json` |
| Consumers | `cli export udie` (UDIE SignalItem JSON, consumed out of process), `cli export copy` (author-free themes) |
| Workstream history, decisions, evidence per phase | `.planning/workstreams/usie/` (STATE.md, phases/NN-*/EVIDENCE.md) |
| How to continue evolving it | `skills/usie/SKILL.md` section "Diagnose, verify, continue" |

Status of items still being written (PLANNED, not yet available): `vault/programs/usie/HANDOFF.md`, `META-ANALYSIS.md`, UKDL entries (Phase 9).
