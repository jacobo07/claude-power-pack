# Milestone C: GSD X cross-domain convergence (Wii + REOS + future domains)

- Pane c42b7aea, 2026-12-04. Approved by the Owner in the Phase-2 answers of /ultra; that message is the grant.
- Wave-0 evidence:
  - `scratchpad/wave0_reality_scan.md`
  - `scratchpad/ksr_playable_findings.md`
  - the facts summarized in §1.

## 0. Owner grant (verbatim substance)

1. **Budget:** 600M base, plus 4 conditional top-ups of 100M, for a maximum of 1,000M. This is a separate line from A, B, the original autonomy, Wii lanes and REOS.
   - The work is delivered as phases 19+ of lineage m-3f5bf8f0cb97. The live tip at grant time is m-d4fad600e506.
   - Autonomous reallocation by demonstrated ROI is allowed. Validation and recovery reserves must be kept.
   - Top-ups trigger automatically on verified progress.
   - Agent Teams/UWCP may run independent work in parallel.
   - Accounting is per milestone, and a shared capability is never funded twice. Everything runs on GEX44.
2. **REOS WALL:** extend it by 30 days, to 2027-01-04T16:30Z.
   - Keep the economic limits (TOTAL 900M, DAY 300M, GEN 25M). Do not reset the spend counters.
   - Convergence work may start now, in isolation. Do not interrupt productive work.
   - If the remaining budget is short, present a quantified extension backed by real progress.
3. **Canonical home:** the existing GSD X Reconstruction Factory repo (option A).
   - It holds one versioned implementation of the autopilot, recon_fabric, the labs, recovery, Capability Exchange, the bottleneck engine and modernization.
   - Releases are reproducible, identified by SHA-256, with drift detection, canaries and independent rollback.
   - Universal pieces return to Claude Power Pack through Construction Return. Extend the existing repo rather than creating new ones.
4. **Code converges; operation stays isolated.**
   - Kept separate per domain: state, budget, decisions, certifiers, protected data, instances, deploys and stop mechanisms.
   - Compatible, reversible improvements adopt automatically under D4.
   - No unilateral change to authority, security, budgets or certification criteria.
5. **Information flow:**
   - Allowed to flow automatically to GSD X, Claude Power Pack, UKDL and the Constitutive Baseline Ratchet: methods, generic algorithms, instruments, failure patterns, recovery mechanisms and universal learnings.
   - Never leaves the authorized REOS environment: binaries, proprietary source, DBF data, business rules.
   - Wii tools may run inside REOS when compatible.
   - WMOS stays offline and FIFATC stays blind. No extra client permission is presumed.
6. **Scope:** the whole scope, with nothing deferred.
   - Shared autopilot.
   - recon_fabric in both domains.
   - Capability Exchange plus bidirectional immunity.
   - KSR moddable end-to-end.
   - Behavioral Oracle Factory (Wii and REOS adapters).
   - CodeWarrior and xHarbour Digital Twins, plus a Compiler Intelligence Factory.
   - Population Collapse plus synthesis.
   - Semantic, functional and data recovery, and modernization.
   - A third-domain onboarding.
   - Autonomous algorithm discovery and tool creation.
   - A continuous Recursive Bottleneck Elimination Engine, plus self-evolution of its own mechanisms.
   - Owner: "I don't want to have to identify personally what is slowing the machine again."

## 1. Reality at grant time (Wave 0, read-only scan)

- **REOS autopilot:**
  - Lives at `~/agora/reos-ascension/autopilot.py` (md5 ebb4a0ed, 6,032 lines). It is a fork of the Wii autopilot (`~/agora/ascension-autopilot/autopilot.py`, md5 3f86d789, 6,743 lines) frozen on 2026-12-02.
  - Of its 299 functions, 284 are byte-identical to Wii, 15 diverged and 0 are REOS-only. The Wii file has 35 functions the REOS file lacks.
  - Missing in REOS: loop mode and top-up, the Phase-7 park queue, an enforcing prearm (REOS has shadow only), the dependency gate, work_class and kill_on.
  - It runs as a */5 cron tick under flock. There is no resident process.
- **REOS product:**
  - Repo `~/missions/reos-wx32`, main HEAD 7db77a0 (S56R). Its origin is a local bundle and push is DISABLED.
  - Mission m-70454d4c3b09. The record says PREPARED while the autopilot says RUNNING; which one governs is unresolved.
  - Certified units: 155 of 4,120, unchanged since S47R.
  - Ledger net: about 279.5M of the 900M TOTAL. WALL is 2026-12-05T16:30Z.
  - Authority text lives in `docs/AUTHORIZATION.md` (A1b, A11). No "48h gate" or FORBIDDEN-rules text was found.
