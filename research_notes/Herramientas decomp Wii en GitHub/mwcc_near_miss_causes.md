# MWCC (GameCube/Wii) near-miss causes, fixes, and compile-in-context failures

Scope: why decompiled C/C++ fails to byte-match under Metrowerks CodeWarrior (mwcceppc) on GC/Wii, and what matching projects do about it. Target use: Wii Sports Tennis residue (158 compile-but-<100% functions, 441 non-compiling functions). Already known, not re-researched: ogws flags (GC/3.0a5 / 3.0a5.2; RP `-inline deferred -fp_contract on -use_lmw_stmw on -str reuse,pool,readonly -enc SJIS`; NW4R/SDK `-fp_contract off -ipa file`), permuter PPC support, decomp.wtf archived.

Research date 2026-11-09. Source quality warning: almost no official Metrowerks documentation was found. Most specifics come from (a) tool READMEs (mwcc-debugger, decomp-permuter, m2c), (b) community reverse-engineering notes of the allocator, and (c) individual decomp-project PRs (many 2026 projects are AI-assisted; treat single-PR claims as E1-E2 hypotheses). Several primary docs I tried were unavailable (Prime git.axiodl.com returned 502; ogws `docs/contributing.md`, zeldaret/ss `docs/`, doldecomp/mkw `docs/` returned 404 at the guessed paths).

## Q1. MWCC-specific near-miss causes and fixes (symptom -> cause -> fix)

### Takeaway
Register-allocation (regswap) and scheduling diffs dominate the hard tail. The allocator is Chaitin-style: it colours virtual registers by vreg-number "levels", gives volatile r0/r3-r12 first, and only then takes saved registers from r31 down. So the fix is to change which values exist and how long they live, not just to reorder declarations. Cheap classes are per-function `#pragma` toggles, inline-shape recovery, emission order under `-inline deferred`, and missing `use_lmw_stmw`. The expensive classes are .sdata2 literal order, switch jump-table placement, and weak-inline placement, because these depend on the whole TU or on its neighbours.

### Cited Findings

