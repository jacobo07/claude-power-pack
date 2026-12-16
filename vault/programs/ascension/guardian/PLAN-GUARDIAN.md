# GEX44 Autonomous Guardian: plan of record (pane c42b7aea, 2026-12-04)

Status: **PROPOSED**, awaiting Owner approval (directive pasted 2026-12-04, this pane). Mode: PLAN (coordinated
multi-component). No new Ultra-plan: canonical home, isolation and info-flow are already settled by milestone C
AD-1..AD-6 and G1-G12 (`../milestone-c/PLAN-MILESTONE-C.md`).

## 1. Wave-0 reality (GEX44, 2026-12-04T20:02-20:10Z)

All of these are measured this session, with the probe scripts `g0.sh` and `g1.sh` in the pane scratchpad.

**Host**
- Load 21.6 / 27.3 / 26.5 on 20 CPUs. vmstat: 63-66 % user, 14 % system, 19-22 % idle, 0 % iowait.
- PSI: cpu some avg300 21.6 %, memory 0.07 %, io 0.79 %.
- Disk 165 G free (91 %). Inodes at 35 %.
- Free-space series:

  | Time (Z) | Free |
  |---|---|
  | 12:16 | 208 G |
  | 15:28 | 197 G |
  | 17:45 | 191 G |
  | 20:02 | 165 G |

  Over the last 2 h 17 m, −26 G. About 19 G of that is the two new REOS VM images: `windows-base.qcow2` 9.49 G and `windows-base-v1-nostartup.qcow2` 9.28 G.
- Growth attribution, using a find for files over 200 M changed in the last 3 h under /home/kobii, returned **empty**. That instrument is UNTRUSTED: a 100 s timeout ends in the same silence. Attribution stays **UNKNOWN**.
- The 20 % free-space target means 349 G free, so the gap is 184 G. Milestone C G12 sets the floor at 50 G. At the background ~3 G/h, that floor is about 38 h away.

**REOS** (recovered, verified)
- The VM was built: base image read-only at 19:29Z, plus probe screenshots and wait.log/controls.out.
- S58R and S59R completed; S59R result is MA5 SUPPORTED 24/24, no certs. S60R is arming.
- The mission is now m-74b23edd0f8a.
- OPS-VM1 was consumed.
- The behavioral oracle is **NOT** certified: no certs, so its state is "VM operational", not "oracle verified".

**Autonomy** (m-2811a8d34f5e, renewal 3/25, root m-3f5bf8f0cb97)
- Owner pid alive, heartbeat 0.1 h. Re-verifying phases 1-3 after the 08-08 swap; last commit 19:28Z.
- Milestone C phases 19-30 are still not in its ROADMAP.

**Live unattended blockers** (recoverable, no disposition)

| # | Lane / mission | Observed | Unattended since |
|---|---|---|---|
| U1 | MKWLIB m-e3a3b0727dd6 | BLOCKED. Owner `claude bg-spare` pid 3071316 alive 12.5 h at 1.4 % CPU, no children, heartbeat 12.4 h old. Watchdog told once at 10:50Z, then silent (`told` flag). | ~07:50Z (onset uncertain ±1 h) |
| U2 | FIFATC m-169cc5670fe1 | The lane says PARKED PROVIDER_WAIT breaker (11:15Z). The mission says "launch held: cwd not aligned with work_dir (diverged)". Two truths, neither acting. | 11:15Z (lane) / ~09:15Z (mission upd 10.8 h) |
| U3 | Wii stale RUNNING records with dead owners | m-0b057463554a mkw-lib (156 h), m-4e614a510a7d mkw-decomp (185 h), m-8a162850af82 wiiparty (176 h, lease released), m-f3b127adfd55 wsr (hold CHECKPOINT_COMPLETE). They read RUNNING while nobody works. Each needs classification: superseded / legit hold / recoverable. | days |

**Root cause of the notify-only REOS response.** `autopilot.py` (REOS lines 2113-2146; Wii lines 2245-2278) has `WATCHDOG_S = 3 h`. It emits ONE log + `owner_queue` + `digest` notice and sets `told`. There is no incident record, no owner, no action, no re-evaluation. That is notify-only by construction: the alert is routed to the Owner, the one party who was not watching.

**Other systems**
- **Postgres:** system postgresql is active. Containers aios-pg, lbgos-pg, cw-ops-postgres-1 and cw-demo-postgres-1 are Up and healthy. No "mcral" service exists on GEX44, so the reported outage does not live here. Ownership is UNKNOWN and there is no ASCENSION authority over it: observe only.
- **Supervisors present:**
  - per-domain autopilot crons: Wii, REOS, factory lane;
  - autonomy-renew cron;
  - 7 `mission_sweep` crons;
  - `b001-mission-sweep.timer` (systemd user);
  - account_governor.
