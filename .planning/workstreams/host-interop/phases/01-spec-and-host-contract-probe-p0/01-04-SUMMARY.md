---
phase: 01-spec-and-host-contract-probe-p0
plan: 04
status: complete
requirements: [R5, R9]
commits: [31c0742b, b80812f0, 857baab9, 7c54d1aa]
---

# 01-04 Summary: loopback mock-provider probe

`codex exec` (0.153.4) ran only against a loopback mock Responses-API server. Zero account spend, no write to the real `~/.codex`, the mission `codex-run-ledger.jsonl` untouched. 20 of 20 mock-ledger rows used (every row `provider: mock-loopback`, `counts_against_cap: false`).

Gates (all exit 0): V-MOCK-LOOPBACK, V-MOCK-SSE, V-MOCK-TRACER (Task 1), V-MOCK-ROWS, V-MOCK-REPORT, V-MOCK-CLASSIFY.

## Verdicts (request-plane, each with a control)

| Row | Verdict | Finding |
|---|---|---|
| MOCK-AGENTS-ROOT / MOCK-TRAFFIC | PROVEN | Root AGENTS.md reaches the request, AGENTS.txt does not. Closed-port arm saw 0 requests (codex hangs on refused connection; kill at 30 s). |
| MOCK-AGENTS-ORDER | PROVEN | global, repo root, nested AGENTS.md all load, in that order. CLAUDE.md not read by default. |
| MOCK-AGENTS-OVERRIDE | PROVEN | AGENTS.override.md in CODEX_HOME REPLACES the global file. |
| MOCK-AGENTS-BUDGET | PROVEN | project_doc_max_bytes truncates: head kept, tail dropped. |
| MOCK-AGENTS-FALLBACK(+NEG) | PROVEN | CLAUDE.md read only with project_doc_fallback_filenames. |
| MOCK-SKILLS-DIRS | OBSERVED | Listed: $CODEX_HOME/skills, repo .codex/skills, repo .agents/skills. ~/.agents/skills NOT listed under a USERPROFILE/HOME override (cannot tell "not scanned" from "override ineffective on Windows"). Feeds C-6. |
| MOCK-SKILL-MALFORMED | PROVEN | Skill without front matter skipped; sibling listed. |
| MOCK-SKILL-DISCLOSURE | PROVEN | Only name and description reach the request, never the body. |
| MOCK-TOOLS-LIST | OBSERVED | 14 tools incl. spawn_agent, wait_agent, resume_agent, close_agent, multi_agent_v1. |
| MOCK-HOOKS-EVENTS | PROVEN | Fired: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop, SessionEnd. Silent under misspelled key (negative). Configured, not fired in the exec: Interrupt, PermissionRequest, PostCompact, PreCompact, SubagentStart, SubagentStop. |
| MOCK-HOOK-POSTTOOLUSE | PROVEN | No replace field exists for non-MCP tools (updatedMCPToolOutput unsupported). additionalContext => AUGMENTED (extra developer message beside the original output). decision:block => BLOCKED. Control: executing no-hook arm. |
| MOCK-HOOK-PROJECT-TRUST | INCONCLUSIVE | P-T/P-U not re-run after hooks were made to fire; ledger cap reached. Residual for Phase 4 (real provider run). |

## Findings that matter downstream

- Architecture row "Tool output projection": Codex PostToolUse cannot REPLACE shell output; only augment or block. Output shrinking on Codex needs another mechanism.
- Hook runs needed `--dangerously-bypass-hook-trust` (warned twice); user-layer hooks and trust gating interact; P-U vs P-T unresolved.
- Sandbox: `exec_command` executes under `-s workspace-write` + `windows.sandbox="unelevated"` in the final runs; earlier runs were rejected "blocked by policy" and that did not reproduce (cause not isolated). Treat as an environment-sensitive observation.
- Hook stdin key names (PostToolUse): cwd, hook_event_name, model, permission_mode, session_id, tool_input, tool_name, tool_response, tool_use_id, transcript_path, turn_id.
- Deviations: upstream SSE test files not downloaded (event shapes confirmed live instead). Single-arm PROVEN rows allowed only with an in-request control.
