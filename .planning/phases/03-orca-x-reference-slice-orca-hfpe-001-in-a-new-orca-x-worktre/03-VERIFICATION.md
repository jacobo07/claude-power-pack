---
phase: 03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre
verified: 2026-12-05T18:30:00Z
status: human_needed
score: 6/7 truths verified (2 of those with warnings), 1 partial by accepted design (value-event binding to a real receipt), 0 failed
covered_files:
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-01-PLAN.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-01-SUMMARY.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-02-PLAN.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-02-SUMMARY.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-03-PLAN.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-03-SUMMARY.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-04-PLAN.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-04-SUMMARY.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-DISPOSITIONS.md
  - .planning/phases/03-orca-x-reference-slice-orca-hfpe-001-in-a-new-orca-x-worktre/03-EVIDENCE.md
  - fixtures/hfpe/orcax_conformance_receipts.json
  - tools/test_orcax_reference_slice.py
  - vault/specs/HFPE-PHASES.md
covered_digest: "v1:sha256:15bd61ce22c4527f80d559f28c5a4105d9b2c896ff51d8b03e3b67bdd024a3b7"
behavior_unverified: 0
overrides_applied: 0
gaps: []
human_verification:
  - test: "Real-device confirmation for rows OX-HF-04 and OX-HF-08"
    expected: "Owner decides whether the two NEEDS_REAL_DEVICE rows stay UNKNOWN for a later phase or are run on a device now"
    why_human: "No device is reachable from this host; the rows are honestly UNKNOWN, not verified"
  - test: "Accept the producer-less state of the verified-value event"
    expected: "Owner accepts RECEIPT_VERDICT=NO_PRODUCER (criteria C5 and C6 fail: no host id on the settled record, nothing persisted proving the result reached the surface a person reads) so that the event stays unemitted until a producer exists"
    why_human: "The roadmap phrase 'bound to a real effect receipt' cannot be met end to end without a live producer; whether a unit-verified builder satisfies it for this phase is an Owner decision"
---

# Phase 3: Orca X reference slice (ORCA-HFPE-001) Verification Report

**Phase Goal:** In a new downstream worktree off fetched main: reconcile OX-HF-01..18; fix the hard-coded elapsed-time property at the two cited emit sites; separate activity events from verified-value events bound to a real effect receipt; vitest + typecheck + e2e; no downstream private detail in the CPP repo (HFPE-PHASES.md Phase 3; ROADMAP success criterion 1 is only "the packet's acceptance holds, with evidence committed", so the packet text was decomposed into the seven truths below).
**Verified:** 2026-12-05
**Status:** human_needed (no FAILED truth; two accepted limits need an Owner decision)
**Re-verification:** No, initial verification
**CPP branch:** worktree-agent-ae0937d92ae870c9f (fast-forwarded to 202bd8405 before verifying)
**Downstream under test (read-only):** branch hfpe/reference-slice, head 958926324f3bed5e2860a886c6d43031b40dcf83, base 60dfe963bca94e1219fdbe27133147837c2c0928, 12 commits since base, 25 files changed, working tree clean before and after my runs.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Worktree exists off fetched main, baseline measured before edits | VERIFIED | Base 60dfe963b is an ancestor of the branch and is also on main and the remote main; baseline document records 10 gates before any edit, including 2 pre-existing FAILs (aggregate lint, tracked-secrets) so later "not worse" claims have a real comparator. |
| 2 | OX-HF-01..18 reconciled with a disposition per row | VERIFIED with a warning | 18 rows in the sanitized dispositions file and in the final status table (DONE_INVENTORY 1, PARTIAL_UNIT_VERIFIED 4, UNKNOWN 2, DEFERRED 11). 11 of 18 are DEFERRED (9 for priority, 2 for missing surfaces/producer), i.e. reconciled by disposition, not implemented. See W1, W2. |
| 3 | Hard-coded zero elapsed property removed at both cited sites | VERIFIED | Diff base..head shows both literal-zero emits replaced by an item-only emit. The schema property is now optional and positive-only, so a zero can no longer validate. A non-test grep finds the property only in the receipt builder and the schema. The 03-02 pinned tests, the source-walk gate and its planted mutants are in the 248-test run. The real first-launch wizard run (below) shows the chosen-agent emit carries only its item key. The project-added site is unit-verified only, not e2e (see W3). |
| 4 | Activity events separated from a verified-value event | VERIFIED | Distinct event name with its own strict schema, registered main-owned; the IPC drop of a renderer attempt is pinned by a vitest case. A source walk asserts nothing outside four allowed files emits the event or imports the builder at runtime. |
| 5 | Verified-value event is bound to a real effect receipt | PARTIAL (accepted gap, not FAILED) | A pure builder exists and is stricter than the CPP verifier (7 stricter-only rules, 22-case shared fixture, builder never looser than the verifier; I re-ran the gate). But no producer exists: RECEIPT_VERDICT=NO_PRODUCER, PRODUCER_STATE=NO_LIVE_PRODUCER, so no real receipt has ever been turned into an event. The binding is proven against synthetic receipts only. The evidence files state this plainly (rows 02 and 07 not done). The roadmap wording is therefore only met at the mechanism level. |
| 6 | vitest + typecheck + e2e green, no worse than baseline | VERIFIED | Independently re-run: 11 files / 248 tests pass; all 3 typecheck projects rc 0; the e2e spec passed (1 test) under a virtual display on a freshly rebuilt bundle. Aggregate lint still fails with the same 7 baseline sub-checks (pre-existing, not worse). |
| 7 | No downstream private detail in the CPP repo | VERIFIED with a warning | Gate legs path scan, name scan (2 real names, 25 changed-file names), and no-verbatim scan (451 qualifying added lines) all pass, each with a planted positive control, plus corruption mutants C4 to C6. Warning W4. |