- None of them turns a stall into an action.
- The estate has about 33 non-terminal missions. About 20 are outside ASCENSION (capy, ugc, vintfit, transbull, ...).

## 2. Architecture (extend, do not add a controller)

- **Canonical home:** the GSD X repo (milestone C AD-1), as one `guardian` module of the canonical autopilot package. It is deployed as a release install, D4 style. Domain configs: Wii, REOS, autonomy.
- **L0, deterministic.** A user systemd timer `guardian.timer` every 2 min runs `guardian tick`. It is a separate process from both autopilots, so it survives an autopilot crash.
  - Each tick reads mission records, lane state, process trees, the VM monitor and disk.
  - It writes ONE durable incident registry per domain. REOS incidents stay in the REOS tree, per G9/G10. Only sanitized class fields are shared.
  - Incident states follow the directive's vocabulary: OBSERVED → CLASSIFIED → ASSIGNED → RECOVERY_ACTIVE / WAITING_* → RECOVERED → VERIFIED → RESOLVED, plus DEFERRED and REJECTED. Each incident carries owner, next_eval, evidence paths and attempt count.
  - Recovery goes ONLY through the existing CAS paths (`gsd_mission` decide/recover, `mission_recovery`, `mission_reconcile`). The Guardian never writes mission state itself, never removes a stop marker, and never resurrects a fenced executor.
- **Known-class recoverers** (zero model):
  - R1, stale or idle owner on a BLOCKED/RUNNING mission (U1, U3): reconcile through `mission_recovery`, which fences and picks a successor.
  - R2, launch held on cwd/work_dir divergence (U2): `mission_reconcile` and the realign path. If the divergence carries unique work, the incident moves to L1 instead.
  - R3, an unbounded external wait in a worker process tree: a loop waiting on a pid with no progress artifact for longer than the class threshold (the REOS VM class).
    1. Capture evidence (process tree, VM screendump through the monitor, disk-growth series).
    2. Deliver a decide note to the owning mission.
    3. Only when the guest state is proven disposable, cancel the waited process.
  - R4, lane/mission disagreement: compute one disposition and route it.
  - R5, disk forecast: if time-to-floor is under 24 h, refuse new admissions through the existing G12 resource gate and open a reclamation obligation through the existing ksr_prune/Q3 mechanism. No new garbage collector.
- **Anti-thrash.**
  - Incident key = (domain, mission, class).
  - At most 2 equivalent attempts. A third needs a changed evidence fingerprint.
  - Backoff is 2× per attempt. One notice per state change, never per tick.
- **L1, AI responder.** For an unknown class, or a known class whose recoverer failed twice:
  - with a live worker: a decide note carrying the compact incident capsule (zero new sessions);
  - without one: one bounded responder mission (sonnet, 250k diagnose cap), keyed by incident.
  - Concurrency is at most 2. Scope covers only the incident's paths. No credentials.
- **L3, independent supervision.**
  - The timer unit has `Restart=on-failure` with a StartLimit (no restart storm).
  - A second, tiny, cron-run check reads the Guardian's last *reconcile receipt*, which is the count of incidents evaluated, not a heartbeat. When it is older than 10 min, it restarts the unit once and writes to `owner_queue`.
  - The Owner stop is the file `~/agora/guardian/STOP` plus `systemctl --user stop`. Both supervisors honour it, and the canary tests that.
- **Wait contract** (candidate HR, CPP):
  1. A bounded-wait tool in CPP: deadline, progress probe, cancel/evidence/escalate semantics.
  2. A PreToolUse guard in the worker baseline that rejects pid/until wait loops with no deadline. Its reachability is proven with a red mutant.
  3. Guardian R3 as the runtime backstop.

  Long-lived services are supervised on readiness, not exit.
- **RBE link:**
  - An incident class that recurs at least twice, or a recoverer that fails twice, writes an obligation into milestone C Ph26's backlog. That is the one backlog; no second one.
  - Every verified recovery that worked becomes an R-class entry, so it is reused next time.
- **Resources.** The Guardian slice runs with `Nice=-5`, `MemoryMin=256M`, `CPUWeight=200` and `IOWeight=200` (user slice, no root). If a primitive is unavailable without root, record it as such.

## 3. Phases and budget (tokens; authority = milestone C, no new grant)

Funding: the Guardian is the first increment of milestone C **Ph26 RBE (70 M)**, pulled forward, plus the Ph22 immunity canary overlap.
- 60 M is moved out of Ph26 under the Owner's ROI-reallocation clause (answer 1). Ph26 keeps 10 M, plus its existing top-up trigger.
- No double count: Guardian spend is tagged `guardian` and excluded from Ph26/Ph22 accounting.

