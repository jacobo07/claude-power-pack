# Requirements: HOST-INTEROP (27-point done contract, Owner prompt 2026-11-22)

Each requirement is PROVEN only with observed evidence in a phase EVIDENCE.md. Unprovable on this host = UNVERIFIED
with the concrete reason, never silently dropped. Final verdict may be COMPLETE FOR AUTONOMOUS SCOPE; never a false
COMPLETE AND PROVEN.

- R1 CPP usable from Codex without the `claude` executable.
- R2 Claude Code keeps its existing capabilities without depending on Codex.
- R3 The institutional core has one identifiable canonical authority.
- R4 Adapters share capabilities without unnecessary duplication.
- R5 Compatibility contracts are recorded and verified.
- R6 Compatible skills and agents are really discovered and executed.
- R7 Hooks obey each host's real constraints.
- R8 CCR works in Codex on every surface that earned certification.
- R9 Incompatible surfaces are documented, with no false guarantees.
- R10 CCR keeps one canonical policy authority.
- R11 Context optimizations preserve critical information.
- R12 Deferred data is recoverable (page faults work).
- R13 OFF, SHADOW and ENFORCE meet their contracts.
- R14 Benchmark results are backed by measurements.
- R15 Releases can be updated and rolled back.
- R16 Automatic sync is validated within its supported scopes.
- R17 Institutional information is shared without corruption or duplication.
- R18 Verifiers detect real failures (mutants go RED).
- R19 Production Reality Gate runs on the critical flows.
- R20 Owner security and control are preserved (no auth.json, no push, no credential change).
- R21 Claude Code regressions ruled out on the surfaces actually tested.
- R22 Changes are auditable micro-commits.
- R23 Knowledge Vault holds evidence of the relevant incidents.
- R24 UKDL holds the justified universal patterns.
- R25 Constitutive Baseline Ratchet is wired into the future completion process.
- R26 A fresh agent can operate and continue from persistent docs and state.
- R27 Product Delta and Intelligence Delta are demonstrated.
- R28 (Owner D1 Q2) Autonomous, gated, per-host-version CCR re-certification: when an installed host version (Claude Code, and per-host COMPAT for Codex) is not in COMPAT, the CCR gates (policy.test.ts, test_ccr_compat_observe.py, release gates) run against it in SHADOW; all green releases the COMPAT bump automatically via tools/ccr_release.py with rollback and a receipt; any red stays SHADOW and is surfaced. A version is never added to COMPAT without its gates green. First instance: certify Claude Code 2.1.330.
