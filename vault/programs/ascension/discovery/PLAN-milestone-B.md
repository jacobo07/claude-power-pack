# ASCENSION Autonomous Computational Operating System: Milestone B plan (D10)

Owner directive: the 74-section "GSD X ASCENSION -- Autonomous Computational Operating System" /ultra prompt, pasted in pane
454a8d6d on 2026-12-03. Phase-2 answers were given in the same pane at ~20:45Z. Milestone B extends mission m-3f5bf8f0cb97
as Phases 14-18. It sits after milestone A (Phases 9-13, D9) in a single roadmap. It is not a second roadmap.

## Owner answers (binding)
- **Q1 Budget.** 300M + 2 conditional top-ups of 40M, at most 380M.
  - Fully separate from the autonomy budget (480M + 3x40M), milestone A (350M + 2x40M) and the lanes' TOTAL_CAP.
  - Reallocation between phases by demonstrated ROI is allowed; the validation and recovery reserves are protected.
  - Top-ups may fire automatically on verifiable progress with an economic justification.
  - If an extraordinary opportunity appears with enough evidence, present an extension proposal.
- **Q2 Deploying to the live PP install on GEX44.** D2 is widened: the mission may deploy fixes to `gsd_mission.py` and other
  components this programme needs straight into the live Claude Power Pack install on GEX44
  (`~/.claude/skills/claude-power-pack`).
  - D4 is mandatory: tests, negative controls, mutation testing, CAS, a verified backup, a controlled deploy, a check of the
    effective runtime, and a tested rollback.
  - The authority extends to future routine, compatible, reversible fixes.
  - Authority, security, certification criteria, economic caps and stop mechanisms stay protected.
  - The laptop is not an intermediary.
- **Q3 Placement.** Inside m-3f5bf8f0cb97 as Phases 14-18. More phases may be added if the dependencies justify them.
  - Phase 14 starts NOW, in parallel with milestone A. Independent work is parallelised through Agent Teams and UWCP.
  - B1, storage protection and authority conservation take immediate priority.
  - One architecture, explicit ownership, separate budgets. All work runs on GEX44.
- **Q4 Disaster recovery.** VPS 204.168.166.63 is authorised as a DR destination only, never as an execution node.
  - First verify its capacity, availability and security.
  - Backups are incremental, encrypted, deduplicated, versioned and SHA-256-checked. They cover authority, decisions, ledgers,
    checkpoints, critical configuration, and irreproducible evidence whose transfer is allowed.
  - Retention policy, automatic integrity checks, periodic verified restores, and measured RPO/RTO.
  - The copies are protected from accidental modification or deletion from GEX44.
- **Q5 System-level changes on GEX44.** Reversible system-level changes are authorised, with limited sudo where needed.
  - Covers: systemd, cgroups v2, slices, storage quotas, process limits, CPU/RAM reservations, I/O priorities, worker
    isolation, supervision, watchdogs, protection of critical resources.
  - Native Linux mechanisms first.
  - Not allowed: touching other services, weakening security controls, irreversible changes, or disruptive restarts
    without specific authorisation.
  - Containment must be real, not Python-only. Every change keeps traceability, independent validation and rollback.
- **Q6 Sovereignty and long runs.**
  - (a) A controlled laptop-disconnect test is authorised. GEX44 must keep every authorised mission going, recover, renew,
    manage resources and continue legitimately without the laptop. An independent supervision and stop path is kept.
  - (b) Cryptographic signing of Owner decisions is authorised.
    - The private key stays exclusively under the Owner's control on the laptop, hardware-backed where feasible.
    - GEX44 only verifies.
    - Required: replay protection, decision identity, scope, expiry, revocation, and conservation across renewals.
    - No agent may sign for the Owner.
  - (c) Staged 24 h and 7-day runs are authorised inside milestone B's budget.
    - Prepare the full infrastructure and criteria for the 30-Day Autonomous Mission Challenge. Its execution gets a
      separate budget later.
    - Pass requires verified real progress, autonomy, recovery, authority integrity, economics and evolution. A process
      that merely stays alive does not pass.

