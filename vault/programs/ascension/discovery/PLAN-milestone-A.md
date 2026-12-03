# ASCENSION Autonomous Computational Discovery: Milestone A plan (D9)

Owner directive: the 65-section "GSD X ASCENSION -- Autonomous Computational Discovery System" prompt, pasted in pane
454a8d6d on 2026-12-03. /ultra Phase 2 answers (Owner, same pane, ~20:30Z) are summarised below; the full text lives in that
session transcript. Milestone A is the FIRST milestone of the whole programme, not its scope. W4-W10 come later, each with its
own budget decided on milestone A's results.

## Owner answers (binding)
- Q1 Ownership: extend autonomy mission m-3f5bf8f0cb97 via directive D9, with the full programme in view.
  - Run independent investigations in parallel (Agent Teams, UWCP) where capacity allows and ownership does not conflict.
  - Start compatible preparatory work before Phase 8 closes.
  - ALL execution, research, compilation, operational storage, experiments and validation run on GEX44. The laptop only
    supervises.
- Q2 Budget: 350M plus 2 conditional top-ups of 40M, at most 430M for milestone A.
  - Separate from the autonomy mission's 480M and from the lanes' TOTAL_CAP.
  - Reallocating between phases by demonstrated ROI is allowed; the validation reserve stays protected.
  - Top-ups may fire automatically within 430M when there is verifiable progress and an economic justification.
  - Do not shrink the architecture to fit this budget.
- Q3 Disk: all three cleanup classes are authorised. Recovering space is the immediate priority.
  - Run an inventory and a dry-run first. Do not wait for the Owner on items whose safety is proven.
  - A terminal worktree is deletable only with no unique work, no pending changes and no needed artefacts.
  - Exclude live processes, open files, dependencies, checkpoints and non-reproducible evidence.
  - A backup is deletable only with SHA-256, a second intact copy and a tested restore. MD5 alone is NOT enough.
  - Also build autonomous storage management: retention, dedupe, predictive alerts and saturation prevention.
  - Target: at least 20% free disk when viable, never by sacrificing valuable evidence.
- Q4 Product repos: modifying the 9 product repos (and compatible future ones) is authorised. D5 is widened for this purpose.
  - Solve evidence architecturally: write isolation, immutability, atomic publication, versioning, provenance, recovery.
  - Reuse Action ID, CAS and Progress CSE.
  - Hooks are an extra defence only. Stash-with-backup is transitional and for emergencies only.
  - Make the result a mandatory baseline through the Constitutive Baseline Ratchet.
- Q5 KSR canary targets: at least 50 NEW, unique, held-out functions certified as identical C by the CURRENT certify, with
  criteria unchanged. Stretch goal 100; extraordinary 500 or more if the economics hold.
  - Positive controls must pass and negative controls must be rejected.
  - At least one second compatible lane must use the result operationally (WSR and/or MKW preferred).
  - The full loop must run with no Owner prompt: detect a missing capability, investigate, build, verify, promote, discover
    compatible consumers, and re-evaluate their populations automatically.
- Q6 Autonomy: maximum technical autonomy inside established authority.
  - Allowed: tools, operators, dynamic teams, experiments, GEX44 optimisation, refactors, repairs, reallocating resources that
    are expressly transferable, and promoting reversible changes under D4 (independent validation, canary, rollback).
  - Push from GEX44 to authorised branches of the private repos is allowed, keeping branch protection, IP, secrets and
    restricted artefacts safe. The laptop only fetches.
  - External tools with compatible licences may be installed, isolated and with verifiable provenance.
  - WMOS stays offline.
  - NOT authorised unilaterally: changes to certify, proof criteria, economic caps, authority, security controls or stop
    mechanisms.
  - Every demonstrated improvement feeds UKDL, the knowledge vault and the Constitutive Baseline Ratchet.

