# Phase 1 Plan 05: Codex contract table

Hosts: codex-cli 0.153.4 (01-01 HIP-VERSION); Claude Code 2.1.330 (01-02 CCR-HOST-VERSION).
Date: 2026-11-22
Gate: `python tools/test_host_interop_artifacts.py --only V-HIA-DOCS,V-HIA-CONTRACTS`

## Vocabulary

- Probe rows (HIP-*, MOCK-*, CCR-*) use PROVEN, REFUTED, INCONCLUSIVE, OBSERVED and BLOCKED.
- Contract rows use PROVEN or UNKNOWN only. A proven negative is a PROVEN row whose answer starts with "No:", backed by a decisive probe row.
- The FIRST id in the probe-evidence cell is the decisive row. A PROVEN row needs it to be PROVEN or REFUTED. An OBSERVED decisive row is accepted only for a state question (which roots, keys, mode), never for a behaviour question.
- A doc id never makes a row PROVEN. Evidence grade of 01-DOCS.md is DOC.
- Where a contract was decided only in the mock plane, the answer says "request-plane (mock provider)" and settles in names P4 for real-provider confirmation.
- Settles in: P2 to P7, P1 (01-06), or OFF-no-host-API. Several values are separated by a semicolon.

## Host: Codex

| id | question | answer | verdict | probe evidence | doc evidence | settles in | architecture row |
|---|---|---|---|---|---|---|---|
| MCP-CONFIG | Does a [mcp_servers.<name>] table in config.toml register an MCP server that `codex mcp list` shows, and what does `codex mcp add` write? | Yes: HIP-MCP-CONFIG (PROVEN) shows the sandbox home whose config.toml declares the table [mcp_servers.hipprobe] lists that server as enabled, while the empty-home arm and the misspelled-table arm do not. HIP-MCP-ADD-SHAPE (PROVEN) shows `codex mcp add hipadd -- <command> <args>` writes the table header [mcp_servers.hipadd] with the keys command and args, and `mcp remove` leaves nothing behind. HIP-CONFIG-OVERRIDE (PROVEN) shows a -c mcp_servers.<name>.command override reaches the same config. Registration only: no MCP tool call was made (the probe command does not exist and the Auth column reads Unsupported). | PROVEN | HIP-MCP-CONFIG, HIP-CONFIG-OVERRIDE, HIP-MCP-ADD-SHAPE | DOC-MCP-1, DOC-MCP-2 | P3 | Context page faults |