## Reality at plan time (pane 454a8d6d, 2026-12-03 ~20:28Z)
- **Disk.** Caches freed 9G. The earlier ~4G/h was a transient: about 0.5G was written between 20:11Z and 20:26Z.
  - Free was 35G (98%) at 20:27Z.
  - A Q3 /tmp cleanup is running (`~/backups/tmpclean-454a.txt`).
  - ~/missions holds 620G; terminal worktree reclamation belongs to Phase 9.
- **D9 received.** `0f7459ca` (plan into vault, Phases 9-13 into ROADMAP).
- **Autopilot.** Production is still `ec32b2dc`; the Q6-D4SWAP candidate `449b81d6` is pending.
- **Budget meter.** One meter. Authority 830M (480 + 350), ceiling 1,030M; 104M processed at 19:37Z. Milestone B adds a third
  line.
- **B1 (open).** `gsd_mission.deliver_decision` rebuilds "DECISION" directive lines only from `rec["decisions"]`, so orphaned
  lines vanish. `renew_mission` carries `directives` but not `decisions`.
  - Observed: D0-D8 dropped at 19:19Z; repaired by hand at ~19:30Z.
  - The first renewal is expected around 2026-12-04 16:00Z, at the 24 h lifetime.
- **Already owned elsewhere (do NOT duplicate):**
  - autopilot lock / dependency-aware execution: autonomy Phase 7;
  - economics: autonomy Phase 6;
  - storage governor: Phase 9;
  - immutable evidence (B2): Phase 10;
  - canonical recon_fabric: Phase 11;
  - UKDL / ratchet: Phases 8 and 13.

## Invariants (a breach is a stop)
- certify, proof criteria, TOTAL_CAP/DAY_CAP/GEN_CAP, Owner authority, security controls and stop mechanisms are never changed
  by the mission. Proposals are fine.
- The mission never signs as the Owner. It never fabricates owner-turn proofs. A missing authority record never means
  permission.