## Reality at plan time (measured 2026-12-03 ~20:08Z, pane 454a8d6d)
- GEX44: 20 CPU, 62 GB RAM (44 available), load 19-25. Disk /dev/md2 1.8T at 99% (33G free); ~/missions alone is 620G.
- Autonomy m-3f5bf8f0cb97: RUNNING, phase 5. Done: Phase 2 (git recovery), Phase 3, and Phase 4 (prearm enforcement,
  autopilot ec32b2dc, ENFORCE_ALL). Phases 5-8 are open.
- Phase 2 recovery does NOT heal tracked dirty evidence. autopilot.log has 158 `behind_dirty` holds (FIFATC 76, MKWLIB 39,
  TENNIS 35, MKW 8). The deployed path fast-forwards, keeps the dirty files and holds the launch.
- Dirty tracked evidence/ files exist now in 6 mission repos.
- modules/recon_fabric exists in 5 divergent checkouts:
  - gsdx-fabric: 36 entries
  - t1-campaign: 112 entries (t1/campaign db52e0bf7)
  - tennis-all-match: 109
  - s56t-t1-pin: 112
  - rejudge-s35k: 108
- recon_fabric consumers: 8 ~/agora/factory files import it; 0 lane tool files do.
- Budget: TOTAL_CAP 16.3B, 9.6B spent at 12-02 18:47Z.

## Invariants (every phase; a breach is a stop)
- certify, the proof criteria, TOTAL_CAP/DAY_CAP, mission authority, security controls and stop mechanisms are never changed
  by the mission. Proposing a change is fine; applying one needs the Owner.
- Held-out populations are frozen and hashed BEFORE development. Held-out data is used once for the claim.
- Blind lanes (FIFATC) receive no donor data. WMOS stays offline.
- Nothing is deleted without the Q3 proofs. Evidence is never moved because of the directory it sits in.
- Laptop: fetch and supervision only.
- UNKNOWN, INCONCLUSIVE and BLOCKED are never reported as PASS. A zero must be shown to be a measured zero.

## Phases (appended to workstream ascension-autonomy as Phases 9-13)

Preparatory work for 9 and 10 may start now, in parallel with Phases 5-8, through subagents. Production deploys stay serialised
by the D4 contract (one autopilot swap at a time, under autopilot.lock).

### Phase 9 (W0) Storage safety and reconciliation. Budget 25M.
1. Inventory every directory over 1G on / with owner, last write, open handles (lsof), git state, and links from missions and
   lanes. Dry-run the three Q3 classes, then delete the proven-safe items.
   - Backup deletion requires SHA-256 of both copies plus one restore test per backup class.
2. Storage governor inside the autopilot (D4 deploy):
   - df trend and days-to-full forecast.
   - Retention classes and dedupe of identical artefacts (hardlink or CAS).
   - An admission refusal class STORAGE_LOW below 10% free.
   - A ledger alert row at 15% free.
3. Capability-to-consumer reconciliation of recon_fabric's 5 copies, factory, autopilot and evolve, labelled
   PROVEN/OBSERVED/INFERRED/UNKNOWN/STALE. Choose the canonical copy.

Done-gate:
- Free space is at least 20%, or an inventory proves 20% is not viable without losing evidence (the achieved % is stated).
- The governor's live marker row is observed on a real tick.
- The STORAGE_LOW mutant goes red.
- The reconciliation table is committed.

### Phase 10 (W1) Immutable evidence architecture. Budget 80M.
1. Design, reusing recon_fabric Action ID, CAS and Progress CSE:
   - A worker writes only into its generation's own directory.
   - Publication is a content-addressed blob plus one append-only manifest row (id, sha256, producer gen, supersedes).
   - Committed evidence is never rewritten; a correction is a new manifest row that supersedes the old one.
   - Publication is atomic: temp file, then fsync, then rename, then the manifest row last.
   - Readers resolve the latest non-superseded row.
2. Enforcement, in order of authority:
   - (a) the publisher API used by lane tools;
   - (b) a pre-commit/pre-merge guard in the 9 repos refusing modification of committed evidence/ paths;
   - (c) an autopilot class EVIDENCE_DIRTY that stashes and SHA-backs up ONLY evidence/ paths automatically (transitional);
   - (d) a worker card rule.
