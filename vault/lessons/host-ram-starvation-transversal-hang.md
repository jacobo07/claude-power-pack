# Host RAM starvation is the transversal hang

Sealed 2026-09-14. Cross-repo scope. Supersedes the working assumption that the
"cuelgue en todos mis repos" is a property of the Bash/MSYS2 bridge.

## The measurement that reframed it

Taken while the session was hung, before touching any call syntax:

| quantity | value |
|---|---|
| free physical memory | **870 MB of 32.061 MB (2,7 %)** |
| live `claude.exe` | **39** |
| live `kclaude` panes | **27** |
| oldest non-returning tool call | `pid 47712`, PowerShell tool, **58 min**, never returned |
| foreign long-runner | `pid 32096`, `build-apk6.ps1` (Orca X), 37 min |

A tool call alive for 58 minutes with no result IS the dead screen. It is not a
transport bug; it is a process that cannot get scheduled.

## Causal chain

1. N panes hold N V8 heaps; free RAM falls under ~1 GB.
2. Every child spawn (`bash.exe`, hook `node`, `powershell`) waits on paging.
3. Hooks blow their budget and **fail OPEN and SILENT** — the child is killed,
   its stdout never reaches `mergeOutputs`, and the chain reports what a clean
   pass reports.
4. The hooks that fail open are `closer-guard.js` and
   `windows-bash-bridge-guard.js`: **starvation switches off the two anti-hang
   guards**.
5. The turn closes with no assistant text. Only ESC recovers.

This is why adding more Bash-syntax rules never fixed it. The per-session caps in
`CLAUDE.md` (≤4 reads, ≤2 Bash, Agent solo) are all *per session*; 27 panes each
obeying them concurrently is 27× legal load on one starved host. No per-session
cap can see the global resource.

## Corollary for the "Waiting..." prohibition

The prohibition is **already implemented and already correct** —
`closer-guard.js`, class `PASSIVE_WAIT`, first entry in `CHAIN_MAP['Stop-chain']`.
It was not failing as a rule. It was being *disabled* by the starvation it was
supposed to report on. Fixing RAM restores the guard. Do not re-implement it.

## The defence that was inert-but-green

`ClaudeRAM-WSTrim` ran every 5 min and logged, on every pass for weeks:

```
TRIM ok=0 skipFG=0 before=19498.6MB after=0MB freed=19498.6MB free=0.61->0.63 GB
```

`ok=0` means nothing was trimmed. `freed=19498.6MB` is `before - after` where
`after` only accumulates inside `if ($ok)` — so the failure path produced the
most impressive number the log could print, while free RAM went *down*.

Two independent defects:

- **Arithmetic that manufactures success.** `$tb += $_.WorkingSet64` ran before
  the P/Invoke. An empty `catch{}` hid the real cause.
- **Split-brain with no file at all.** `working-set-trim.ps1` on disk emits
  `TRIM trimmed=… skipped_fg=…`; the live log says `ok=… skipFG=…`. The running
  code was an **`-EncodedCommand` embedded in the scheduled task**: no file, no
  grep, no diff, no review. `Get-ScheduledTask | ? Actions -match
  'working-set-trim'` returned NOTHING while it ran every 5 minutes.

## Replacement

`tools/ram_trimmer.ps1`. Invariants: `before`/`after` move only on a call that
returned true; `candidates == ok + handle_err + api_err`; no empty catch, the
first real Win32/exception reason reaches the log; `ok=0` with candidates>0 logs
FAIL and exits 1 so `LastTaskResult` becomes a signal; a JSON sidecar is written
to `~/.claude/state/ram-trimmer.json`.

Measured on the first real run: `ok=76 cand=76 handle_err=0 api_err=0`,
**14,5 GB freed, 0,87 → 5,41 GB**. Second run `ok=67 cand=67`, counters reconcile.

Note the API works **7/7 interactively** as the same non-elevated user, so the
task's `ok=0` is a property of its execution context, not of the code. The new
script does not guess which: it logs `first_reason` so the next scheduled run
answers the question instead of swallowing it.

## Owner-side step (HR-001)

The PP-internal half is shipped. Re-pointing the global scheduled task is the
Owner's registration step:

