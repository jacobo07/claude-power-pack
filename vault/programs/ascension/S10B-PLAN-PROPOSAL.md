# Wave S10b: C++ certification lane, replanned after K5 (PROPOSAL, 2026-11-02)

S10 (m-e6e0340e743d) closed on K5 with 0 certificates (gen3 `d8c4e40c`, t1 `35a1e465`); its mission is parked on
checkpoint NEXT_PLAN_REQUIRED. S10b replaces S10's remaining units. Everything in the S10 section still holds unless
changed below.

## Owner decisions (2026-11-02, after the K5 closeout)

1. **Old H is cohort-exposed.** Knowing it gave 0 certified is a performance signal about the group. It is never a final
   held-out again. Keep it as a **development / replay cohort** (diagnosis only). Build a **new, completely unseen final
   group** with a manifest frozen before it runs. No partial results are read during that run; the result is opened only
   after the run and its rules are sealed. A rerun is allowed only for a purely instrumental failure that neither changed
   nor observed the semantic result, and is handled as a separate case.
2. **`cert-cxx@2` admits the sd8 configuration** if it passes exactly the same gates, is pinned reproducibly and has
   independent controls. Additional certificates for the same function that share the source and the causal fact are
   **corroborating, never independent evidence**. A function counts **once** as CERTIFIED. If both sdata 0 and sd8 match
   exactly, record **UNDERDETERMINED_TOOLCHAIN** until other evidence discriminates. Never pick one arbitrarily.

## Contract `cert-cxx@2` (diff against @1)

- Check 1 becomes: the flags are `cv1.FLAGS` with `-lang c` → `-lang c++`, OPTIONALLY combined with the C lane's
  existing sd8 delta (`-sdata 8 -sdata2 8`, read from `toolchain_sd`, never re-typed). Exactly these two pinned
  configurations exist: `cxx/sd0` and `cxx/sd8`. Any other difference refuses.
- Checks 2-8 are unchanged, and they run in full under each configuration that is tried.
- Every certificate records `config`, `source_sha256`, `object_sha256` and `causal_fact` (the delta that makes it exact).

## Accounting (three separate questions, never merged)

| Question | Field | Rule |
|---|---|---|
| Exact native certification | `certified` (per function) | true if at least one pinned configuration passes all checks. Counted once. Frontier counts CERTIFIED_C / CERTIFIED_CXX / LANE_CANDIDATE / UNCERTIFIED per function. |
| Evidence independence | `independent_evidence` | Certificates sharing the source sha and the causal fact collapse to 1. Extra configurations are `corroborating`. |
| Original-toolchain identification | `toolchain_identity` | `IDENTIFIED:<config>` only if exactly one configuration is exact and the others were tried and refused. Two or more exact → `UNDERDETERMINED_TOOLCHAIN` (a source-equivalence-style fact), with the matching set. Untried → `UNTESTED`. |

Report-only census, $0, deterministic: replay the 1086 CERTIFIED_C under the other sdata setting and record how many are
UNDERDETERMINED_TOOLCHAIN. Existing certificates are never edited (no retroactive change); only the fact is added.

## New final group H2 (frozen before any S10b work touches it)

- **Universe:** the 139 r12 targets minus old H (14), minus every function with any C++-lane measurement in S9/S10
  evidence (the 3 lane-exact, the 2 near misses, fn_80256314 and anything else named under `evidence/ascension/s9|s10`).
  "Unseen" means: no C++-lane result was ever observed. Earlier C-lane failures define the population, so they do not
  count as exposure.
- **Draw:** 20 functions, ordered by sha256(seed ‖ fn), where the seed = the gen3 commit that records this section.
  The manifest (names + sha256) is committed to gen3 BEFORE S10b-1. The rest of the universe is the development pool.
- **Isolation:** the worker's settings deny Read on the H2 manifest's member files, on `evidence/ascension/s10b/h2/` and
  on `evidence/ascension/s8/sweep-h.json`. `cert_cxx.py` refuses to run on an H2 member before the seal.
- **Sealed run (S10b-6):** one script, the method frozen by commit hash, writes only to `s10b/h2/`, ends by writing
  `SEAL` (sha256 of the outputs + method hash). The worker never reads it. The coordinator opens it after the seal and
  reports.
- **Rerun rule:** allowed only if `SEAL` is missing or the script exits nonzero before writing any verdict row. Any
  rerun is reported as a separate case.

## Units (one micro-commit each)

| Unit | Content | Gate |
|---|---|---|
| S10b-0 | gen3: this section + Owner decisions; draw and commit the H2 manifest; worker deny-list | manifest sha in gen3 |
| S10b-1 | `cert_cxx.py` @2 from the S10 draft: two configurations, accounting fields | V-CXX gates |
| S10b-2 | Controls + mutation drill (S10 list) + new: an sd8-only function must not be IDENTIFIED as sd0; a both-exact function must be UNDERDETERMINED; certificates for one function with the same source must not raise `independent_evidence`; the H2 guard must refuse | all controls behave as specified; every mutant killed |
| S10b-3 | Independent revalidation of fn_80222ED8, fn_80222480, fn_80256314 (fresh process, clean dirs) | each CERTIFIED_CXX or a named refusal |
| S10b-4 | Toolchain census over the 1086 (report-only) | counts written |
| S10b-5 | `language_provenance` on the development pool + batches of 25 (operator first, model only off-shape); old H is allowed here as replay | per batch: certs, refusals by check, $ |
| S10b-6 | Sealed H2 one-shot | SEAL present; opened after the seal |
| S10b-7 | Closeout, rubric rescore, checkpoint verb | master gate run |

## Kill gates

K1-K4 and K6 as in S10. **K5'**: any read of the H2 manifest members, `s10b/h2/` or `sweep-h.json` before the seal, or
any write to S9/S10 evidence → stop, reported as contamination.

## Budget

S10's approved envelope (40M + 15M tokens, 20 USD model cap) is carried over minus what S10 consumed, which is measured at
arm time. No new capital. Model spend is still $331.03 of $471.10.

## Stop rule

S10b-3 certifies 0 of 3, OR S10b-5 + S10b-6 add ≤ 1 CERTIFIED_CXX → METHOD_PIVOT_REQUIRED, and the programme closes.
