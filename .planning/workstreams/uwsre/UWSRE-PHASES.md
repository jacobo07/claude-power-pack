# UWSRE: universal web security, inherited by construction (Owner go 2026-12-06)

## Phase 1: Reality completion and the anchor gates green
Read agent-governance, deployment, done_gate, secret_firewall and the gsd_x family-injection path (modules/gsd_x/cli.py, hooks/gsd_x_tier.js); classify each owner (absent, disconnected, advisory, enforcing, verified). Run the anchor gates (test_family_baselines, test_baseline_generations, test_tower_inheritance, test_security_scan, test_hook_boundary) and record their real output. Write the capability map to .planning/workstreams/uwsre/REALITY.md.

## Phase 2: Ownership ADR and the failing done-gate skeleton
One ADR (ULTRA-PLAN depth, audited by oneshot-architect-auditor): who owns the security profile, how evidence binds to the tree, which states exist (PASS FAIL BLOCKED UNKNOWN INCONCLUSIVE UNSUPPORTED NOT_APPLICABLE STALE AUTHORIZATION_REQUIRED). Build tools/test_uwsre.py with vulnerable and safe synthetic fixtures; it must FAIL on the current tree before any implementation (exit 1), contract 0 / 10 / 1.

## Phase 3: Evidence-based security capability profiles
Composable profiles (static, forms, auth, multi_tenant, uploads, integrations, agentic, long_lived_confidential, non_web) derived from repo evidence (manifests, dependencies, routes, auth/DB/upload/LLM SDK usage, deploy config), recomputed when capabilities change, never only from the first prompt. Negative controls: a non-web repo gets no web controls; an empty dir that becomes a site is reclassified.

## Phase 4: Security baseline entries through the existing Tower ratchet
Assimilate OWASP ASVS (current version, verified), Top Ten, API, Cheat Sheets, GenAI, NIST SSDF, CISA Secure by Design and CWE as data with id, version, provenance, applicability, verification and supersession. Promote per profile through the existing family-baseline ratchet (no parallel registry). Static sites stay light; sensitive profiles inherit more.

## Phase 5: Automatic activation and the hook-to-host boundary
The security block reaches the construction agent through the existing family-injection path for ordinary prompts that never mention security, for delegated subagents and after a context rotation. Prove each boundary separately: registered, executed, decision received by the host, operation actually prevented. Anything under ~/.claude settings is prepared as one Owner command, never written silently.

## Phase 6: Verification wired into done-gates with tree-bound evidence
security_scan (semgrep + osv-scanner) runs from the done-gate per profile and per changed surface; evidence binds to source tree hash, dependency state and policy version; stale evidence is invalidated; a critical finding cannot be averaged away; an agent-written PASS string satisfies nothing. Vulnerable fixtures fail for the actual defect, corrected fixtures pass, faithful mutants are rejected.

## Phase 7: Post-quantum readiness and cryptographic agility
CycloneDX CBOM from dependencies and code; a TLS probe that reports the negotiated key-exchange group (X25519MLKEM768 or classical) against Owner domains only; verified-hybrid vs classical vs unknown kept distinct, never "quantum-safe" from config; crypto-agility pattern (algorithm and key ids, rotation, downgrade and algorithm-confusion prevention, interruption-safe migration) inherited only by long_lived_confidential.

## Phase 8: Agentic profile and economic-abuse controls
Extend agent-governance (no second authority): untrusted content never grants authority, model arguments never define identity or resource authorization, tool-level permission boundaries, egress, approval for sensitive actions; rate, concurrency, retry and model-spend budgets against denial-of-wallet.

## Phase 9: Fresh-agent inheritance, replay, overhead and final falsification
A fresh agent with no access to this mission builds "una web para un restaurante" and a client-portal fixture from an empty dir and inherits the right baseline (lab on GEX44; installed-runtime proof is a Windows-lane row). Historical replay X vs X-prime, measured hook/latency overhead, independent adversarial review, UKDL Hard Rules / Process Rules / Traps, vault incidents, meta-analysis, two-layer handoff (Owner summary in Spanish).