3. Migrate the 9 product repos; future repos inherit through the Reconstruction Birth template.
   - Replay all 158 historical behind_dirty holds; each one must classify.
   - One mutant per guard must go red.
4. Add a ratchet entry (Constitutive Baseline Ratchet, the existing mechanism) that makes this mandatory for reconstruction
   repos.

Done-gate:
- 0 behind_dirty holds over at least 48 h covering at least 20 generations, OR every hold auto-healed with a backup row.
- Replay 158/158 classified.
- Mutants red.
- The ratchet entry is consumed by a fresh-repo test.

### Phase 11 (W2) Existing capability activation. Budget 70M.
1. One canonical recon_fabric on GEX44: versioned, imported by both the factory and lane tools, with a drift guard that fails
   when a lane carries a private copy.
2. Extend the existing Operator Coverage / Shared Blockers registry with a `consumers` field and per-capability liveness. Do NOT
   build a new registry.
3. Wire at least 2 mature capabilities (chosen by the Phase 9 reconciliation) into lane tools, with observed use in real
   generations.

Done-gate: drift guard green and its mutant red; 2 capabilities with consumer evidence in the ledger or evidence rows.

### Phase 12 (W3) KSR capability-acquisition canary. Budget 130M.
1. Freeze the asm-only, WSR-unmatched KSR population (current pool ksr_s1073k_asmonly; verify the denominator).
   - Split dev and held-out, pre-registered: seed, sizes and sha256 committed before development.
2. Classify the lifter's residual failures into causes: types, prototypes, register allocation, stack, expression form,
   control flow, inlining, SDA, relocations, lifting failure, unknown.
   - Rank the capability gaps by downstream value times uncertainty.
3. The runtime (not a human prompt) opens the capability obligation. The capability is built in an isolated worktree,
   evaluated on dev, then on held-out once.
4. Certify with the CURRENT certify, unchanged.
   - Pass bar: at least 50 new unique held-out matches; stretch 100; extraordinary 500.
   - Positive controls pass and negative controls are rejected.
5. Promote under D4. Consumer discovery runs automatically:
   - WSR and MKW pools are re-evaluated.
   - At least one second lane uses the capability, with observed certs or a measured pool change.
6. Every lifecycle step is a ledger row written by the runtime: detect, investigate, build, verify, promote, discover,
   re-evaluate.

Done-gate: all of item 6's rows present for one capability; at least 50 held-out certs; controls green and red as
pre-registered; second-lane consumption observed.

### Phase 13 Milestone A close. Budget 25M (adversarial validation + UKDL), plus a 20M reserve.
- Adversarial pass over phases 9-12 (sections 51 and 53 failure cases that apply).
- UKDL hard rules, process rules and traps; HIC entry for the stash rescues.
- Ratchet promotions; session meta-analysis.
- Owner decision packet: the W4-W10 roadmap with budgets derived from milestone A's measured economics.

## Budget
- Authority: 350M plus 2x40M conditional top-ups (430M maximum), booked as a separate line from the autonomy 480M.
- Per-phase split: P9 25M, P10 80M, P11 70M, P12 130M, P13 25M, reserve 20M. ROI-driven reallocation is allowed; the
  validation reserve is protected.
- Non-token limits:
  - At most 2 parallel subagents per worker.
  - Compile concurrency at most 12 of 20 CPUs (the lanes keep the rest).
  - No new paid infrastructure.
  - Wall clock: extend the mission by 96 h and 40 cycles.

## Phase-5 audit fixes (oneshot-architect-auditor, 14 gaps; these override the text above where they conflict)

**Arming the mission**
- F1/F2 Wall clock. No live command extends `max_cycles`, and `authority --extend-hours` needs an Owner turn that cannot be
  resolved on GEX44. Measured instead in gsd_mission.py:5648-5760: a cycles/hours exhaustion is a `budget:` halt, which renews
  automatically up to MAX_RENEWALS=3. The successor carries every directive, max_cycles and max_hours, while authority remains
  and GSD reports work remaining. The wall clock is therefore 4 x (12 cycles / 24 h), about 96 h, with no extension act.
  - Consequence: the roadmap MUST contain unfinished Phases 9-13, or GSD answers ALL_COMPLETE and no renewal happens.