| G-phase | Scope | Budget |
|---|---|---|
| G0 | Wave-0: dispose U1, U2 and U3 through existing paths; verify productive reactivation; storage attribution with a trusted instrument | 4 M |
| G1 | Wait contract: CPP bounded-wait tool + guard + red mutant; REOS VM class reproduced in an isolated qemu canary (no disk, installer-style hang) | 8 M |
| G2 | L0 Guardian: registry, state machine, R1-R5, timer unit, D4 deploy for Wii, REOS and autonomy | 12 M |
| G3 | L1 responder routing + coalescing + anti-thrash | 8 M |
| G4 | L3 supervision, stop control, resource slice; cross-domain adoption; productive-fallback wake conditions | 8 M |
| G5 | Adversarial validation (§38 subset fitting the architecture), controlled faults, held-out unknown-incident challenge (chosen by an independent agent from live incidents) | 8 M |
| G6 | UKDL (HR wait law, PR, traps), CBR baseline entry, HIC crystallization of the REOS rescue, fresh-agent inheritance test | 4 M |
| reserve | contingency / closeout (non-reallocatable) | 8 M |
| **total** | | **60 M** |

**Recurring policy** (proposed):

| Item | Limit |
|---|---|
| L0 | 0 tokens |
| L1 diagnosis | ≤ 250 k per incident |
| L1 recovery, admitted separately | ≤ 500 k per incident |
| L1 concurrency | ≤ 2 |
| Guardian daily cognitive cap | 3 M |
| Exceptional escalation | ≤ 2 M per incident, needs recurrence evidence |
| Unsettled reservations | ≤ 1 M |

There is no automatic refill.

**Non-token limits:**
- Agents: ≤ 4 while load1 > nproc, else ≤ 8 (milestone C §3).
- Disk: the Guardian's own store ≤ 2 G, with log rotation.

## 4. Done-gates (executable; Production Reality Gate in each)

- **G0:** U1, U2 and U3 each have a disposition recorded with evidence. Each reactivated mission shows a NEW progress artifact (commit / checkpoint / judged gen), not just a heartbeat.
- **G1:**
  - The canary hang is detected within 10 min and cancelled only after evidence is captured.
  - The guard rejects a no-deadline wait loop, and the mutant (guard removed) is caught RED.
  - A legitimate quiet long job is NOT killed (negative control).
- **G2:**
  - `systemctl --user status guardian.timer` is active, with the deployed release sha = the repo sha.
  - It works with the originating session closed.
  - Each of R1-R5 is driven on a fixture from both poles.
  - At least one real recovery is verified on a live incident.
- **G3:** an unknown-class fixture reaches exactly one responder, and a duplicate symptom does not spawn a second.
- **G4:**
  - Kill the Guardian process: L3 restores it in under 12 min.
  - STOP present: neither layer restarts it.
  - Disk-forecast refusal is observed in the admission log.
- **G5:**
  - The held-out incident is handled end to end, or correctly abstained.
  - The 2-attempt limit holds.
  - Two simultaneous recoveries are fenced by CAS.
- **G6:**
  - The UKDL entries are consumed by the worker baseline.
  - A fresh agent resumes from the files alone.
- **Metrics** (incident registry): detection delay, time to first action, time to verified recovery, Unattended Blocked Time, recurrences, false positives/negatives, Guardian token and CPU overhead.
- **Longitudinal:** a 24 h observation is a durable obligation after G4. 7 days is under the milestone B contract.

## 5. Rollback

- Every deploy is D4 style: md5 CAS, backup, install under lock, proven on the next tick.
- Rollback = stop the unit, restore the previous release, re-enable the old watchdog lines. The autopilot watchdog notice is kept until the Guardian has proven itself at G4.

## 6. Owner decisions (ANSWERED 2026-12-04, pane c42b7aea, AskUserQuestion)

- **Q1 = (a)** One dedicated, bounded Guardian mission.
- **Q2 = whole machine.** The Guardian may recover ANY GEX44 mission, but only through the existing CAS paths (`gsd_mission`, `mission_recovery`, `mission_reconcile`).
  - It never lifts an OWNER_BOUNDARY (credential, Owner decision, deploy or live write), an owner hold or pause, a cost-breaker hold, or a stop marker.
  - It never changes services it does not own (Postgres, containers, user units of other projects): observe and report only.
- **Status:** APPROVED.

### Original questions

- **Q1, vehicle.** (a) RECOMMENDED: one dedicated, bounded Guardian mission (`/cpp-gsd-long`, cwd = the GSD X repo worktree `guardian`, 12 resumes / 24 h, 60 M ceiling carved from milestone C). The autonomy worker gets a decide so it does not build the same thing, and Ph26 owns what remains.
  (b) Queue it in the autonomy worker, which is serial and still in phase 08, so it starts in days.
- **Q2, recovery scope.** RECOMMENDED: act on ASCENSION (Wii, REOS, autonomy) only. The ~20 non-ASCENSION missions are observe-and-report.