**Score:** 6/7 VERIFIED (truths 1, 3, 4, 6 clean; 2 and 7 with warnings), 1 PARTIAL (truth 5), 0 FAILED. No truth FAILED. No behavior-dependent truth lacks a behavioral test: the cancellation/ordering-style claims here are covered by the unit tests, the planted mutants and the e2e mutant E1.

### Independent re-runs (this session)

| Check | Command shape | Result |
|-------|---------------|--------|
| CPP conformance gate | final flag, worktree and base supplied, python3 -B tools/test_orcax_reference_slice.py | rc 0, OXRS_PASS=17/17 FAIL=0 UNKNOWN=0; six corruption mutants C1..C6 each RED on its target gate |
| Downstream vitest, the 11 phase files | vitest run with the repo config | 11 files, 248 tests passed |
| Downstream typecheck (node, cli, web projects) | tsc --noEmit per project | rc 0, 0, 0 |
| Downstream e2e (first-launch wizard spec) | playwright, headless, under xvfb | 1 passed; 11 wizard events recorded; chosen-agent emit keys = item only; value event absent from renderer traffic; recorder-sensitivity control observed the value event when the renderer did send it |
| CPP human-first gate | python3 -B tools/test_human_first_value.py | HF_PASS=71/71 |
| CPP tower candidate gate | python3 -B tools/test_tower_hf_candidate.py | TCAND_PASS=61/61 |
| Downstream tree after my runs | status --short | empty (build output is ignored) |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| Downstream elapsed-honesty fix (2 emit sites, schema) | VERIFIED | Substantive and wired; data flows (elapsed property absent at runtime in the wizard e2e). |
| Downstream receipt builder, event schema, registry entry | VERIFIED as artifacts; ORPHANED by design | 261-line pure builder, 18-line strict schema, main-owned registration. No runtime caller, asserted by a test. Not a stub: it is deliberately unwired until a producer exists. |
| Shared conformance fixture (CPP copy, byte-identical downstream copy) | VERIFIED | 22 cases, 19 required classes, 7 stricter-tagged; verifier re-judges all 22. |
| CPP gate for the slice (17 legs) | VERIFIED | Every scan leg has a positive control and each of 6 corruptions turns a named gate red. |
| Phase evidence and dispositions (sanitized) | VERIFIED | Present; counts match my re-runs (22, 248, 17/17, 71/71, 61/61). |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| Renderer track call | Main telemetry handler | WIRED, drop pinned | Value event name is in the main-owned set; vitest asserts the handler drops it with no cohort lookups. The e2e deliberately replaces the handler, so it does not re-prove the drop (stated in the spec header). |
| Receipt builder | Event emission | NOT_WIRED by design | Zero runtime callers (producer state NO_LIVE_PRODUCER). |
| CPP verifier | Downstream builder | WIRED through the shared fixture | One fixture, both sides judge it, copy is byte-identical. |

