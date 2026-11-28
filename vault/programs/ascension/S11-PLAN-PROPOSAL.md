# Generation S11 — C++ Object Model Recovery + Method-Pivot autonomy (PROPOSAL, 2026-11-02)

Source: Owner addendum "GSD X self-improving program reconstruction compiler" (2026-11-02, pasted). Backup of the
inline plan. Approval surface = chat. After approval: copy into gen3 ASCENSION-PLAN.md as "Generation S11".

## 1. Reality Scan (measured 2026-11-02 19:48-20:05 UTC, GEX44 + laptop)

| Item | Measured | Source |
|---|---|---|
| Heads | t1 `6515f6b0`, gen3 `80c0703c`, live PP `24d117e2` | git |
| Official frontier | **1086/1797** (`counters.json` match_total 1086, `floor.json` certified 1086). FRONTIER_CHECK OK | evidence/frontier |
| CERTIFIED_CXX | 3 (S10b, K6 3/3). **Not in the frontier projection**: the 1089 is a coordinator union, not an official count | revalidation.json |
| Toolchain census | 940/1086 replayed: 752 UNDERDETERMINED, 188 IDENTIFIED c/sd8, 146 not reconstructable | census.json |
| Model spend | $331.03 / $471.10 → **$140.07 remaining** | master gate SPEND |
| H2 | manifest sha256 `922f214e…` unchanged, no `h2/` dir, no SEAL, UNSPENT. Caveat: the coordinator saw member names when it froze the manifest (no results); no worker ever did | sha256sum, K5' audit |
| Old H | 160 fns, cohort-exposed → dev/replay | H.json |
| r12 population | 139 (12 in old H, 5 C++-lane-seen, 122 universe → H2 20 + dev 102) | manifest |
| Positive-control blindness cause | `vcall-virtual@1` only matches a pad-and-function-pointer vtable struct; S9's 3 positives got theirs from model-recovered sources | ascension_s9_vcall_lane.py:1-59 |
| S10b token use | cost_mark 13.47M (5 epochs); transcript usage sum 39.5M | mission record |

Existing owners (EXTEND, do not duplicate):
- `shared_types` (S1): ONE struct entity per source global from the union of field offsets → the Class Layout Solver's seed.
- `d12_struct`: base-object identity (ARG/GLB/RET/FLD provenance, congruence tiers) → the this-pointer / receiver solver.
- `ksr_atlas`: receiver fields from target bytes, class candidates from call-site evidence → accessor/field facts.
- `m2c_proto`: every function's own signature in context → the Prototype Solver's carrier.
- `provenance_cxx`: vptr installs + delete flag; E1 "vtable data layout" is UNMEASURED only because split objects are text-only.
- `dol_elf_bridge`: DOL → ELF with `.data*` sections → **E1 becomes measurable**; vtables are readable.
- `ghidra_f3b/f3adj`: live Ghidra headless provider (evidence, never truth).
- `science` + `atoms` (WROS claims, typed edges, closure walker, invalidation) = **the Reconstruction IR**. No second graph.
- `tomography`, `compiler_causality`, `search*`, `permute`, `fixed_point`, `build_twin`, `cert_cxx`, `homology`, `ogws_donor`.
- PP runtime: `mission_policy.gate_question` (Owner classes), `blocker_compiler.py`, `gsd_mission.py checkpoint` (CHECKPOINT_STATES).

Root cause of the RESOLVE_BY_DEFAULT incident: `OWNER_CLASSES` (mission_policy.py:190-200) has no truth-contract
class. "Admit an sd8 variant into cert-cxx" matched nothing → RESOLVE_BY_DEFAULT. Iteration class 2: the plan assumed
a classifier property that did not exist.

## 2. Architecture (extend owners; new code is thin)

**Lane B — Object Model Recovery (t1, mission worker on GEX44)**
- B0 Reality census → `evidence/ascension/s11/om_census.json`: .data words that point into .text (vtable candidates),
  vptr installs (`provenance_cxx`), r12 callsites with slot offsets, Ghidra references. Upstream audit (live, version +
  license) recorded in `vault/registries/upstream-baselines.json`.
- B1 Global VTable Registry = WROS claims (`atoms.register`: `vtable`, `vtable_slot`, `vptr_install`, `vcall_site`),
  each with provenance + grade. A vtable needs ≥2 independent supports (a data table + a vptr install, or a data
  table + ≥2 consistent vcall sites); one support = candidate only.
- B2 Callsite Normal Form + Slot Solver: `lwz rX,0(this); lwz r12,OFF(rX); mtctr; bctrl` → (receiver base from
  `d12_struct`, slot = (OFF-8)/4, argument count from caller regs, return use). All callsites on one slot = one shared
  contract; the callee from the vtable entry gives the prototype through `m2c_proto`. Bidirectional, to fixed point.
- B3 Class Layout Solver = `shared_types` extended: class = vptr + virtual slots (from B1/B2) + field union (d12/ksr)
  + size hints from constructors (vptr install + init stores). Abstract type variables before names. Z3 stays DORMANT
  unless the union produces a measured conflict.
- B4 Structured skeleton: raw m2c + registry class → the pad-and-function-pointer form `vcall-virtual@1` already
  consumes → C++ source → targeted compiler-shape search (search/permute/regional, existing) → `cert_cxx` (@2,
  unchanged contract).
- Program IR vs Compiler-Shape IR: two predicate families in the same WROS (`program.*` vs `shape.*`); a
  PROGRAM_IR_PROVEN fact is never reopened by shape search.