- Unrelated services on GEX44 (postgres instances, other users' units) are not touched. No disruptive restart without
  specific authorisation.
- The DR VPS is storage only: no mission execution there, and no deletion of DR copies from GEX44 credentials.
- The PP clone is never pushed. Deploys to the live PP install go through D4 only.
- UNKNOWN, INCONCLUSIVE and BLOCKED are never PASS. Measured numbers carry their command and time.

## Phases (appended to workstream ascension-autonomy after Phase 13; Phase 14 starts immediately)

### Phase 14: Authority conservation and guaranteed delivery. Budget 70M. Starts NOW.
1. **B1 fix in `tools/gsd_mission.py`** (clone, then live install via D4 under Q2).
   - Orphaned "DECISION" lines are reconciled into `rec["decisions"]` with provenance `legacy_text`. They are never dropped.
   - `renew_mission` carries `decisions`, plus supersession and revocation state.
   - Tests cover: decide after legacy lines; renewal then decide; a superseded decision is not resurrected; a revoked
     decision stays revoked; a duplicate delivery does not multiply.
   - One mutant per guard goes red.
   - Deploy before the first renewal, and prove the live md5 plus one real decide on this mission preserving all ids.
2. **Directive lifecycle:** REGISTERED -> DELIVERED -> ACKNOWLEDGED -> ACTIVATED -> SATISFIED / SUPERSEDED / REJECTED, using
   existing vocabulary where it exists.
   - The worker acknowledges by ledger row.
   - A missing ack within the bound triggers an automatic redelivery or wake, idempotent by directive id.
   - SLO target: ack within 60 s, calibrated.
3. **Effective-authority projection.** One compact command shows the effective decisions, their scope, expiry and
   supersession for a mission. It replaces reading the card or the full status.
4. **Signed Owner decisions (Q6b).**
   - Use OpenSSH signatures (`ssh-keygen -Y sign/verify`, allowed_signers on GEX44) or an equivalent established mechanism.
     No new crypto.
   - The decision envelope carries: id, scope, mission, expiry, nonce/sequence (replay), revocation.
   - GEX44 verifies only. Unsigned decisions remain valid under the current rules until the Owner opts into enforcement.
   - The Owner generates the key, hardware-backed if possible; the mission provides the laptop-side command, fetched, not
     pushed.

Done-gate:
- B1 tests and mutants pass.
- The live md5 is proven.
- A real renewal (or a faithful renewal drill on a scratch mission) preserves every effective decision id.
- The ack/redelivery path is observed on one real directive.
- Signature verify passes on a real signed decision, and rejects tampered, replayed and expired ones.

### Phase 15: Transactional effects and coordination. Budget 70M (coordinated with autonomy Phase 7).
1. **Stable effect ids and intent/admission/reservation/execution/settlement records** for these consequential effects:
   launch, top-up grant, decision apply, deploy, cleanup delete, renewal, worktree create. Reuse leases, the ledger and CAS.
2. **Ambiguous outcomes** stay explicit and are reconciled by observing the real effect before any retry. A reservation is
   released only on known settlement.
3. **Lock narrowing.**
   - Instrument the wait and hold times of `autopilot.lock`.
   - Move LLM calls (judge, design, plan) out of the critical section: they work on a snapshot and are revalidated before
     apply.
   - Prove no double launch, no duplicate spend and no stale apply with replay and concurrency tests.

Done-gate:
- Measured lock hold time before and after.
- Zero duplicate effects in the fault tests.
- One real pass shows an LLM call outside the lock.

### Phase 16: Fault containment, survival and predictive operations. Budget 50M.
1. **systemd slices (cgroups v2)** with sudo where needed:
   - a control-plane slice: autopilot, mission sweep, supervisors, ledger writers;
   - a workers slice: lane missions and compile jobs;
   - CPU weight, MemoryHigh/Max, TasksMax, IO weight;
   - a protected disk reserve for the control plane (quota or reserved filesystem, chosen by measurement).
   - Every change is reversible; unrelated services are untouched.
2. **Promote the Phase 9 storage governor's forecast** into prediction rows for disk, inodes, memory pressure (PSI), leases
   about to expire, an upcoming renewal, and repeated recovery. Each prediction is tied to one permitted intervention.
3. **SLOs measured, not promised:**
   - decision durability;
   - directive ack latency;
   - reactivation latency after a cleared blocker;
   - control-plane availability;
   - storage safety;
   - deployment drift = 0 in the monitored set.

Done-gate:
- A controlled test worker that exceeds its limits does not affect the control plane (measured).
- The rollback of the slices is proven.
- The SLO report comes from real data.

### Phase 17: Formal assurance, deployment identity and supply chain. Budget 50M.
1. **Selective formal models** (TLA+ or property-based state machines, whichever the repo already supports):
   - authority conservation across decide/renew/supersede/revoke;
   - lease fencing / stale publish rejection;
   - settlement uniqueness.
   - Conformance: the modelled transitions map onto the real functions, with counterexamples turned into regression tests.
2. **Runtime identity** for the autopilot, factory, recon_fabric and the live PP tools. Each has an md5 plus a source commit,
   and drift detection with a ledger row.
   - The pending `449b81d6` swap is reconciled under D4 / Q6-D4SWAP, coordinated with autonomy Phase 5/6 ownership.
3. **Supply chain** for external tools: a pinned version, a hash, the licence, an isolated install, and no credential
   inheritance.

Done-gate: models check with their counterexamples recorded; conformance tests pass; the drift detector's mutant goes red.

### Phase 18: Sovereignty, disaster recovery, staged long runs and institutionalisation. Budget 40M.
1. **DR to VPS 204.168.166.63** (Q4).
   - Verify capacity and security first.
   - Incremental, encrypted, deduplicated, versioned backups with SHA-256 (e.g. restic/borg, chosen by measurement), using
     append-only credentials so GEX44 cannot delete the history.
   - Scheduled integrity checks and a periodic verified restore. RPO and RTO are measured.
2. **Laptop-disconnect test** (Q6a). A controlled window where GEX44 renews, recovers and manages resources with no laptop.
   An independent stop path is kept and documented.
3. **Staged runs:** 24 h, then 7 days, each with pre-registered pass criteria: real progress, autonomy, recovery, authority
   integrity, economics, evolution.
   - Prepare the 30-day challenge's criteria and instruments (its execution needs a separate budget).
4. **Institutionalisation:**
   - UKDL hard rules, process rules and traps;
   - HIC entries for disk cleanup, decision repair, stash and wake;
   - Constitutive Baseline Ratchet candidates (authority conservation, delivery reality, transactional effects, resource
     survival, restoration), each with a fresh-construction inheritance test.

Done-gate:
- A real restore from the VPS is verified by sha256.
- The 24 h run passes its pre-registered criteria (the 7-day run is reported when observed, never extrapolated).
- At least one ratchet entry is consumed by a fresh-agent test.

## Budget and metering
- **Authority line B:** 300M + 2x40M (max 380M). Applied with `mission_topup budget`:
  - authority 830M -> 1,130M;
  - topups 5 -> 7;
  - ceiling 1,030M -> 1,410M.
- **Per-phase split:** P14 70M, P15 70M, P16 50M, P17 50M, P18 40M, reserve 20M. ROI reallocation is allowed; the
  validation and recovery reserves are protected.
- **Metering:**
  - ledger rows `milestone_b_open` (processed_tokens at D10 receipt);
  - `phase_open` / `phase_close` per phase;
  - wherever phases of different milestones overlap, the split is ESTIMATED.
- **Non-token limits:**
  - at most 2 parallel subagents per worker;
  - compile concurrency at most 12 of 20 CPUs;
  - sudo only for the Q5 scope;
  - no new paid infrastructure (the VPS already exists).

## Delivery mechanics (lessons from milestone A's audit and from B1)
- This file reaches GEX44 by scp to `~/missions/inbox/PLAN-milestone-B.md`. D10 carries its sha256.
- D10 is sent as a DECISION (`decide`, wake), not a directive, because it starts Phase 14 now.
  - D10's first act: copy the plan into the vault, append Phases 14-18 to ROADMAP.md and STATE.md, commit.
  - Second act: the B1 fix (Phase 14.1), because B1 can drop D10 itself at the next decision or renewal.
- Until B1 is deployed, any later Owner decision is followed by a check that all ids survive (`decisions` list).

## Phase-5 audit fixes (oneshot-architect-auditor, 14 gaps; these override the text above where they conflict)

Live facts read at ~20:50Z on GEX44:
- Decisions: Q6-D4SWAP, D0-D4, D6-D8, D9-DISK. Orphaned DECISION lines: 0. D9 is a plain directive.
- Authority 830M, 0 grants, max_topups 5, ceiling 1,030M. epoch 3, renewal None.
- `sudo -n` works: NOPASSWD, unrestricted.
- The live PP install is a git checkout on feature/knowledge-acquisition @fdf0b7e15 with 84 dirty files written by other
  sessions. Live gsd_mission.py md5 6f818a95.

**Arming**
- G1 Before every Owner decide (D10 included), check on GEX44 that every "DECISION X:" directive line has an entry in
  `rec["decisions"]`. If it does not, write it there first. If that is impossible, abort. Checked: 0 orphans, so D10 is safe.
- G4 The budget was set from live values: 830M + 300M = 1,130M; topups 0 used, 5 + 2 = 7; ceiling 1,130M + 7x40M = 1,410M.
  The before/after is logged.
- G10 D10's text stays at or under 1000 characters: inbox path, full sha256, the two first acts. Everything else stays in this
  file.

**Phase 14.1 (B1) scope additions**
- G2 Until the B1 fix is live, the id-survival check also runs after every `authority_auto_topup` / TOPUPn decide.
- G3 Renewal carries the mission-topup policy file. Used grants are kept, and the ceiling is lineage-absolute, never a fresh
  2x default.
  - Test: a renewal followed by an authority trip never grants past 1,410M or past 7 total grants.
- G9 Revocation must stay effective under the OLD code after a rollback. It also sets `superseded_by: "REVOKED:<id>"`.
  - Test: new code revokes, old code decides, the revoked decision stays absent.

**Deploying to the live PP install (Q2) — mandatory for every deploy**
- G6 Protected-code guard. A D4 deploy is refused when its AST diff touches any of: `set_authority`, `renewal_refusal`,
  `MAX_RENEWALS`, hold/stop/release, `verify_owner_turn`, account_governor, `mission_topup.judge`/`budget`, or certify. Such
  changes become Owner proposals.
  - The guard itself has a mutant that must go red.
- G7 Atomic swap: build the full file set in a temp dir, then `os.replace` (or a symlink swap).
  - Before the swap: import, then `sweep --dry-run`, with the live interpreter.
  - Automatic rollback if the first live sweep after the swap exits non-zero.
  - Never write in place.
- G8 Provenance and anti-revert:
  - The fix is committed in the GEX44 mission clone (`~/missions/ascension-autonomy`). The laptop fetches it and never
    pushes.
  - The live install has 84 foreign dirty files, so the deploy replaces ONLY the named files, records their md5, and never
    commits, stashes or cleans that tree.
  - The Phase 17.2 drift check for gsd_mission.py moves up into Phase 14 (a ledger row when the live md5 leaves the deployed
    set).

**Budget separation**
- G5 Separation is enforced, not only accounted.
  - When line B's metered spend reaches 380M, a cost hold refuses new B `phase_open` rows.
  - An ESTIMATED split never counts as headroom; it counts as UNKNOWN.
  - Until that guard is live (Phase 14 deliverable), the separation is accounting-only. This is a declared gap.

**Long runs**
- G11 A 7-day run cannot pass MAX_RENEWALS=3 (24 h each, so roughly day 4), and raising it is a protected-cap change.
  - The mission prepares an Owner proposal (a lineage-scoped renewal cap or `--extend-hours`) BEFORE the 7-day stage.
  - The 24 h stage needs nothing new.

**Signing (Phase 14.4)**
- G12 The trust root cannot be written by the mission:
  - allowed_signers and the enforcement flag are root:root 0644 in a root-owned directory;
  - fixed namespace `-n cpp-owner-decision`;
  - a per-lineage monotonic sequence inside the signed envelope, so a replay high-water mark survives a DR restore;
  - the laptop side is stock `ssh-keygen -Y sign` over an envelope the Owner can read; no mission-written script runs on the
    laptop.
  - Note: sudo is unrestricted NOPASSWD, so root ownership stops accidents, not a determined mission user. Declared gap.
    Optional Owner action: narrow sudoers to a drop-in allowlist.

**DR (Phase 18.1)**
- G13 Credential boundary:
  - a dedicated VPS user (not `kobicraft`) with an authorized_keys forced command (`borg serve --append-only
    --restrict-to-path` or `rest-server --append-only`);
  - prune/compact runs only on the VPS side;
  - the repo key and passphrase are escrowed to the Owner, so a backup stays readable after GEX44 is lost;
  - the restore check runs from the VPS (or the laptop), not from GEX44;
  - VPS capacity and security are verified before the first byte is sent.

**Done-gates**
- G14 Every one of these must be able to fail:
  - Phase 18 adds a disconnect gate: a measured renew, recover and stop inside a window with no laptop session.
  - Long-run criteria are frozen by sha256 in a ledger row BEFORE the run, with numeric thresholds for every Q6c dimension.
  - Phase 14 requires the REAL first renewal (~12-04 16:00Z) to be observed preserving all decision ids; the scratch drill
    is extra, not a substitute.
  - Each Phase 15 fault test is shown red against the pre-fix code.
  - Phase 16 lists the exact sudo commands used, each with its rollback.

## Owner actions in this milestone
- Generate the decision-signing key on the laptop (hardware-backed if feasible) when Phase 14.4 provides the command.
- Nothing else is pending. Milestone C and the 30-day challenge budget will be proposed from measured results.