### Requirements Coverage

ORCA-HFPE-001 and the plan-claimed OX-HF-02, 03, 10: PARTIAL as recorded (rows 02, 03, 10 are PARTIAL_UNIT_VERIFIED). OX-HF-09: activity-honesty half DONE_E2E_VERIFIED, value-event half waits on a producer. No orphaned requirement ids.

### Success-criterion honesty (overstatement check)

ROADMAP criterion 1 ("the packet's acceptance for this phase holds, with evidence committed") is generic placeholder text and carries no measurable content of its own; I judged it against the packet line. Judged that way:

- Met honestly: worktree and baseline, elapsed-time fix, activity/value separation, vitest/typecheck/e2e, privacy boundary, evidence committed.
- Met only partially and labelled as such by the evidence: "bound to a real effect receipt" (mechanism yes, real receipt no) and "reconcile OX-HF-01..18" (all 18 dispositioned, 15 of them not done).
- Overstated anywhere? The evidence and summaries do not claim more than the status table. Two places can mislead a reader skimming: (a) the ROADMAP progress row still reads 1/4 and the phase box is unchecked while the plan list shows 4/4 done (stale tracking); (b) the plan-time dispositions file carries UNKNOWN_LIST_COUNT 9 while the final evidence lists 3 open UNKNOWN items (the first counts planned deferrals as unknown; the second is the final list). Neither is a false completion claim, but they disagree.
- The Phase 4 prerequisite should not read "value event live": it is not.

### Anti-Patterns Found

No unreferenced debt markers (TBD, FIXME, XXX) in the CPP files this phase added; no stub returns in downstream production files of the slice. The one stub-like state (builder with no caller) is intentional, documented and test-enforced.

### Warnings

- W1 (WARNING): UNKNOWN_LIST_COUNT 9 in the dispositions file versus 3 open UNKNOWN items in the final evidence. Reconcile the number or label it as plan-time.
- W2 (WARNING): 11 of 18 rows DEFERRED, 9 purely by priority. The reconciliation is complete as a disposition table, not as delivered behavior; Phase 5 must carry these forward by name.
- W3 (WARNING): The project-added elapsed fix is unit-verified only; the e2e exercises the chosen-agent path. Acceptable for the stated criterion, but the e2e does not cover both cited sites.
- W4 (WARNING): The activity-text guard (shared by builder and verifier) treats underscore as a word character, so a snake_case activity name does not match the guard (documented known limit). The value event is also not a free-text path, so risk is bounded, but "activity separated from value" relies on the closed registry and the producer allow-list more than on that guard. Also, the phase documents in this repository name the downstream branch and worktree directory; that is a branch/dir label rather than product detail and passes the gate, but it is the closest thing to a leak and could be sanitized.
- W5 (WARNING, tracking): ROADMAP Phase 3 box and progress table are stale (1/4, in progress).

### Human Verification Required

1. **Real-device rows OX-HF-04 and OX-HF-08.** Expected: Owner decides to leave UNKNOWN or schedule a device run. Why human: no device on this host.
2. **Producer-less value event.** Expected: Owner accepts RECEIPT_VERDICT=NO_PRODUCER as the end state for this phase (event unemitted, builder unit-verified), or reopens the phase to add a producer. Why human: it determines whether "bound to a real effect receipt" is satisfied.

### Gaps Summary

No FAILED truths and no blocker. The slice delivers what it can honestly deliver on a product that has no live producer of a delivered-result record: the constant-zero elapsed fault is gone and gated, the activity and value events are separated at the schema and registry level, a stricter-than-verifier builder is proven by a shared fixture and mutants, and the verified-value path is explicitly parked rather than faked. The remaining items are decisions, not defects.

---

_Verified: 2026-12-05_
_Verifier: Claude (gsd-verifier)_
