# UAEF launch findings (launching pane, 2026-12-10)

All fixed and committed on `feature/knowledge-acquisition` (main tree), NOT on `uaef/v1`. Merge those commits when needed; do not re-fix.

| Commit | Defect | Generalised class |
|---|---|---|
| `014283a9e` | `mission_remedies.preflight` read only `<cwd>/.mcp.json`; ancestor `~/.claude/.mcp.json` declared `github`, so epoch 1 parked on "New MCP server found" while the host reported `working` | green-but-dead launch: an unanswerable host dialog is invisible to liveness |
| `a68836237` | `context-watchdog` ran the interactive `/kclear` -> `/clear` rollover on an unacknowledged Ralph worker (`owner: null`, no marker); epoch 2 ended its first turn typing `/clear` | identity gap between launch and acknowledgement |
| `7d1603178` | `envelope --autocompact` kept a 175k wall derived under the 250k policy line; fresh workers start at ~90k tokens (measured first call 90,091), so every epoch was born near its wall | wall below the fresh-session floor = guaranteed thrash / `no_progress` |
| `20ff285e4` (uaef/v1) | the arm-time milestone scaffolder read a numbered list in the plan body as phases 10-12 | packet parser over-matches prose |

## For W2 / W7 / W8
1. Capture all four as UKDL entries (HR / PR / Trap as fits) and as certification cases in W7.
2. Add a guard: refuse (or re-derive) a rotation wall below measured fresh-session footprint x 1.5.
3. Liveness should distinguish "host says working" from "worker made a tool call since launch" (green-but-dead).
4. The arm used policy `BASIC / GSD_RESUME` -> Sonnet 5.5, 250k; the envelope now holds 600k / 420k / worker MCP none.

Separate Owner-facing item (do NOT act on it): `~/.claude/.mcp.json` holds a plaintext GitHub PAT. It is not in any git repo. Rotation is the Owner's decision (HR-SECRET-003).
