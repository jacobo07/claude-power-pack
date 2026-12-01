# ASCENSION: technical bottlenecks, measured (2026-12-01 ~13:30Z, pane b3dccdb2)

Question (Owner): "¿hay cuellos de botella técnicos que no permitan avanzar más rápido con más funciones en menos tiempo?
investiga profundamente absolutamente todos".

Every number below names its source. All are read-only measurements on GEX44. Scripts: scratchpad bn1-bn8.sh.

## Output: what actually lands (factory/ledger.py progress, hourly samples in ~/agora/factory/ledger.log)

| lane | fns now | 7 days ago | gain in 7 days | tokens in 7 days (ascension ledger) |
|---|---|---|---|---|
| MKW | 19,212 / 26,318 | 9,481 | +9,731 (+9,346 in ONE hourly sample ~05:45Z today; cause not yet verified) | 398M |
| MKWLIB | 8,364 / 26,318 | 7,400 | +964 | 751M |
| WSR | 11,355 / 34,148 | 11,219 | +136 | 592M |
| WIIPARTY | 2,840 / 7,404 | 2,664 | +176 | 531M |

KSR (1,193M in 7 days, the biggest spender), TENNIS (771M), FIFA (521M) and FIFATC (417M) are not in this ledger.
KSR's output is certification, which does not land in WSR without the KWB bridge (8,244 certified functions missing there;
4,399 of them are asm-backed).

## B1. Daily cap (DAY_CAP 1.2B): the biggest brake on time
- autopilot.log, 72 h: 831 "budget wait ... waits for the next UTC day" and 480 "continuation ... waits".
- Lane ticks spent waiting (x 5 min): 11-27: 24-102 per lane; 11-28: 106-126 per lane (9-10.5 h each, all 8 lanes);
  11-29: 36-79 per lane. The first wait each day came at 06:50Z (11-27), 13:25Z (11-28) and 14:09Z (11-29).
- Reservation inflates it: arm_reserve booked 2,524.9M in 72 h, and reserve_release returned 616.3M. A generation reserves
  its whole authority (e.g. KSR S834K: authority 8.5M, spend 4.1M). Days closed at 989M, 984M and 1,118M booked yet waited,
  because the next reservation did not fit.
- With TOTAL_CAP raised to 16.3B (7.9B headroom), DAY_CAP 1.2B means at least 6.6 days to use it.

## B2. The deterministic factory is stalled (zero token cost, the cheapest source of functions)
- ledger.log: +0 in the last hour for all four lanes; perm_stage.log: "0 picks" on every tick today.
- WSR: link broken since 11-26 (63 "BASE build failed ... Linker Error" in 72 h). Its tick also overruns the 10-minute cron:
  241 "previous tick still running, skipped". The fix is with KWB (D2).
- WIIPARTY: 292 "gate failed before at this lane HEAD"; 142 "gated ... kept; no re-gate until a window". The window rule
  (Owner 2026-11-21 "No rebuild without window", lane.py window_ok) re-gates only when the autopilot lane is not RUNNING
  or its mission is held. A lane that is always RUNNING never opens a window, so the factory never applies it.
- MKW / MKWLIB: 335 + 385 "runs already applied, nothing to do"; 101 "0 functions to carve". No new runs feed it.
- 21 "OSError: No space left on device" in 72 h crash factory ticks (lane.py save_lane_state).

## B3. CPU and link time (GEX44: 20 cores, 62 GB)
- Load ~80. /proc/pressure/cpu "some" avg300 = 76%: something waits for CPU three quarters of the time.
- Not all Ascension: capy-rebuild-avos-c2 381% CPU, dws-exec 104%, udie 45%, uwre-stage 36%, orca vitest (sampled by cwd).
- A full link (mwldeppc under wibo, one thread) of a running job had taken 374-1,237 s when sampled; 12 ran at once
  (8 of them WIIPARTY S723W scratch links). Each gate is one full link plus a sha1.
- The fastest route seen, MKW S827M route F2 (whole units), kept 90 units at a mean of 135 s each: link-bound.
- The autopilot test suite took >25 min under this load (the 16.3B deploy is waiting on it).

## B4. Disk 98% full (44G free of 1.8T)
- ENOSPC already kills factory ticks (21 in 72 h). Builds, scratch links and objdiff reports all write here.

## B5. Human gates and frictions (time lost while a lane reads RUNNING)
- Permission prompts: FIFATC 11.5 h, FIFA 5.5 h today. The auto-ruling refuses any command with a pipe or several lines.
- behind_dirty: 37 held launches in 72 h (dirty tracked files in the product).
- Policy refusals: 24 "new profile without S26C condition" (FIFA wording), 9 "forbidden act R#", 6 EVO refusals.
- JUDGMENT_NOT_EXECUTABLE: 16 checkpoints in 72 h. 19 generations ended without a checkpoint.

## B6. Not binding today, can bind later
- Accounts (cswap log 12:38Z): active account 1 at 7d 58%; account 2 100% headroom, account 3 74%, account 4 0%. If DAY_CAP
  goes to 2.5B+, weekly windows become the limit; cswap auto switches only at 99.9%.
- Supervision overhead: 7+ mission sweeps every 5 min; one `gsd_mission.py supervise` pass was using ~70% CPU.
- Hooks: 22 PreToolUse and 15 PostToolUse hook entries per worker tool call (node spawns) on a CPU-saturated host.
- One worker per lane (serial generations): median generation 0.6-1.3 h, end-to-next-arm gap 3-4 min. Not a problem
  today; it becomes one once B1 is lifted.
- KSR/WSR duplication: the KWB mission handles it (pilot stage 1: 27/50 object-level).

## Levers, by expected gain per hour (decision owner)
1. DAY_CAP 1.2B -> about 2.5B, and reserve the expected spend instead of the whole authority (Owner: economics).
2. Unblock the factory: WSR link fix (KWB D2); for WIIPARTY, a narrow window (e.g. re-gate while the mission is between
   generations, or a scheduled 1-hour hold every N hours) (Owner: it changes his 11-21 rule).
3. Disk: run the existing ksr_prune with a lower target and clear old /tmp and scratch link dirs (destructive: Owner yes).
4. CPU: renice or schedule the non-Ascension projects (capy, dws, udie) (Owner: other projects).
5. Spread the unit-level route (MKW F2, 90 units in about 3.4 h) to MKWLIB/WSR/WIIPARTY as rulings (Owner ruling).
6. Auto-ruling: approve single-command `rm` of an untracked symlink inside the worktree (autopilot change, tested first).
