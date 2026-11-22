---
phase: 01-spec-and-host-contract-probe-p0
plan: 05
status: complete
requirements: [R5, R9]
task_commits: [fa698ad1, 2106a503]
plan_head_before: c1919a17b105ce4bf96bf16ab60eb3d5fb4e4a83
---

# 01-05 Summary: Codex contract table

`01-CODEX-CONTRACTS.md` holds 23 contract rows: 18 PROVEN, 5 UNKNOWN. Gate `python tools/test_host_interop_artifacts.py --only V-HIA-DOCS,V-HIA-CONTRACTS` exits 0 (V-HIA-CONTRACTS: 14 mutants rejected, 50 probe ids and 61 doc ids resolved).

- UNKNOWN: HOOKS-TRUST and TRUST (settle P4; MOCK-HOOK-PROJECT-TRUST INCONCLUSIVE, hooks needed `--dangerously-bypass-hook-trust`); NOHOST-ATTACH, NOHOST-PIXELGC, NOHOST-SECTIONS (OFF-no-host-API, each cites HIP-HELP-TREE, HIP-APPSERVER-SCHEMA, HIP-FEATURES, HIP-BINARY-LITERALS).
- Proven negatives: HOOK-POSTTOOLUSE-REPLACE (no replace field for non-MCP tools; additionalContext AUGMENTS, decision block BLOCKS; decisive row MOCK-HOOK-POSTTOOLUSE) and SKILL-FORMAT (unquoted ": " in a skill description fails Codex's shipped validator, quoting fixes it; HIP-SKILL-VALIDATE).
- State-question-only PROVEN on OBSERVED rows: SKILLS-DIR, PLUGIN, ROLLOUT-TOKENS, CLAUDE-CCR-MODE (CCR SHADOW on Claude Code 2.1.330, 86 starts).
- Architecture targets: Instruction linking, Lean skill listing, Context page faults = certify-candidate; Tool output projection = SHADOW (replace impossible); Token accounting = SHADOW; Attachment projection / Pixel GC / sections = OFF; Subagent optimization = measure.
- Conflicts: C-4, C-6 (install target only), C-7 settled; C-1, C-2 (P3), C-3 (P4), C-5 (01-06) open.
- Judgment call: SUBAGENTS is PROVEN as a surface question only (typed `agents` key plus subagent tools in the request); target measure, settles P4; P6.

Deviation: `--only` accepts a comma-separated list (the plan's own verify command passes `A,B`).