- F3 Budget accounting. A mission has one meter.
  - Authority is set to 830M (480M + 350M) with `mission_topup budget`. max_topups = existing + 2. The ceiling is the old one
    plus 430M.
  - The milestone-A baseline is the processed_tokens at D9 delivery, recorded in ledger row `milestone_a_open`.
  - The worker writes `phase_open` and `phase_close` rows carrying processed_tokens for every phase from 5 to 13.
  - While phases 5-8 and 9-13 overlap in time, the split between them is labelled ESTIMATED.
- F4 Delivery of this file. Copy it by scp (a data copy, not execution) to ~/missions/inbox/PLAN-milestone-A.md. D9 carries
  its sha256.
  - Worker's first act: verify the sha256, copy the file to vault/programs/ascension/discovery/ in the clone, and commit it by
    pathspec.
- F5 Roadmap first. D9's first instruction is to append Phases 9-13 to ROADMAP.md and STATE.md and commit them before any
  other work. Phase 8's final gate covers phases 1-8 only and never closes the milestone.
- F6 Superseded constraints. Q4 widens D5 and ROADMAP:16 for the 9 product repos. Q6 allows push from GEX44 to authorised
  branches of the PRIVATE PRODUCT repos, superseding ROADMAP:13 for those repos only. The PP clone is never pushed, and the
  live PP install is never written (D2 unchanged).
- F7 Disk urgency. Free space was flat at 33G between ~19:07Z and 19:19Z. D9 goes in as a no-wake directive (the worker was
  just woken by Q6-D4SWAP).
  - If projected time-to-full falls under 24 h, Phase 9 step 1 runs first, ahead of phase 5 work. Before acting, the worker
    probes `flock -n` to confirm it holds no autopilot.lock.

**Phase 9 (storage)**
- F8 Restore tests and new worktrees need free space.
  - A restore test first checks df >= backup size + 10G, and uses the smallest member of its class.
  - Phase 12 worktrees wait for at least 10% free.
- F9 STORAGE_LOW ships in SHADOW mode (ledger rows only). It is enforced only after free space has held above 12% for 2
  ticks, with hysteresis. Its mutant runs on the enforced path. Enforcing a fleet-wide stop is not a unilateral act.
- F12 The "20% not viable" branch needs a committed table: every item over 1G with its Q3 class, the proof that blocks its
  deletion (open handle / unique work / no second SHA-256 copy) and its size, covering at least 90% of used space.

**Phase 10 (evidence)**
- F10 Strict order per repo:
  1. The lane tools publish through the API.
  2. One real generation is observed publishing through it.
  3. Only then is guard (b) enabled for that repo, canary repo first.
- F11 The Phase 10 gate additionally requires:
  - at least 1 real publication per migrated repo through the publisher, in a real generation;
  - (c)-stash heals reported separately;
  - zero (c) heals in the final 24 h of the window.

**Phase 12 (KSR canary)**
- F13 The residual classification runs on dev only.
  - Held-out excludes every function already in any lane's cert ledger at freeze. Its hash list is committed.
  - A held-out cert counts only if the capability's single held-out run produced it (producer gen recorded).
  - Second-lane use needs a cert attributable to the capability. A bare pool delta does not count.

**Invariants and named owners**
- F14 Phase 9 records sha256 of the certify entry points and of the TOTAL_CAP/DAY_CAP/GEN_CAP lines in autopilot.py. Every
  D4 pre-swap check fails if any of them changed.
  - The "Reconstruction Birth" template and the "Operator Coverage / Shared Blockers" registry must be located on GEX44
    (recon_fabric / factory). If they cannot be found, the step is BLOCKED with a census; building a substitute is forbidden
    (HR-PREMISE-001).

## Owner decisions still pending
None for milestone A. Milestone B and later budgets are decided in Phase 13.