- **Shared code today:** `gsd_mission.py` only.
- **recon_fabric:** in t1-campaign on branch t1/campaign, 107 modules (build_twin, compiler_causality, homology, farm, cbr, donor_v2, claims, g4_solv).
  - Its only live consumer is `~/agora/factory`. No autopilot imports it.
- **KSR:** game base WSR PAL RZTP01, repo `/home/kobii/wsr-decomp` (decomp-toolkit).
  - The full-DOL build exists and is byte-identical to the original (sha1 7752caae).
  - Matched: 11,683 of 35,260 functions (33.1%), 6.7% of code bytes.
  - No boot of a modified DOL has been done. The lane's S1172K run reached 22 of 43 C++ exact matches, but certification has a C-only profile.
- **Milestones A and B:**
  - They are D9 and D10 (phases 9-18) on the same lineage.
  - Per-milestone spend is NOT recorded, so it is UNKNOWN.
  - Queued before C: D13 (ruling-after-park), D16 (pre-arm order), D14 (renewal in code).
- **GEX44 headroom:**
  - 20 cores, with load 21/21/30 and 81 claude processes.
  - 41 GB RAM available of 62.
  - 213 GB disk free (88%), dropping about 13 GB/h at 11:16Z.

## 2. Architecture decisions (the only ULTRA-grade ones)

- **AD-1, canonical home:**
  - Extend the GSD X repo: the t1-campaign clone of the private GSD X repo, branch t1/campaign, where recon_fabric already lives.
  - Add a versioned `autopilot` package plus domain configs (`wii`, `reos`). Each deployed runtime pins a release by SHA-256 manifest.
  - Deployed copies stay where they are (`~/agora/ascension-autopilot`, `~/agora/reos-ascension`). They become release installs, never edited in place.
- **AD-2, domain delta as configuration and adapters:**
  - The 15 diverged functions, the 6 REOS constants and the A11/A6 rules are either expressed as domain config or adapter hooks, or kept as REOS-specific code inside the package. The rule is to keep any delta whose semantics differ.
  - A characterization suite from both logs (historical replay) is the equivalence oracle.
- **AD-3, isolation contract:**
  - One code base, N instances. Each instance has its own state.json, ledger, lanes.json, locks, cron, stop file, mission identity and certifier.
  - A release upgrade is per instance: a canary tick, then promote, with independent rollback to the previous manifest.
- **AD-4, information-flow classes (enforced in code):**
  - DOMAIN-PRIVATE, DOMAIN-SCOPED, TRANSFERABLE-METHOD and INSTITUTIONAL.
  - Capability Exchange and knowledge return accept only the last two. A classifier plus a path guard refuses REOS namespace paths, WMOS offline material and FIFATC donor evidence. Each refusal is proven by a negative control.
- **AD-5, Capability Exchange:**
  - A registry contract per capability: id, version, provenance, applicable domains/compiler worlds, inputs, claims, proof authority, data class, consumers, invalidation and fallback.
  - Applicability verdicts use the directive's taxonomy. A capability counts as "shared" only with a real second consumer.
- **AD-6, Recursive Bottleneck Elimination Engine (RBE):**
  - A continuous detector over autopilot state and logs and host metrics. Examples: watchdog stalls, BLOCKED missions, park causes, UNOBSERVED pre-arms, breaker waits, disk slope, load above cores, judge INCONCLUSIVE causes.
  - It emits a ranked, de-duplicated bottleneck queue with cause class and value.
  - Each item is routed as a durable obligation to the owning worker. It never applies authority, budget or certifier changes; those are escalated.
  - Measured by its own metric: Owner-identified bottlenecks per day (target 0) and time-to-detection.
- **Ordering rule:** REOS WALL first (time-critical). Then the already-queued D13/D16/D14. Then C phases by dependency, running independent ones in parallel.

## 3. Phases, budgets (M tokens processed), done-gates

The milestone C line totals 600M. Top-ups of 100M each (at most 4) open only on a verified gate pass of a phase listed as a trigger.