- Frontier projection gains CERTIFIED_CXX as its own column; a function counts once (never 1086+3 by hand).

**Lane A — Method-Pivot autonomy (PP runtime, coordinator on the laptop → canary → GEX44)**
- A1 `OWNER_CLASSES += TRUTH_CONTRACT`: certification contract/variant admission, exactness/judge relaxation,
  held-out policy, evidence-accounting rules. The sd8 sentence is the regression case (red before the fix).
- A2 Method Pivot, **opt-in per mission** (`arm --pivot-autonomy`; the sweep and `gsd_mission` serve every mission on
  GEX44, so the default stays the current park): `checkpoint METHOD_PIVOT_REQUIRED|NEXT_PLAN_REQUIRED` with
  `--residual <file>` no longer parks for the Owner on such a mission. The sweep relaunches the worker with a PIVOT directive: read the residual + method graph
  (`evidence/.../method_graph.json`: route, outcome, cost), pick the next evidence-supported route, run it under shadow →
  canary. Every pivot proposal goes through `gate_question`; an Owner class still parks. Bounded: ≤3 consecutive
  pivots per mission without a new certificate or a passed positive control, then a real Owner boundary.
- A3 Held-out Consumption Law in code: the sealed runner refuses unless method_frozen + positive controls PASS +
  negative controls PASS + dev minimum met + no listed instrument blindness. UKDL Hard Rule.
- A4 Prompt debt: the instruction "pivot on method failure, do not ask the Owner" becomes A2 runtime behaviour;
  PD-PR2/3 are proved by S11's own first pivot without that text in the worker command.

## 3. Units, micro-commits, gates

| # | Unit | Repo | Gate (observed) |
|---|---|---|---|
| 0 | Plan into gen3; upstream registry; OM census | gen3/t1 | census written |
| A1 | TRUTH_CONTRACT class + regression | PP | test red on old code, green after; mutation |
| A2 | Pivot routing + method graph + bound | PP | MA-PR1..5 replays (S10b closeout = pivot without Owner; sd8 = Owner) |
| A3 | H2 consumption law | t1 + PP | runner refuses with a failing control (mutant) |
| A-dep | Canary on a throwaway mission, then ff the live GEX44 clone | GEX44 | MC/S9_WAIT/EPOCH suites green; 0 supervise_error |
| B1 | VTable Registry claims | t1 | ≥2-support rule; mutation: one-support vtable must stay candidate |
| B2 | Callsite NF + slot/prototype propagation | t1 | OM-PR4: one slot fact updates ≥2 callers |
| B3 | Class layout (shared_types ext) | t1 | OM-PR3; mutants: wrong vptr offset, wrong slot, fake ctor, wrong width → red |
| B4 | Skeleton → operator → search → cert_cxx | t1 | **OM-PR1**: the 3 positives from raw m2c, with the S9/S10b fixtures unreadable to the harness; **OM-PR2**: 2 near misses + non-C++ indirect-call (function-pointer table) negatives refuse |
| B5 | Dev transfer over dev 102 + old-H replay 160 | t1 | **OM-PR5**: ≥1 exact beyond the frozen S10b route; OM-PR6 no per-fn exception; OM-PR7 K6 replay of all CXX + frontier floor |
| B6 | Natural toolchain discriminators (from the 188 IDENTIFIED) | t1 | report-only; UNDERDETERMINED never collapsed |
| H2 | Preflight (A3) → sealed run by the coordinator → open after SEAL | t1 | predeclared minimum below |
| K | KV incidents, UKDL (deduped), CBR, Construction Return, maturity rescore | gen3/PP | master gate run |

H2 release (predeclared now): positive controls 3/3; every negative refuses; B5 dev ≥ 3 new CERTIFIED_CXX attributable
to the registry (attribution = the frozen S10b route refused the same fn); no open instrument-blindness note. Single
run, no repetition except a SEAL-less crash before any verdict row.

## 4. Budget (by causal class; cost_mark units, the unit the breaker judges)

| Class | Low | Central | High |
|---|---|---|---|
| OM CAPEX (B0-B4) | 15M | 25M | 40M |
| Compiler-search OPEX (B5) | 8M | 15M | 25M |
| Assurance (controls, mutants, red team, K6) | 4M | 6M | 10M |
| H2 sealed run | 0.5M | 1M | 2M |
| Runtime CAPEX, Lane A (coordinator) | 5M | 8M | 12M |
| KV/UKDL/CBR | 2M | 3M | 5M |
| **Total** | 35M | 58M | 94M |

- Mission authority **60M + 2×15M top-ups** (90M max). Coordinator ≤12M.
- Model: cap **$40** of the $140.07 remaining, through the lease, ≤$10/batch, ≤$8 per certified function. No new capital.
- Deterministic: ~20-60k compiles. Open/in-flight spend now: 0.
- Contingency = the second top-up; past it, one consolidated Owner boundary.

## 5. Stop / kill
- OM-PR1 not passed within 20M → Method Pivot (Ghidra structure provider route, then the cross-title ogws class
  route); after 3 pivots with no positive control → Owner boundary with the residual.
- Any H2 read before SEAL, any write to S9/S10/S10b evidence, any certificate failing a K6 replay → stop, closeout.
- Truth contract is unchanged: cert-cxx@2 as approved; exactness never relaxed.

## 6. Out of scope / dormant
Push. Changing cv1.FLAGS or certificates. SDA equivalence. Z3/cvc5, egglog, angr, Tree-sitter, Temporal/Ray/OTel:
DORMANT until a measured consumer exists (decision recorded in the upstream registry).
