# Physical Execution Fabric -- Master Plan (PF), 2026-10-27

Status: PROPOSED, awaiting Owner approval. Nothing was killed, reloaded, disabled or capped.
Mode: /cpp-gsd-long after approval. Reality Delta below was read-only (scratchpad `pf0_census.ps1`).

## 1. Reality Delta (measured 2026-10-27 ~13:55 local, laptop)

HOST
- RAM 32,061 MB total, 1,030 MB free. Commit limit 62,047 MB, 10,506 MB commit-free. Pagefile 30 GB allocated, 1,575 MB in use, peak 5,157 MB.
- Paging counters (Pages/sec, Page Faults/sec) were NOT captured: the Get-Counter lines printed nothing. UNKNOWN.
- Mission launcher floor is 3,000 MB free (memory: REFUSE_LOW_MEMORY). At 1,030 MB the programme itself cannot be launched until RAM is freed.

CLAUDE (11 claude.exe + 1 daemon + 1 chrome-native-host, 12 rows)
- Working set sums to 4,251 MB. Private bytes sum to 9,681 MB. The earlier "4.7 GB" figure was working set.
- ClaudeRAM-WSTrim runs every 5 min, so working set is trimmed on purpose and swings (PID 43368: 1,201 MB at 13:30, 765 MB at 13:55). Working set is NOT a valid metric here. Private bytes (commit) is the upper bound; true resident is between the two. UNKNOWN until PF-1 measures it.
- Largest: 43368 (1,679 MB private, 3.3 h, no session id on the command line), 27108 (1,548 MB private, 141.8 h, `--resume 7da364c7`, transcript last written 58.8 h ago).
- Only 4 of 11 panes expose a session id on the command line. Mapping the other 7 to a session/Goal needs the transcript+pane_map join (PF-2).
- Every claude.exe parent is `powershell.exe`, none is a kclaude wrapper (cmd/bat). process_governor treats only ps1/bat/cmd wrapper kinds as wakeable (`WAKEABLE_KINDS`). Whether these panes count as wakeable is UNVERIFIED.

CURSOR (v3.20.17, 37 processes, ~6.7 GB working set)
- renderer x4 = 2,558 MB; node.mojom.NodeService utility x23 = 3,449 MB; main x6 = 568 MB; gpu 69; network 22; audio 10.
- The 23 NodeService utilities have IDENTICAL command lines (only 3 flag variants). Command line cannot classify them. Process-tree facts do: PID 23068 (110 MB) is the pty host (8 cmd+conhost children, its subtree contains every claude.exe, 5,955 MB). Five others each have one Cursor.exe child. Classified by role so far: 1 of 23 (pty host) with evidence; the rest UNKNOWN. Unknown utility share ~ 97% of 3,339 MB.
- 14 extension directories installed. Active set UNKNOWN (no safe programmatic surface found yet).
- A `CodeSetup-stable-3.26.13.exe` (2 MB) is a child of Cursor: an update installer is pending. Not acted on.

NOT GOVERNED, LARGEST SINGLE CONSUMER
- brave.exe: 38 processes, 8,379 MB. Not Claude, not Cursor, and larger than either. Owner's browser; outside the programme's authority.

MCP / DAEMON REPLICATION (node.exe: 31 procs, 1,350 MB)
- notion-mcp-server: 4 instances (bun x + node, ~80 MB each, ~300 MB) while the notion MCP reports CONNECTION_CLOSED in this session.
- claude-mem mcp-server x2 (~116 MB), lazarus-index-aggregator.js x2 (~121 MB), gsd-statusline.js x4 (~116 MB), github-mcp-server x3, npx @21st-dev/magic x2 (also CONNECTION_CLOSED), playwright MCP x1 (43 MB), corepack/next dev servers.
- This is per-session replication, not per-window.

PRIOR ART (Host Resource Kernel does not exist under that name; its parts do)
- modules/cognitive_os/process_governor.py (decide/plan, never-hibernate invariants), hibernation.py (CO-07 store-then-destroy), hibernate_runner.py (archive -> wake flag -> kill), rehydration.py (RECOVERED/PARTIAL/FAILED verdict), scheduler.py (CO-08 hot sessions), tools/run_hibernation.py, tools/hibernate_one.py, bin/kclaude.ps1 park-and-resume.
- Scheduled task PP-Hibernation runs hibernation_daemon.ps1 every 5 min in `-Mode dry`. Its log has 15,286 lines; the last 300 ticks all read `0/0 hibernated, ~0MB reclaimed`. It has never acted. Whether 0/0 means "no candidate" or "scanner sees no panes" is UNKNOWN and is the first PF-0 diagnostic.
- ClaudeRAM-WSTrim (every 5 min) and ClaudeRAM-CursorWeeklyRestart (last run 25/10 04:00) exist. Memory note `feedback_ram_trimmer_reported_phantom_success` already records a trimmer reporting freed RAM that was not freed.
- CCR (the Context Rent mod) reduces startup context tokens, not process memory (mod API has tool.call result rewrite and session.compact; no heap, GC or self-exit API).
- Unverified claim, to be tested in PF-6/PF-8: that compact or tool-result rewriting lowers process RSS. The 12/10 note says /compact does not, measured on GEX44 only.