| Ph | Work | Budget | Done-gate (Production Reality Gate included) |
|---|---|---|---|
| 19 | **REOS WALL extension + instance reconcile.** WALL to 2027-01-04T16:30Z under D4 (backup, CAS on md5, flock, prove on next tick). Spend counters untouched. Resolve the mission PREPARED vs RUNNING question. | 10 | The next REOS tick reads the new WALL, spend counters equal pre-change, and the ledger shows no reset |
| 20 | **Canonical repo + release identity.** Autopilot package in the GSD X repo from Wii 3f86d789. Reproducible release with SHA-256 manifest. Drift detector over all deployed copies (Wii, REOS, reos-asc-stage). | 35 | Rebuild yields the same manifest twice. The detector flags a planted 1-byte drift (red) and passes clean (green). Wii runs the released bytes (md5 equal) |
| 21 | **Canonical autopilot for REOS.** Port the 15 diverged functions as config/adapters. Characterization replay of both logs. REOS canary instance on the canonical release, with independent rollback. Wii-only gains (park queue, enforcing prearm, dependency gate, loop, D16 fix) reach REOS. | 90 | Replay is equal on both domains' histories. A REOS canary tick produces the same decision as the frozen fork on 3 recorded states. Rollback restores the previous md5. Each REOS-specific rule (A11/A6) is pinned by a mutant |
| 22 | **Cross-domain immunity canary.** Pick one family present in both domains: D16 pre-arm ordering (seen in WSR and FIFA) or stale-judgment/renewal. A shared guard is consumed by both instances. | 45 | Reproduced in both (or REOS exposure proven), guard red-then-green in both, consumer logs show it fired |
| 23 | **Progressive evidence (REOS to Wii transfer).** Recover the S54R evidence (no invention). Make mid-generation durable harvesting a shared capability. Apply it to one Wii lane. | 45 | An interruption test shows a successor reads committed partial evidence. A Wii lane consumes it in a live generation |
| 24 | **recon_fabric in both domains + Capability Exchange + info-flow guard.** Registry contract. First consumers: one Wii lane (KSR) and REOS. AD-4 guard with negative controls (REOS path, WMOS, FIFATC donor). | 80 | Each domain imports and runs one capability in a live generation. Planted cross-class transfers are refused |
| 25 | **KSR moddable vertical slice.** Change one matched function (observable effect), rebuild `main.dol` in wsr-decomp, boot headless Dolphin on GEX44, capture the observed change. Revert path kept. | 25 | Screenshot or memory evidence shows the change versus the original DOL, and the reverted build equals sha1 7752caae |
| 26 | **RBE engine (continuous).** Detectors, ranked queue, routing to workers, self-metrics. It subsumes today's manual finds (MKWLIB BLOCKED 3 h, FIFATC breaker, disk slope, prearm UNOBSERVED). | 70 | Running on a timer. It detects all of those from history (recall), with zero authority changes. Owner-found bottlenecks are counted from then on |
| 27 | **Compiler Intelligence Factory + CW/xHarbour Digital Twins + Population Collapse/synthesis.** Shared experiment substrate (compiler_causality, farm). KSR C++ residuals and REOS PUSHSYMNEAR/symbol-numbering census with held-out sets. | 90 | One held-out-validated operator per domain lands certified units through each domain's own certifier |
| 28 | **Behavioral Oracle Factory.** A common scenario/observation contract. Wii adapter: Dolphin headless memory/screenshot. REOS adapter: Windows VM, if available; if not, BLOCKED is recorded. | 60 | One scenario per available adapter, run against reference and reconstruction, with an independent judgment and stated limits |
| 29 | **Third-domain onboarding.** A synthetic known-source corpus on a different compiler/arch. Measure the incremental domain-specific work. | 30 | A third domain runs a generation on the canonical runtime with only an adapter, a config and a proof contract |
| 30 | **Institutionalization.** UKDL, Constitutive Baseline Ratchet, Construction Return to Claude Power Pack, inheritance tests by a fresh agent, final handoff. | 15 | A fresh agent resumes from durable state. Inherited rules are observed in a new consumer |
| | **Validation and recovery reserve** (not reallocatable) | 40 | |
| | **Total** | **600** | Top-up triggers: gate pass of 21, 24, 26 or 27 |

- **Cross-cutting rules:**
  - Micro-commits, adversarial tests per phase, UKDL entry per defect.
  - Algorithm discovery and tool creation run inside 26/27 under the RBE queue.
  - Modernization and semantic/data recovery belong to the REOS adapter work in 27/28 and carry their own proof levels.
- **Parallelism:** 20, 22, 23, 25 and 26 are independent after 19.
  - Team agents in flight are limited to 4 while load1 exceeds nproc (today it does), and 8 otherwise.
  - The autopilot lock owner is single.
