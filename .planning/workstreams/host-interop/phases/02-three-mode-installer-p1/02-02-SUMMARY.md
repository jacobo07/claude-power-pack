# 02-02 Summary: skills projection (R4, R15)

Status: complete. Commits: a787a337 (T1), then one combined T2+T3 commit (gate file already held both; accepted).

## Declaration (T1)
33 skills declared: 7 compatible (agent-architecture-audit, agent-eval, agent-harness-construction, agent-introspection-debugging, intent-driven-development, mobile-app-ui-design, recursive-decision-ledger), 26 incompatible.
Reason distribution: 12 `~/.claude` marker, 7 ambiguous plain-scalar description, 2 `.claude/` marker, 1 PostToolUse marker, 4 non-single-file directories.

## Projection and guards (T2, T3)
- plan() projects declared skills only, json-quotes the description, drops non-allowed front-matter keys (named in the Action note), rejects angle bracket / over-length / name mismatch with a REJECTED line, exit 0.
- Stale guard: inventory sha256 vs SKILL.md on disk, rejects only that skill.
- Gates V-HI-SKILLS-DECLARATION / VALID / FAILCLOSED / UPDATE all OK; full tools/test_host_installer.py exits 0 (12 gates incl. V-HI-REGISTRY).

## Decisions
- quick_validate.py reads with cp1252 on this Windows host and crashes on non-ASCII bodies; `python -I` ignores PYTHONUTF8, so the gate runs it with `-X utf8`. The projection was not at fault.
- V-HI-TRACER widened from "exactly one skill" to "the declared set, nothing else" (the full projection supersedes the tracer).
- Overwriting an already-projected home is 02-04's job (manifest); the update arm compares fresh-home projections. Installer reports SKIPPED for a differing existing file until then.
- tools/test_install_population.py: exit 1 (8/9, V-INSTALL-DIGEST-TRUTH CRLF) before and after; unchanged, pre-existing, out of scope.
- tools/e2e_clean_install.py not run: it runs the Claude half against a sandbox HOME and writes vault/audits, which conflicts with the plan constraints.
- Zero real codex execs.