DURABILITY
- Proven: /clear -> /kresume successor with capsule (interactive canary 25/10). Archive+verify exists (hibernation.py, rehydration.py).
- Not proven: a LIVE pane rotated by the governor with Goal continuity, a wake through a powershell-parented pane, and settle of lease spend across the rotation.

## 2. Owner of the work
Extend modules/cognitive_os (process_governor + hibernation + hibernate_runner + rehydration + scheduler). "Physical Execution Fabric" is the programme name only. No new governor, no new agent, no ULTRA-PLAN needed (no ownership conflict found).

## 3. Workstreams

| Class | PF | Work | Mode |
|---|---|---|---|
| MANDATORY | PF-0 | Why PP-Hibernation reads 0/0 (scanner vs candidates), wakeable-kind of the 11 panes | EXECUTION |
| MANDATORY | PF-1 | Physical PMU: private bytes + WS + tree + owner, every 5 min plus boundary events, appended to a CAS-less jsonl; controller RAM tracked | EXECUTION |
| MANDATORY | PF-2 | Claude census v2: pid -> sid -> pane -> Goal -> last turn -> action class | EXECUTION |
| MANDATORY | PF-3 | Cursor classifier from process tree (pty host, ext host, watcher, LSP) | EXECUTION |
| MANDATORY | PF-5 | GB-minute rent, unknown-RAM ratio, goal-to-process ratio | EXECUTION |
| HIGH ROI | PF-11 | MCP/daemon replication audit; recommend dropping failing notion + 21st-dev MCPs (~300+ MB) | EXECUTION, config change = Owner |
| HIGH ROI | PF-6 | Tool-result virtualization: matched-workload benchmark in `claude -p` with a throwaway mod | PLAN |
| HIGH ROI | PF-8 | One safe Claude rotation canary on a cold pane (candidate 27108) | PLAN |
| HIGH ROI | PF-12 | One Cursor Reload Window benchmark on an isolated workspace | PLAN |
| CONDITIONAL | PF-7, 9, 10, 13-16, 18, 19, 21-23, 25-27 | Only if PF-1/2/3 show them in the Pareto | per result |
| DEFERRED | PF-17, 20, 24 | IPC PMU, extension bisect, mixed canary | -- |
| REJECTED | heap snapshots, estate-wide auto-rotate, universal RSS threshold, governor agent, OS swap as suspension | -- | -- |

## 4. Canary order
C0 census -> C1 PMU -> C2 tool-result benchmark -> C3 compact vs RSS -> C4 one safe rotation -> C5 certify successor -> C6 overlap peak + reclaim -> R0-R3 Cursor classifier/graph/baseline/reload -> H0-H3 host state + reclaim planner dry run. No live hibernation (`-Mode live`) before C4-C6 pass and the Owner approves.

## 5. Rollback
Every step is additive (new jsonl, new reports). Rotation keeps the predecessor until the successor is certified (hibernate_runner already rolls back the flag if the kill fails). PP-Hibernation stays `dry` until the Owner flips it. No config, extension or workspace change without a recorded revert.

## 6. Budgets (tokens, tranche A = PF-0..PF-6)
Semantic lower bound 0.5M | lower 0.8M | P50 2.0M | P80 3.5M | P95 6M | hard authority 8M (proposed new goal `phys-fabric`, own ledger). Deterministic fraction ~85%. Model boundaries ~25. Confidence in these numbers: low-medium (no prior run of this shape). Tranche B (PF-8, PF-12) is sized after tranche A.
Physical: PMU controller target < 30 MB and < 0.5% CPU, measured. Rotation overlap = predecessor + successor (about 1.5-2.2 GB for the 27108 candidate by private bytes). Reload benchmark touches one isolated Cursor workspace, not the production windows.

## 7. Expected result (not a promise)
- Immediate, config-level: the failing MCP replicas (~300-500 MB) and, if rotation proves out, 0.5-1.5 GB per cold pane by private bytes.
- Payback unmeasurable until PF-1 exists. No savings figure is claimed here.

## 8. Owner authority needed
1. Capital: new goal `phys-fabric`, 8M, tranche A only.
2. Free RAM above the 3,000 MB launcher floor before the mission can start. Brave (8.4 GB) is the largest lever and is yours; I will not touch it.
3. Later, separately: disabling failing MCPs in config, flipping PP-Hibernation to live, any Cursor window reload with unresolved state.

## 9. Hashes
Plan sha256: recorded in the inline reply (a file cannot contain its own hash). Packets/receipts: none yet.