- **Not changed by C:** certifier criteria (a KSR C++ profile stays the lane's own lever under S26C/OR-4), lane envelopes, A and B budgets, stop mechanisms, or push rights. REOS push stays disabled.

## 4. Phase-5 fixes from the Phase-4 audit

The audit found 12 gaps (`scratchpad/milestone_c_audit.md`). Each fix below amends §2-§3 and wins over any conflicting text there.

- **G1, not a hazard.**
  - m-70454d4c3b09 is the REOS *generation* mission. Its 7.4M is that generation's reservation.
  - Program spend lives in the REOS autopilot's ledger and code caps (TOTAL/DAY/GEN/UNLOCKED_CAP). The mission record read RUNNING at 12:0xZ, and nothing is made to "govern".
  - Ph19 therefore changes only WALL and its consumers.
- **G2, Ph19 gate.**
  - WALL consumers, enumerated: `autopilot.py:73` is the constant, read by `budget_admits:300`, the age-extend paths `:1882` and `:4512`, and the mission hours computation `:5545`. Also `brief.md:10` (text) and the test `V-AP-BUDGET-WALL-REFUSES`.
  - The gate asserts each one, plus "no spend-reset event and ledger net >= pre".
  - Done-by: 2026-12-05T12:00Z. If it is missed, the old WALL halts REOS cleanly; that is not a failure state, and the fix is redeployed after the wall.
- **G3, separate C line.**
  - Before Ph19, write a ledger row `milestone_c_open` on the lineage: lineage processed at that instant, plus A/B residual frozen by name.
  - C spend = lineage processed − baseline − work tagged D13/D14/D16/A/B.
  - Raise the lineage ceiling by exactly 600M in one receipted call (`owner_grant`, owner_turn = the Owner's Phase-2 answer turn).
- **G4.** C consumes D13/D14/D16 and does not fund them. The Ph22 canary is the stale-judgment/renewal family, plus the REOS port delta of D16 only.
- **G5, top-ups.**
  - The verdict comes from a fresh independent judge, recorded under key `topup:<phase>`. One top-up per trigger, idempotent.
  - Ph26 recall adds a held-out bottleneck that is not listed in this plan.
- **G6.** The Ph20 baseline is taken AFTER D14 lands (or D13/D14/D16 are built inside the package).
  - From cutover on, each deployed file has one named writer, and the drift detector refuses any in-place edit.
- **G7, Ph21 in two stages.**
  - Stage A: equivalence with the Wii-only features off.
  - Stage B: each feature goes shadow, then is promoted one at a time with an expected-diff list and its own rollback.
  - kill_on and the enforcing prearm stay shadow-only in REOS until a REOS-specific test exists.
- **G8, rollback.** A snapshot of state.json, ledger.jsonl and lanes.json goes with each code release, plus a state-compat test.
  - The first canary is replay/no-launch.
  - Ph20 adds a Wii canary and a rollback.
- **G9, AD-4 guard moves to Ph20 (minimal form).** Classifier + path + content patterns: REOS symbol and DBF field names, PUSHSYMNEAR census rows, FIFATC donor ids, WMOS offline paths.
  - Planted content negatives are required before any Ph22/23 transfer or UKDL write.
- **G10.** Each REOS delta is classified under AD-4 before moving.
  - Private parts stay in `~/agora/reos-ascension` and are loaded by path.
  - Package work happens on a dedicated branch/worktree of the GSD X repo, never the live t1/campaign checkout.
  - No push without the repo's existing authority.
- **G11.** C funds its own KSR/WSR experiment runs from its 600M; no lane is restarted.
  - Ph25 builds into a scratch copy of wsr-decomp. `orig/` (the golden DOL) is never touched.
  - The disc image is extracted to scratch and deleted after.
- **G12, resource gate** (Ph19 deliverable, used by every C launch).
  - Refuse a launch when any of these hold: free disk < 50G; projected time to full < 24h; load1 > 1.5 × nproc; MemAvailable < 8G.
  - Heavy jobs run niced and one at a time.
  - Measured 12:16Z: load 72.8 on 20 cores, from about 25 concurrent mission jobs, with no single runaway. Disk 208G, falling about 12G/h; growth is not in files >1M under /home/kobii or /tmp, and 488 deleted-but-open fds were seen.
  - Ph26 (RBE) owns the disk-slope root cause as its first held-out item.

## 5. Owner decisions still open

- Postgres/mcral down (production).
- mcral DB password rotation.
- WSR is STOPPED (OWNER_EXHAUSTED).
- A REOS Windows-VM availability decision, only if Phase 28 finds no authorized VM.