```powershell
$a = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument (
  '//B //Nologo "C:\Users\User\.claude\skills\claude-power-pack\tools\hidden_launch.vbs" ' +
  'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ' +
  '"C:\Users\User\.claude\skills\claude-power-pack\tools\ram_trimmer.ps1"')
Set-ScheduledTask -TaskName 'ClaudeRAM-WSTrim' -Action $a
```

Then read `~/.claude/logs/ram-trimmer.log`: the next line will say `TRIM ok=N` or
`FAIL … first_reason="…"`. Either is informative. The old line could be neither.

## Rules this seals

1. **Measure the host before the call.** Any hang, internal-error sentinel, hook
   timeout or blank turn: free RAM / process counts FIRST. Under ~2 GB free, do
   not retry, do not switch tool, do not change syntax — free memory.
2. **A success counter may only move the books after the call returned true.**
   Accumulating the magnitude before attempting the operation turns every
   failure into an achievement. Demand `candidates == ok + errors`.
3. **No empty `catch{}` inside a defence mechanism.** Classify and surface the
   reason, and make a zero-effect run exit non-zero.
4. **Never leave live code only inside an `-EncodedCommand`.** No file means no
   audit can ever see it. A scheduled task points at a versioned script.
5. **When a verdict contradicts the evidence printed beside it, the instrument
   is wrong, not the world.**
6. **A long-running command owes a deliverable on disk and a wall-clock bound.**
   Rule (J) bound `Agent` and rule (I) bound `run_in_background` verification;
   nothing bound a plain background shell scan. One hung with a 0-byte output
   file and no notification, which is exactly the dead screen. Background work
   writes incrementally with `AutoFlush`, stops at a declared deadline, and
   reports `PARTIAL` rather than running forever — and the main thread does real
   work meanwhile, never parks.

## Correction, same session — and it is the same lesson one layer up

Having found all of the above, I then declared a background scan dead, on this
instrument:

```powershell
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
  Where-Object { $_.CommandLine -like '*reclaim_scan*' }
```

It returned nothing, and I read that as death. **That search could only ever
return nothing.** The harness launches a background shell as

```
powershell.exe -NoProfile -NonInteractive -Command
  "$__claudeCodeScript = $env:CLAUDE_CODE_SHELL_LAUNCHER_SCRIPT; ...
   Invoke-Expression -Command $__claudeCodeScript"
```

— the script body travels in an **environment variable**, never on the command
line. Grepping command lines for a script name cannot see a Claude-spawned
shell. The process was alive and working the whole time; the second invocation
then failed with `file in use`, which was the real evidence and the only reason
the mistake surfaced.

Three things follow, and the first is the one with teeth:

1. **The correct signature is `*__claudeCodeScript*`**, plus `age` and CPU time.
   Use that to enumerate harness-spawned shells; never the script's own name.
2. **Prove the absence-instrument can find a positive before trusting a zero.**
   Running the same filter against a shell known to be alive would have cost one
   command and shown the filter matching nothing.
3. **An incremental on-disk deliverable is also a liveness probe.** `Get-Item
   $tsv | LastWriteTime` said "modified 3 s ago" — one cheap read that settles
   alive-vs-dead without touching the process table at all. Design for that: the
   file that saves your data also answers the question you would otherwise guess.

Two background tasks in this session did produce nothing (`br3371nj9`: 0 bytes;
`bgn7qpamj`: 22 bytes, exactly `[exited with code 0]` with no content). Those
remain **unattributed** — with the process-table instrument now known to be
blind, the earlier claim that they "died silently" is not supported by anything
measured, and is withdrawn rather than restated.

## Separate finding: a runaway, not a starved, tool call

`pid 47712`: age **5661 s (94 min)**, **1685 s of user CPU**, 325 MB working set,
still holding a `$__claudeCodeScript` shell from an earlier turn. That is ~30 %
of a core burned continuously, not a process waiting on memory. Starvation and
runaway present identically from the outside (a call that never returns), and
they need opposite responses: free RAM vs. kill the process. **CPU time is the
discriminator** — read `UserModeTime` before deciding which failure you have.