**Register allocation (regswaps)**
- MWCC uses Chaitin's algorithm. Vregs are numbered above 32. Phase 1 builds a reversed priority list in "levels": a variable with fewer remaining neighbours than free registers (about 28 of 29 GPRs) is removed, and when none qualifies, the lowest adjusted-cost variable is chosen to spill. Phase 2 assigns from highest to lowest priority. Each variable gets the lowest free register, preferring r0, r3-r12 and saved registers already in use, and otherwise a new saved register starting at r31. Any spill reruns the whole allocation. — [cadmic/mwcc-debugger README](https://github.com/cadmic/mwcc-debugger)
- Coalescing: an `mr` between non-neighbouring vregs merges them, but coalesced variables still count as neighbours. Adding coalesced variables is therefore a lever for moving another variable's level. — [mwcc-debugger](https://github.com/cadmic/mwcc-debugger)
- Recommended fixes: walk the assigned-variable dump from the top to the first divergence from the target. Then change the source structure: turn a real local into a compiler temp (or the reverse), move code into or out of inline functions, or add or remove neighbours. Map vregs to source using the `before-regalloc` PCode dump, and add `-sym on` for line numbers. — [mwcc-debugger](https://github.com/cadmic/mwcc-debugger)
- mwcc-debugger only supports GC/1.1 ("usually good enough for GC/1.0 - GC/1.2.5") and GC/2.6 ("usually good enough for GC/1.3.2 - GC/2.7"). There is **no 3.0a5 / Wii support**, which matters for Tennis. — [mwcc-debugger](https://github.com/cadmic/mwcc-debugger); restated in [universal-modder PR #275](https://github.com/rehan-remade/universal-modder/pull/275)
- Recovered allocator model: vreg IDs start at 32 and do **not** encode declaration order. They are changed by optimizer transforms, scheduler order, expression shape, inlining, volatile objects, address-taking and pragmas. The simplifier scans upward from vreg 32 and pushes to the head of the list, so colouring order is often reversed. Spill choice minimizes cost/degree, with ties going to the highest vreg, where cost = flow weight × (2·uses + defs). The normal GPR preference is r0, r3-r12, with fallback r31→r14. FPRs go f0-f13, with fallback f31→f14. Values live across a call conflict with the 11 volatile GPRs or 14 volatile FPRs, which leaves 18 non-volatile GPRs. Address-taken or volatile objects get stack homes. Peephole and scheduling can reorder instructions after allocation. — [stephenjayakar/melee-mwcc-register-skill allocator-rules.md](https://github.com/stephenjayakar/melee-mwcc-register-skill/blob/main/references/allocator-rules.md) (community model, recovered against Melee GC/1.2.5n)
- Conflict on declaration order: a tutorial teaches "earlier declaration gets the higher saved register (r31 before r30); swap declarations to swap registers" — [Decomp Academy lesson](https://decomp-academy.dev/courses/gamecube-c/lesson/abi-declaration-order) (GC/2.0). This is contradicted as a *general* rule by the allocator notes ("vreg ids do not encode lexical declaration order") — [allocator-rules.md](https://github.com/stephenjayakar/melee-mwcc-register-skill/blob/main/references/allocator-rules.md). Reverse-declaration-order locals were seen in only one function on Wii/0x4201_127 — [PR #275](https://github.com/rehan-remade/universal-modder/pull/275).
- Lifetime-split lever (Wii compiler, MKW): a split only recolours when the value is non-rematerializable and the copy's live range overlaps. Splitting constants is folded away, and `&x` reliably forces the split. The "sub-address temp" form (`p3 = lbl + 3; pe = p3 - 3;`) turns a value into a compiler temp, which receives the pool register r30. Case `KartState::updateCollisions`: 86.99% → 93.44% → 97.73%, with a "ladder up to 99.76%". The remainder at that point was 23 structural slots and 38 register-only sites. — [universal-modder PR #275](https://github.com/rehan-remade/universal-modder/pull/275) (single-project field notes)
- decomp.me naming: dtk `Wii/0x4201_127` = decomp.me `mwcc_42_142`. MKW config sets `mw_comment_version: 14`. — [PR #275](https://github.com/rehan-remade/universal-modder/pull/275)
- SMS project tips: reconstructing the correct inline calls "is crucial". UNUSED functions from the MAP often need reconstructing because their inlined bodies shape caller codegen. Treat expression decomposition as a search dimension: fully inlined arithmetic first, then temporaries, then varied grouping/order including compound assignments (`c0 -= ...`). Reference-alias locals "frequently harm matching", so use them only when the target shows them. — [doldecomp/sms docs/AGENT_MATCHING_TIPS.md commit](https://github.com/doldecomp/sms/commit/6a8600bc70bb9d6ac3fd2840c6faa16029c9a442)
- Concrete regswap/copy fixes in a GC project's 72-function near-miss batch (all at 95-99.9%): keep a null-checked call result in a separate variable; reuse the parameter as the temporary; add `__restrict` to matrix/vector pointers; write self-recursive functions plainly because "MWCC inlines them into themselves"; use inline getters to fix operand order. — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)

**Instruction scheduling / `-O4,p`**
- `-O4,p` enables instruction scheduling. Registers are assigned after the order is fixed, so a schedule change also changes register numbers. An unscheduled target is matched with `#pragma scheduling off` around the function, not by rewriting C. — [Decomp Academy: scheduling](https://decomp-academy.dev/courses/gamecube-c/lesson/optimization-scheduling) (tutorial site graded by real GC/2.0). It does not cover `-O4,s`, so the meaning of `,s` was not verified.
- The peephole pass does "dot-form merging" (e.g. `and` + `cmpwi` → `and.`), per the lesson title "The Peephole Optimizer: Dot-Form Merging". — [Decomp Academy](https://decomp-academy.dev/courses/gamecube-c/lesson/optimization-scheduling) (title only, body not read)

**Per-function pragmas (cheap fixes)**
- `#pragma opt_propagation off` (function-scoped) reproduces a "zero-then-assign" family. `#pragma optimization_level 1` fixes an `li/mr` loop start. `#pragma opt_common_subs off` fixed another function. `#pragma use_lmw_stmw on` is added where the unit flags lack it. — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)
- One function matched byte-for-byte only with `#pragma optimization_level 2` plus `#pragma opt_common_subs off`. The author notes "Neither pragma is in the source", which is the fakematch risk. — [pokebw2 issue #149 (via search snippet)](https://github.com/fuddlesworth/pokebw2/issues/149) (DS mwcc, not GC; analogous)
- Flag sweeps across units found little, because file-scope `optimization_level` pragmas override `-O` and a unit-level sweep cannot see unmatched functions. Only one near-miss moved, and it was already a function-scoped pragma. — [Persona4 commit 6b16b59](https://github.com/Raikaru/Persona4-Decompilation/commit/6b16b59c4ef41c870f78796026fa2d4cac68548e) (PS2 mwcc; analogous)

**lmw/stmw**
- With `use_lmw_stmw`, about 5+ contiguous saved GPRs become `stmw`/`lmw`, while FPR saves stay individual. Contiguous non-volatile GPR use therefore changes the prologue/epilogue shape. — [allocator-rules.md](https://github.com/stephenjayakar/melee-mwcc-register-skill/blob/main/references/allocator-rules.md)

**`-inline deferred` and emission order**
- Several independent projects report that under `-inline deferred` (or `auto,deferred`) MWCC emits a TU's functions **in reverse source order**. The fix is to define functions in reverse address order. In mssb-decomp, reordering fixed the .rodata/.data layout and every function still matched. — [mssb-decomp PR #9](https://github.com/nlopez99/mssb-decomp/pull/9); [socom2-decomp README](https://github.com/DabDavis/socom2-decomp) (PS2, notes "definition order does not change what inlines" under deferred); [mkgp2-decomp PR #1878](https://github.com/naari3/mkgp2-decomp/pull/1878) (text and extab reversed, .rodata stays in parse order); [sonicheroes PR #116](https://github.com/Jovinull/sonicheroes/pull/116)
- One dissent: a unit's DWARF evidence could not distinguish deferred from non-deferred. — [n100f PR #10](https://github.com/mitsevox/n100f/pull/10)
- .bss is laid out in reverse declaration order within a TU (one project). — [sonicheroes PR (search snippet)](https://github.com/Jovinull/sonicheroes/pull/621)

**Float constants (.sdata2 `@NNN` literals)**
- No documented MWCC ordering rule was found. Observed: (a) marking a static helper `inline` removes its standalone copy and *reorders* .sdata2 — [shadow-decomp issue #969](https://github.com/dev-camo/shadow-decomp/issues/969); (b) header-defined inline helpers restored original literal order in one unit, but not for every caller — [shadow-decomp PR #1008](https://github.com/dev-camo/shadow-decomp/pull/1008); (c) a unit left NonMatching only because of reversed float pool order — [pso-decomp PR #216](https://github.com/matthewlewisnewton/pso-decomp/pull/216); (d) padding words between .sdata2 blocks come from the linker 8-aligning the next file, not from MWCC.
- Super Mario Galaxy (Wii) team theory: float order comes from a common header that many TUs included. Fix: a shared ".sdata2 order prefix" header emulating it (`SData2Order.hpp`), which removed many dummy functions. A PCH could not reproduce it ("PCH limitations"), and the PR "doesn't fix all sdata2 ordering issues". — [Petari PR #2124](https://github.com/SMGCommunity/Petari/pull/2124)
- Using the compiler's local literal names (`@29`, `@30`) in splits so symbols match. — [shadow-decomp PR #205](https://github.com/dev-camo/shadow-decomp/pull/205)

**Switch jump tables**
- "The code was identical, only the jump table differed" (globals shifted by one). Jump tables starting at 4 mod 8 were fixed by moving class vtables into the units that use them. Case order in source was changed to reproduce the table. Some units remain blocked because their jump table follows a neighbour's, so they need merging with undecompiled neighbours. — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)
- In the matching decompilation of mwcceppc itself, generated switch tables are "the most common blocker" and are often left nonmatching. — [Cuyler36/mwcc README](https://github.com/Cuyler36/mwcc) (this concerns compiling the compiler's x86 code, so the analogy is indirect)

**C++: weak inlines, vtables, RTTI**
- When a header inline is not inlined, MWCC emits a weak copy. In one retail unit the copies sit at the end of the unit before `__sinit`, and "No source order, compiler version (GC/2.6 to Wii/1.3), -inline/-ipa mode or pragma tried reproduces retail's placement." — [humboldt123/brawl PR #494 / #592 (search snippet)](https://github.com/humboldt123/brawl/pull/494). Another note: a weak copy is emitted at its definition point relative to its first non-inlined use, and the linker keeps the first copy in link order. — search snippets from [pbr-decomp PR #35](https://github.com/pbr-ret/pbr-decomp/pull/35)
- Vtables/RTTI are emitted to .data in **reverse class-definition order** (not use order). A plain class's vtable is emitted only when all its non-pure virtuals are defined. — [mscharged-decomp PR #18](https://github.com/yannicksuter/mscharged-decomp/pull/18); [shadow-decomp issue #832](https://github.com/dev-camo/shadow-decomp/issues/832) (search snippets)

**Inline asm / irreducible functions**
- A function using `lmw`, `psq_lx` and `mtcrf` was kept as an asm function and its unit stayed NonMatching C. — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)

**Profile/peephole compiler quirk ("frank")**
- `frank.py` ("mwcc frankenstein experiment") splices two objects. It takes the header and trailer of a vanilla compile, and the code bytes of a *profile-enabled* compile with the `48000001 60000000` pair (`bl` to the next instruction + `nop`, i.e. the profiler hook) stripped. It asserts that the end-of-code offsets agree. — [ethteck gist](https://gist.github.com/ethteck/defd062e67a59951909ad264d1e63dfb). Metroid Prime used it as an optional `--frank` mode with a "1.2.5e" profile compiler, later replaced by `franklite.py` — [PrimeDecomp commit (search snippet; page 502 on fetch)](https://git.axiodl.com/PrimeDecomp/prime/commit/5bc8675e2c8dffaa60272cedbf95727ba01327d4). Unverified inference: it emulates games shipped with code built with `-pg` profiling (scheduling/epilogue shape differs) but with the hook calls removed. This is a GC/1.x-era phenomenon, and no evidence links it to Wii Sports.
- GC/1.2.5n is "1.2.5 with Ninji's patch", "a derived patch, not a historical compiler release", used for Melee (decomp.me preset "2.3.3 build 163"). — [Cuyler36/mwcc](https://github.com/Cuyler36/mwcc); [rayanht/mwcc commit](https://github.com/rayanht/mwcc/commit/92f893fbcbb23d9833be5fc24ac9e069090f8729); [decomp.me Melee preset](https://www.decomp.me/preset/63)

**Compiler-version differences**
- One user's test: 3.0a3 and 3.0a5.2 emit identical `clrlwi/rlwinm + lis/addi` for mask idioms across -O0..O4, and no obtainable mwcceppc emits `andi.` there. — [re4-research issue #31](https://github.com/emoose/re4-research/issues/31) (single tester)
- Matching decompilations of mwcceppc itself exist (rayanht/mwcc, Cuyler36 fork targeting GC 3.0a5.2 "port in progress"; zcanann/mwcc-rs byte-exact Rust reimplementation). They are the most promising future source of authoritative version-diff knowledge, but none publishes a codegen-diff table yet. — [Cuyler36/mwcc](https://github.com/Cuyler36/mwcc); [zcanann/mwcc-rs](https://github.com/zcanann/mwcc-rs)

### Inferences
- Tennis is built with GC/3.0a5.x, so mwcc-debugger cannot be pointed at it directly. Its README suggests trying "a similar one", GC/2.6, and treating the result as approximate.
- `-inline deferred` is in the RP flags. Any Tennis TU whose function order is the reverse of the address order is expected, so it is not a mismatch cause. If a TU's functions are written in address order, .text order and the data order that follows from it will be wrong even when each function matches.
- Because `fp_contract on` is RP-only and NW4R/SDK use `off`, an fmadds-vs-fmuls+fadds diff in a Tennis function usually means the file is in the wrong flag group, or the expression was written as two statements (contraction only applies within an expression). This is an inference: no source was found on MWCC's contraction granularity.

### Gaps
- No primary/official source for: the exact semantics of `-O4,s` vs `,p`; `#pragma peephole off` use in GC/Wii decomps; `-str reuse,pool` string-pool ordering rules; MWCC FMA contraction granularity; loop-unrolling thresholds; GC/3.0a3 vs 3.0a5 vs 3.0a5.2 vs Wii/1.x codegen diffs. Searches returned nothing authoritative.
- Melee "frank" use: could not confirm whether current doldecomp/melee still uses it.

## Q2. What makes code fail to COMPILE in context, and how projects generate type context

### Takeaway
Projects do not hand-assemble headers per function. They generate a context by recursively inlining a TU's `#include`s (dtk-template `tools/decompctx.py` → `.ctx` / `ctx.c`) and feed that to decomp.me and m2c `--context`. Unknown struct space is declared as `unk_`-prefixed `char` arrays (or `UNK_`/`M2C_UNK` types), which m2c can fill by inference. m2c's `--valid-syntax` mode emits `M2C_FIELD(expr, type_ptr, offset)` macros so output compiles even without full types.

### Cited Findings
- `decompctx.py` "Generates a *.ctx file, usable for 'Context' on https://decomp.me" (later version: a `ctx.c`). Usage: `python3 tools/decompctx.py src/file.cpp`. It recursively inlines `#include`s, respecting include guards. The TP version also searches Dolphin and MSL include dirs. `--relative` writes `<file>.ctx` next to the source, otherwise to a shared `context.ctx`. It can be wired into the build (outputs marked for `ninja -t cleandead`). — [dtk-template decompctx.py](https://git.axiodl.com/encounter/dtk-template/src/commit/09d8fba54f56c02333923663c2644aa9a27cf5de/tools/decompctx.py); [zeldaret/tp mirror](https://git.new.deadbsd.org/falso/tp/src/commit/0bde0ac354f75422e420dd84fce23be71882889b/tools/decompctx.py)
- Melee: "Think of the context as a giant header file which you then `#include` at the top of your file". Generated by `tools/m2ctx/m2ctx.py` locally, or pasted from the project's ctx.html into a decomp.me scratch with preset "Super Smash Bros. Melee". The initial m2c output (`temp_r31 = arg0->unk2C;`) is a starting point, and "the code doesn't have to be super-readable as we're trying to get 100% match rate first." — [melee getting_started.md](https://github.com/doldecomp/melee/blob/master/docs/getting_started.md)
- m2c: PPC target with compiler `mwcc` ("MetroWerks CodeWarrior toolchain (mwccecpp.exe)"), languages c/c++, and CodeWarrior C++ demangling. `--context` files are parsed and cached and can be passed multiple times. Struct unknown space is recognized as `char` arrays named `unk_*` or fields whose type starts with `UNK_`/`M2C_UNK`. Field inference is on by default (`--no-unk-inference` disables it) and does not work for structs with bitfields or unnamed unions. `--valid-syntax` output "is likely to directly compile without edits" and can go straight to the permuter. A stack struct `_m2c_stack_<fn>` in context names locals, and m2c errors if its size disagrees with the frame. — [m2c README](https://github.com/matt-kempster/m2c)
- `M2C_FIELD(expr, type_ptr, offset)` = `(*(type_ptr) ((s8*) (expr) + (offset)))`, from the header of macros m2c emits in "valid syntax" mode (Melee ships it as `m2c_macros.h`). — [Melee Doxygen m2c_macros.h](https://doldecomp.github.io/melee/m2c__macros_8h.html)
- decomp-permuter input needs one function's `.c`, the target `.o`, a compile `.sh` and settings. `PERM_IGNORE`/`PERM_PRETEND` handle code the parser cannot process. — [decomp-permuter README](https://github.com/simonlindholm/decomp-permuter)
- Missing-inline problem: UNUSED functions listed in the MAP must often be reconstructed from call-site patterns, because their inlined bodies shape caller codegen. — [sms AGENT_MATCHING_TIPS](https://github.com/doldecomp/sms/commit/6a8600bc70bb9d6ac3fd2840c6faa16029c9a442)
- ogws policy relevant to fixing headers: no leaked SDK source; retail-left debug info is allowed; "decompilation of SDK code created by or with the assistance of LLMs" is not accepted; LLM tools are permitted "for game code (Pack Project engine) only, with some restrictions". — [doldecomp/ogws README](https://github.com/doldecomp/ogws)

### Inferences
- The 441 non-compiling Tennis functions most likely fail because the scratch/TU lacks the project ctx (NW4R/RVL SDK/EGG types), not because each one is broken. Generating one `decompctx` ctx per Tennis TU and re-running m2c with `--context` plus `--valid-syntax` should convert most "unknown type/field" errors into `M2C_FIELD`/`unk_` accesses that compile. Those then join the near-miss queue, where proper struct recovery improves the match.
- Unknown structs: declare placeholders with `u8 unk_XX[N]` padding (m2c-inferable naming) instead of inventing field types, so later inference can refine them.
- Since ogws forbids LLM-assisted SDK decompilation, any automated fixing of Tennis residue that touches NW4R/RVL SDK TUs would be unacceptable upstream if contributed back to ogws.

### Gaps
- Could not read ogws `docs/contributing.md` (404 at the guessed path). Its rules on NONMATCHING/fakematch, `unk` naming and header layout are unknown.
- No source found quantifying what fraction of m2c output compiles with vs without context.

## Q3. Rules of thumb: cheap vs hopeless, NONMATCHING frequency

### Takeaway
Tool authors agree that reorderings and functional differences are cheap by hand, and that the permuter is for the late "regalloc only" tail. Across projects the recurring durable blockers are whole-TU data layout: .sdata2 literal order, jump-table placement and alignment, and weak-inline/vtable placement. A further blocker class is functions with features C cannot express (kept as asm). No project published a NONMATCHING rate.

### Cited Findings
- The permuter works best late, "when mostly regalloc changes remain". Reorderings and functional differences are "often easy to resolve by hand", and the scorer and randomizer handle them poorly. It is a complement to manual matching, not a replacement. Stack offsets are ignored unless `--stack-diffs` is passed. Weights are per compiler (`default_weights.toml`). — [decomp-permuter README](https://github.com/simonlindholm/decomp-permuter)
- A GC project lists its remaining near misses as "register-allocation or scheduling differences only" and treats them as out of scope for the round. Named blockers: jump-table data, units whose jump table follows a neighbour's, and asm-only functions (lmw/psq_lx/mtcrf). — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)
- A unit stays NonMatching purely because of reversed float pool order. — [pso-decomp PR #216](https://github.com/matthewlewisnewton/pso-decomp/pull/216)
- A weak-inline placement that no tried source order, version (GC/2.6–Wii/1.3), mode or pragma reproduces. — [brawl PR #494 snippet](https://github.com/humboldt123/brawl/pull/494)
- General (non-MWCC, LLVM) wisdom: regalloc-only diffs in equivalent-looking code usually mean the code is not truly equivalent (wrong variable used). — [botw README commit](https://git.new.deadbsd.org/falso/botw/commit/579b2c509d5322066736eacb5ceccc6b4edb9dec). MWCC tooling (mwcc-debugger's level/neighbour mechanics) shows MWCC is more sensitive to structure than this suggests, so apply it with caution.

### Inferences
- Suggested triage for the 158 Tennis near misses (inferred from the above):
  1. Check whether the diff is function order or data order rather than code. Under `-inline deferred`, reverse the TU's function order.
  2. Check the flags group (RP vs NW4R/SDK: `fp_contract`, `-ipa file`) and look for missing `use_lmw_stmw`.
  3. Try function-scoped pragmas (`scheduling off`, `opt_propagation off`, `opt_common_subs off`, `optimization_level N`). Flag each one as a possible fakematch.
  4. Recover inline helpers and getters (including UNUSED MAP entries).
  5. Make expression-shape and temp/lifetime edits (`&x` split, compiler-temp vs local).
  6. Run the permuter last on regalloc-only residue.
  7. Park .sdata2-order, jump-table and weak-placement residues as TU-level work. These cannot be fixed one function at a time.

### Gaps
- No project published a NONMATCHING fraction or a per-class success rate.

## Q4. Published statistics on near-miss % vs eventual match

### Takeaway
No systematic study exists. The only numbers are anecdotal trajectories and project-wide progress. objdiff's `fuzzy_match_percent` is the per-function metric everyone reports, but no source correlates a starting % with eventual success.

### Cited Findings
- objdiff report schema: `fuzzy_match_percent` = overall match percent including partially matched functions and data, both overall and per item. — [objdiff-core report.proto](https://docs.rs/crate/objdiff-core/2.3.3/source/protos/report.proto)
- Trajectory example (Wii compiler): 86.99 → 93.44 → 94.39 → 97.73%, with a notes ladder to 99.76% and no 100% reported. — [universal-modder PR #275](https://github.com/rehan-remade/universal-modder/pull/275)
- Batch example: 72 functions fixed from the 95–99.9% band in one PR (GC). Project-wide matched functions went from 7,139 to 7,351 of 10,159. — [hm-gc-decomp PR #2](https://github.com/link5669/hm-gc-decomp/pull/2)
- Melee match rate reportedly went from ~47% (Nov 2025) to ~84% (Aug 2026), with AI-assisted contributors in the final stretch. A "fully decompiled" claim rests on a Reddit post. — [Xenospectrum](https://xenospectrum.com/en/decompilation-match-rate-melee/); [Tom's Hardware](https://www.tomshardware.com/video-games/retro-gaming/super-smash-bros-melee-gets-fully-decompiled-after-over-six-years-of-effort-ambitious-and-technically-impressive-project-delivers-gamecube-classic-as-c-code) (secondary press, E1)

### Inferences
- A function at 99% held back by a TU-level cause (.sdata2 order, jump table, weak placement) can be harder to finish than one at 90% held back by expression shape. Raw % is therefore a poor predictor, and residues should be classified by diff *kind* (objdiff diff kinds: replace/insert/delete/arg-mismatch/reloc), not by %.

### Gaps
- No published dataset links initial fuzzy % to the eventual match or to time-to-match. This would need mining project git histories (objdiff report snapshots per commit on decomp.dev). Not attempted within the bound.
