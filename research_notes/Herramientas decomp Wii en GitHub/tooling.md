# GameCube/Wii (PowerPC + Metrowerks) Decompilation Tooling: Inventory as of 2026-11-09

Scope: tools that make extracting, splitting, decompiling and byte-matching functions from any GC/Wii game easier, ranked against our current pipeline. That pipeline is DTK, objdiff, mwcc, relink.py/lcf2ld.py, a handwritten mutation search, a `claude -p` fix loop and certifiers, applied to Wii Sports Tennis in SportsPackEP.dol. Of 1,797 Tennis functions, 1,198 are matched, 441 are NO_COMPILE and 158 are near-misses.
Method: ~37 tool calls. Repo pages, GitHub REST API (unauthenticated, via WebFetch; the GitHub MCP returned 401) and raw config files. Dates are from the API unless marked otherwise.

## Q0 (highest leverage, read first): an existing decomp of the same engine already exists

### Takeaway
`doldecomp/ogws` is an active matching decomp of Wii Sports (RSPE01, US Rev 1). It uses the same "Pack Project" (RP) engine, the same `SportsPack` precompiled header and a `-DPACK_SPORTS` define, and it carries a dedicated `RPTnsScene` (Tennis) progress category. Its headers and per-library compiler flags bear directly on both our 441 NO_COMPILE and our 158 near-miss residue.

### Cited Findings
- ogws: "WIP decompilation of Wii Sports". Target US Rev 1 (build 2007/07/05, SHA-1 `8bb422971b88b5551a37de98db69557df7b46637`), with Rev 0 also listed. License CC0-1.0. 1,468 commits, 184 stars. — [doldecomp/ogws](https://github.com/doldecomp/ogws)
- Last activity: 2026-10-25 "Match RPSysPlayerMgr::getSpeakerFlag (#175)"; 2026-10-15 "RPAudio Rev 0 configuration (#173)", "Reworked RPUtlRandom (#177)". — [GitHub API commits](https://api.github.com/repos/doldecomp/ogws/commits?per_page=3)
- Progress: "Wii Sports is 35.03% decompiled", 28.93% fully linked, code 3.47 MB. — [decomp.dev/doldecomp/ogws](https://decomp.dev/doldecomp/ogws)
- Library set and compiler per library, taken from `configure.py`:
  - NW4R (ut, ef, math, snd, g3d, lyt, db), EGG, Runtime.PPCEABI.H, RVL_SDK, RVLFaceLib, homebuttonMiniLib and RP all use `config.linker_version`. That resolves to "GC/3.0a5" for RSPE01_00 and "GC/3.0a5.2" for RSPE01_01.
  - Exceptions: MSL_C uses "GC/3.0a3", MetroTRK uses "GC/2.7", and `g3d_restev.cpp` uses "GC/3.0a5.2".
  - Source: [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- RP (game engine) flags: `cflags_base` + pedantic, `-DPACK_SPORTS -enc SJIS -inline deferred -fp_contract on -use_lmw_stmw on -str reuse,pool,readonly -i include/nw4r -ir include/egg -i include/Pack -prefix SportsPack.mch`. Other libraries use different flags:
  - NW4R uses `-fp_contract off -ipa file`.
  - EGG uses `-use_lmw_stmw on -str reuse,pool,readonly`.
  - RVL_SDK uses `-fp_contract off -ipa file`.
  - Source: [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- ogws defines these progress categories: nw4r, egg, sdk, rfl, hbm, kernel (RPKernel), system, graphics, audio, utility, sports (RPSportsCommon), **tennis (RPTnsScene)**, baseball (RPBsbScene), golf, boxing, bowling. Tool tags: dtk v1.7.1, objdiff v3.4.1, compilers 20250812, wibo 1.0.0-beta.5. — [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- Visible `src/Pack/` dirs: RPAudio, RPGraphics, RPKernel, RPSports, RPSystem, RPUtility. `RPSports/` shows RPBowScene and RPGolScene in the visible listing. The listing was truncated and no Tennis dir was visible. — [ogws src/Pack](https://github.com/doldecomp/ogws/tree/master/src/Pack), [RPSports](https://github.com/doldecomp/ogws/tree/master/src/Pack/RPSports)
- Contribution policy: LLM-assisted decompilation of **SDK** code is not accepted. LLM use is allowed for game code under restrictions. — [doldecomp/ogws](https://github.com/doldecomp/ogws)
- `kiwi515/ogws_info` provides:
  - `RSPE_r1.map` (Ghidra symbol map), `RSPE_r1.dmap` (Dolphin map) and `RSPE_r1.map.csv`, all for NTSC-U v1.01.
  - `RP/` documented engine headers.
  - No license is stated.
  - Source: [kiwi515/ogws_info](https://github.com/kiwi515/ogws_info)

### Inferences
- `-prefix SportsPack.mch` plus `-DPACK_SPORTS` strongly suggests our SportsPackEP.dol is a build of the same Pack Project engine.
  - This is unverified: we have not compared our DOL against RSPE01.
  - If so, ogws's `include/Pack`, `include/egg`, `include/nw4r` and RVL SDK headers are the most direct fix for the "missing types/headers" class in our 441 NO_COMPILE.
  - Matched ogws RP functions are probably byte-identical or near-identical twins of SportsPackEP functions. This should be confirmed by running coddog or a similarity search (see Q2).
- Near-miss hypothesis (158 functions): check that our flags match ogws's per-library flags. Mismatches in `-inline deferred`, `-fp_contract on/off`, `-use_lmw_stmw on`, `-str reuse,pool,readonly`, `-ipa file` and compiler build (GC/3.0a5 vs 3.0a5.2, which differ between Wii Sports Rev 0 and Rev 1) produce exactly the scheduling, register and FMA-contraction near-misses that mutation search cannot fix. A per-library flag mismatch would show up as a near-miss cluster by library.
- Licensing and etiquette: ogws is CC0, so reusing headers is legally clean. The project's no-LLM-for-SDK policy matters only if we upstream anything.
- Wii Sports Resort may not share the engine version. Treat ogws as a strong prior for the Wii Sports half and a weaker one for Resort.

### Gaps
- No per-category percentage was found for RPTnsScene (the decomp.dev page did not render the numbers). We do not know how much Tennis is already matched in ogws.
- Not verified: whether SportsPackEP.dol is a different region or build of the same code (e.g. a PAL or "Wii Sports + Wii Sports Resort" pack). Compare function hashes against RSPE01 Rev 1.

## Q1: Core toolchain (DTK, dtk-template, objdiff, decomp.me, wibo, compilers, compiler identification)

### Takeaway
DTK v1.8.4 and objdiff v3.8.3 are current and actively maintained. We are almost certainly on older tags (dtk-template itself pins dtk v1.8.3 and objdiff v3.6.1). decomp.me's compiler collection covers every GC/Wii mwcc build from GC/1.0 to Wii/1.7, and decomp.me is self-hostable via Docker. For compiler identification, use the `.comment` section where an object exists and per-library flag tables from sibling decomps where it does not.

### Cited Findings
- **decomp-toolkit (DTK)**: [encounter/decomp-toolkit](https://github.com/encounter/decomp-toolkit)
  - License: Apache-2.0/MIT, Rust, single binary.
  - Features:
    - function-boundary analysis
    - "built-in signature database to identify common Metrowerks and SDK functions and objects"
    - relocation rebuilding
    - object type/size estimation and string detection
    - split to relocatable objects, writing objects directly with no assembler
    - `ldscript.lcf` generation for mwldeppc
  - Commands:
    - `dol info/split/diff/apply/config`
    - `rel info/merge/make`
    - `elf disasm/fixup/elf2dol`
    - `dwarf dump` (DWARF 1.1 only)
    - `map entries/symbol` (CodeWarrior link maps)
    - `disc info/extract/convert/verify` (ISO/WIA/RVZ/WBFS/...)
    - `vfs ls/cp` (RARC/U8/WAD/Yaz0...)
    - `demangle`, `shasum`
- DTK latest release **v1.8.4 (2026-09-09)**: "Preserve REL14 relocation records in `rel make`" and "Correct array dimension ordering in `dwarf dump`". v1.8.2/1.8.3 (2026-03-02) fixed `-inline deferred` extab splitting and handling (#65, #108, #120, #132) and clamped jump-table sizes. — [DTK releases API](https://api.github.com/repos/encounter/decomp-toolkit/releases?per_page=3)
- DTK signature assets: about 110 `.yml` signatures covering RVL/Dolphin SDK (OS*, DVD*, NAND*, IPC/IOS/ISFS, EXI, GX, SI, VI, SC, ESP, RSO) and MetroTRK. No NW4R or EGG signatures were visible. — [DTK assets/signatures](https://github.com/encounter/decomp-toolkit/tree/main/assets/signatures)
- **objdiff**: [encounter/objdiff](https://github.com/encounter/objdiff), [objdiff releases API](https://api.github.com/repos/encounter/objdiff/releases?per_page=3)
  - License: Apache-2.0/MIT, 621 stars.
  - Features: whole-object function and data diff; CodeWarrior demangling; auto-rebuild via `objdiff.json`; progress reports that power decomp.dev; `objdiff-cli`; WASM API, objdiff-web and a VS Code extension (WIP).
  - Latest **v3.8.3 (2026-10-19)**:
    - "Improved MWCC class unique ID normalization".
    - The function diff view no longer rounds 99.995% up to 100.00%.
    - The GUI now indicates overridden config options.
  - v3.8.2 (2026-09-29): bad custom symbol mappings now warn instead of erroring.
- **dtk-template** (CC0-1.0): [encounter/dtk-template](https://github.com/encounter/dtk-template), [configure.py](https://raw.githubusercontent.com/encounter/dtk-template/main/configure.py)
  - Provides `configure.py` + ninja, symbols.txt/splits.txt, objdiff integration, decomp.dev progress and a CI template.
  - Docs: getting_started, dependencies, symbols, splits, github_actions, common_bss, comment_section.
  - Current pins: compilers_tag "20251118", dtk v1.8.3, objdiff v3.6.1, wibo 1.0.3, sjiswrap v1.2.2, binutils 2.42-2.
  - Base cflags: `-nodefaults -proc gekko -align powerpc -enum int -fp hardware -Cpp_exceptions off -O4,p -inline auto -maxerrors 1 -nosyspath -RTTI off -fp_contract on -str reuse -multibyte`.
  - Comment in the file: "For Wii compilers, replace with `-enc SJIS`".
- **`.comment` section / compiler identification**: [dtk-template docs/comment_section.md](https://raw.githubusercontent.com/encounter/dtk-template/main/docs/comment_section.md)
  - Each CodeWarrior object carries a "CodeWarrior" header.
  - Version byte at 0xB: 08 = GC 1.0+, 0A = GC 1.3.2+, 0B/0C = GC 2.7+, 0E/0F = GC 3.0a3+.
  - Compiler version bytes at 0xC–0xF: major.minor.patch.producer, e.g. "Version 2.3.3 build 144" is stored as `02 03 00 01`.
  - Other header bytes: pool-data flag at 0x10, float type at 0x11, quirk flags at 0x15.
  - Per-symbol entries hold alignment, visibility and active flags (export / force-active / pooled-data anchor).
  - dtk generates this section to reproduce the common-BSS inflation bug and to avoid deadstrip and object removal. The written version byte is set by `mw_comment_version`.
- **decomp.me compiler collection, GC/Wii (mwcc)**: [decompme/compilers values.yaml](https://raw.githubusercontent.com/decompme/compilers/main/values.yaml)

  | Generation | Labels (decomp.me id in parentheses) |
  |---|---|
  | GC/1.x | GC/1.0 (mwcc_233_144), 1.1 (233_159), 1.1p1, 1.2.5 (233_163), 1.2.5n, 1.2.5e, 1.3 (242_53), 1.3.2 (242_81), 1.3.2r |
  | GC/2.x | GC/2.0 (247_92), 2.0p1, 2.5 (247_105), 2.6 (247_107), 2.7 (247_108) |
  | GC/3.0 | GC/3.0a3 (41_51213), 3.0a3p1, 3.0a3.2 (41_60126), 3.0a3.3 (41_60209), 3.0a3.4 (42_60308), 3.0a5 (42_60422), 3.0a5.2 (41_60831) |
  | Wii | Wii/0x4201_127 (42_127), Wii/1.0RC1 (42_140), Wii/1.0a (42_142), Wii/1.0 (43_145), Wii/1.1 (43_151), Wii/1.3 (43_172), Wii/1.5 (43_188), Wii/1.6 (43_202), Wii/1.7 (43_213) |

  ProDG 3.5–3.9.3 is also listed. No GCC entries exist for gc_wii.
- **decomp.me** (MIT, Next.js + Django) is self-hostable: `docker compose up --build`, 4–6 GB RAM recommended. Compilers are fetched by the "cromper" service, which by default "processes all platforms". Individual platforms can be toggled with `ENABLE_<PLATFORM>_SUPPORT` or `compilers/download.py --platforms <name>`. gc_wii is not explicitly named in the doc. — [decomp.me](https://github.com/decompme/decomp.me), [docs/DOCKER.md](https://raw.githubusercontent.com/decompme/decomp.me/main/docs/DOCKER.md)
- **wibo** (decompals, MIT; embeds LGPL Wine CRT DLLs that can be disabled): [decompals/wibo](https://github.com/decompals/wibo)
  - "minimal, low-fuss wrapper that can run simple command-line 32-bit Windows binaries on Linux and macOS".
  - Used by decomp.me. Builds: i686 Linux static, plus experimental x86_64 and macOS (Rosetta).
- **Sibling flag tables**: zeldaret/ss (Skyward Sword, SOUE01, CC0) uses the same configure.py/ninja/objdiff/wibo stack and builds main.dol plus rels.arc. — [zeldaret/ss](https://github.com/zeldaret/ss)

### Inferences
- Compiler ID procedure for a stripped DOL, which has no `.comment`:
  1. Start from sibling decomps of the same SDK era. ogws uses GC/3.0a5(.2) for game, NW4R, EGG and SDK, GC/3.0a3 for MSL and GC/2.7 for TRK. Note that early Wii titles used "GC/3.0a5.x", not "Wii/1.x".
  2. Brute-force candidates by compiling already-matched functions across all 30 mwcc builds and flag variants, then scoring with objdiff.
  3. Check the RVL SDK `<< RVL_SDK - ... >>` build strings in the DOL. This step is unverified: WiiBrew confirms the strings exist and "contain build info", but I found no source tying a hex token in them to compiler build numbers. decomp.me's "Wii/0x4201_127" label shows the hex-build naming convention exists ([values.yaml](https://raw.githubusercontent.com/decompme/compilers/main/values.yaml), [WiiBrew SDK](https://wiibrew.org/wiki/SDK)).
- Upgrade DTK to v1.8.4 and objdiff to v3.8.3 (or at least v3.8.x):
  - The `-inline deferred` extab fixes in DTK 1.8.2/1.8.3 matter because Wii Sports RP code is built with `-inline deferred`.
  - objdiff 3.8.3 stops reporting 99.995% as 100%, which can matter for certifiers that trust the displayed percentage.

### Gaps
- No primary-source table maps "Wii/1.x" builds to specific retail titles. Which titles use which is community knowledge (decomp.dev Discord) that I did not access.
- decomp.me's own compilers.py path returned 404 (repo restructured); the list above comes from `decompme/compilers/values.yaml`.

## Q2: Matching helpers (permuter, m2c, asm-differ, similarity finders)

### Takeaway
decomp-permuter supports PowerPC/mwcc and is actively getting new passes (Oct 2026). m2c supports ppc/mwcc and is maintained. The biggest under-used lever for us is a similarity finder (coddog), because Melee-scale projects and the decomp.wtf autopilot get large batches of matches by reusing matched twins.

### Cited Findings
- **decomp-permuter**: [simonlindholm/decomp-permuter](https://github.com/simonlindholm/decomp-permuter), [README](https://raw.githubusercontent.com/simonlindholm/decomp-permuter/master/README.md)
  - MIT, 780 commits.
  - Supports "MIPS (compiled by IDO, possibly GCC), PowerPC, and ARM32". Ships `mwcceppc_compile_example.sh`. Weights live in `default_weights.toml` and "vary based on the targeted compiler"; they can be overridden in `settings.toml`.
  - Random mode (temps, types, same-line statements) and PERM macros (`PERM_GENERAL`, `PERM_VAR`, `PERM_LINESWAP`...).
  - Score 0 = match; stack diffs are ignored unless `--stack-diffs` is set. `-j` gives parallel runs.
  - permuter@home is distributed, needs Docker and does not work on native Windows (WSL works).
- Permuter activity: 2026-10-06 "Add a pass to reverse if/else blocks (#215)"; 2026-09-07 "Add a pass to remove/merge two variables (#212)". — [permuter commits API](https://api.github.com/repos/simonlindholm/decomp-permuter/commits?per_page=3)
- Community note: "some weights … appear to be custom for the mwcc". A Melee skill uses `compiler_type = "mwcc"` with devkitPPC objdump and a `perm_reorder_decls` override. These are secondary sources and unverified against code. — search summary of [smithery decomp-permuter skill](https://smithery.ai/skills/itsgrimetime/decomp-permuter) (page 404 on fetch) and [magic-decomp](https://github.com/stephenjayakar/magic-decomp)
- **m2c**: [matt-kempster/m2c](https://github.com/matt-kempster/m2c), [m2c commits API](https://api.github.com/repos/matt-kempster/m2c/commits?per_page=3)
  - GPL-3.0, 1,488 commits.
  - Targets MIPS, ARM, `ppc` and SuperH, with mwcc as a compiler option. Target format is platform-compiler-language, e.g. ppc-mwcc-c++ by pattern (example not shown).
  - `--context` type headers; struct-field inference (`--no-unk-inference` to disable); `_m2c_stack_<fn>` stack structs.
  - Self-described as producing "suboptimal code (especially for loops)".
  - Last commits 2026-10-22 and 2026-09-20 (Simon Lindholm).
- **coddog** (ethteck): finds similar or matched functions via bounded Levenshtein distance over opcode sequences. Supports a similarity threshold (`-t 0.7`), clustering, and experimental `compare2`/`compare-n` cross-binary comparison and submatch. Reads `decomp.yaml` (decomp_settings). PPC support was not verified. — [ecosyste.ms coddog](https://awesome.ecosyste.ms/projects/github.com%2Fethteck%2Fcoddog), [Chris Lewis blog](https://blog.chrislewis.au/the-long-tail-of-llm-assisted-decompilation/)
- Chris Lewis (N64, Snowboard Kids 2, 2026-02-16):
  - Embedding neighbours and coddog "pick different top candidates in 90.6% of cases", so he uses both.
  - Similarity-ordered scheduling beat difficulty ordering.
  - He **removed the permuter** because of "overfitted code", "doom loops and token burn".
  - Source: [blog.chrislewis.au](https://blog.chrislewis.au/the-long-tail-of-llm-assisted-decompilation/)
- **asm-differ** (Simon Lindholm) is used as the scorer in magic-decomp's mwcc loop. — [magic-decomp](https://github.com/stephenjayakar/magic-decomp)

### Inferences
- Our handwritten mutation operators (register order, declaration order, inline/const, field widths) overlap the permuter's pass set. The permuter adds operators we lack: if/else reversal, variable merge/split, line swaps and type changes. A side-by-side benchmark on our 158 near-misses is cheap.
- Lewis's experience suggests permuter output should feed the LLM as hints only, never be committed raw.
- Run coddog (or our own opcode-Levenshtein index) of SportsPackEP against ogws's matched objects to harvest twins before spending LLM budget.

### Gaps
- No mwcc-specific scheduler or register-allocator model tool was found. I found no source describing MWCC's scheduler internals.
- coddog's current repo location and PPC/DOL support were not confirmed: the GitHub URL under decompals 404'd, and the ecosyste.ms entry lists ethteck/coddog.

## Q3: Symbol and type recovery (signatures, maps, DWARF, Ghidra/IDA, header projects)

### Takeaway
For SDK libraries the practical stack is DTK's built-in signatures (SDK + TRK), then symbol maps and headers from sibling decomps (ogws_info map, ogws headers), then Ghidra with the GameCube loader to import maps. I found no FLIRT-style NW4R/EGG signature database. NW4R/EGG recovery comes from sibling-decomp headers and matched objects.

### Cited Findings
- DTK `dwarf dump` handles DWARF 1.1 only. `map entries/symbol` parses CodeWarrior link maps. `dol apply` applies symbols. — [DTK](https://github.com/encounter/decomp-toolkit)
- **Ghidra-GameCube-Loader** (Cuyler36, Apache-2.0, ~273 stars): [Ghidra-GameCube-Loader](https://github.com/Cuyler36/Ghidra-GameCube-Loader), [ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fcuyler36%2Fghidra-gamecube-loader), [commits API](https://api.github.com/repos/Cuyler36/Ghidra-GameCube-Loader/commits?per_page=2), [WiiBrew Ghidra](https://wiibrew.org/wiki/Ghidra)
  - Loads DOL, REL, apploader and RAM dumps, with optional symbol-map import, namespace creation and demangling.
  - Includes a paired-single language spec.
  - Last commit 2026-05-19, "Update to Ghidra 12.1" (SeekyCt).
  - Alternative language spec: aldelaro5/ghidra-gekko-broadway-lang, per WiiBrew.
- IDA: `jamchamb/ida-wii-loaders` exists (ecosyste.ms listing only). Activity and license were not verified. — [ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fjamchamb%2Fida-wii-loaders)
- Header and decomp projects for shared libraries:
  - ogws: RVL SDK, NW4R, EGG, RFL, HBM, MSL, Runtime, TRK and RP. See Q0.
  - zeldaret/ss: Wii, with EGG/NW4R expected but not confirmed on its page.
  - doldecomp/dolsdk2001: GC Dolphin SDK.
  - SeekyCt/spm-decomp: keeps SDK, NW4R and MSL out of scope with only partial headers.
  - NSMBW-Decomp docs: "EGG is written in C++ and is not available to third-party developers".
  - Sources: [ogws](https://github.com/doldecomp/ogws), [zeldaret/ss](https://github.com/zeldaret/ss), [spm-decomp](https://github.com/SeekyCt/spm-decomp/blob/master/README.md), [NSMBW-Decomp docs](https://nsmbw-community.github.io/NSMBW-Decomp/docs)
- Retail Wii Sports symbol map: `RSPE_r1.map` from ogws_info (community-made from a Ghidra project, not a leaked retail map). — [ogws_info](https://github.com/kiwi515/ogws_info)

### Inferences
- The 441 NO_COMPILE are a "missing types/headers" problem, and the cheapest fix is importing ogws's `include/` tree: RVL SDK, NW4R (`include/nw4r`), EGG (`include/egg`) and Pack (`include/Pack`). Then build with ogws-identical include flags (`-i include/nw4r -ir include/egg -i include/Pack -prefix SportsPack.mch`). Also feed the same headers to m2c as `--context` and to the LLM loop.
- Map transfer: ogws's RSPE_r1 symbol names can be transferred to SportsPackEP by function hash or similarity (DTK signatures cannot do this for NW4R/EGG/RP).

### Gaps
- I found no published FLIRT/BSim-style signature DB for NW4R/EGG across games, and no retail-leaked map or DWARF for Wii Sports. I did not search for leaked-debug-build lists, which would need a separate pass.

## Q4: LLM-assisted matching decompilation (PPC/mwcc and general)

### Takeaway
Agentic LLM matching is now proven at scale on GC/Wii. decomp.wtf's MCP-based agent loop targets "CodeWarrior GC 1.0 through Wii 1.7", and Melee (GameCube, mwcc) reached 100% matched in Sept 2026, with AI tools reported as used near the end. The academic LLM4Decompile line does not cover PPC and is not useful for matching. Published, measured success rates exist only for N64 and GBA (Mizuchi: 74% average).

### Cited Findings
- **decomp.wtf** (Sam Wolfs, MIT, v0.10.6, ~549 stars): [i12bp8/decomp.wtf](https://github.com/i12bp8/decomp.wtf)
  - **Archived read-only on 2026-10-15**, citing community opposition to AI decompilation. Forks exist, e.g. [giveen/decomp.anything](https://github.com/giveen/decomp.anything).
  - Recommended platforms are GC/Wii and N64; Linux only, Windows via WSL2 is unstable.
  - Pipeline:
    - dtk finds functions and data and the app identifies the compiler.
    - Agents claim a function and receive asm, data refs, callers, an m2c draft and notes from earlier attempts.
    - Candidates are linked at the real address and compared with objdiff.
  - Agents get only its MCP tools (no shell), via `decomp mcp` from Claude Code, Codex and others.
  - Uses the permuter only for near-misses at ≥95%, plus a "look-alike finder".
  - Reported: autopilot "matched 762 functions in Mario Party 6 in 12 minutes by reusing identical code from matched twins". About 8 cents per small function. "cheaper models often stall on register allocation".
- **Mizuchi** (Macabeus): [Gambiconf post](https://gambiconf.substack.com/p/can-llms-really-do-matching-decompilation)
  - Plugin pipeline: prompt, Claude, compile, objdiff, retry.
  - Benchmark (2026-03-10) on 60 functions (30 GBA agbcc, 30 N64 IDO; **no GC/Wii**) with Claude Sonnet 4.6: **74% average match, 80% best run**.
  - m2c alone matched 4 per run on N64 and 0 on GBA. The permuter helped with 7 matches across 3 runs.
  - 88% of outcomes were deterministic across runs. "If not matched by the 3rd attempt, chance fell to roughly one-quarter."
  - Failure modes: Claude resubmitted identical code 49 times and claimed false matches when it could not run objdiff.
- **Melee (doldecomp/melee)**: [decomp.dev/doldecomp/melee](https://decomp.dev/doldecomp/melee), [xenospectrum](https://xenospectrum.com/en/decompilation-match-rate-melee/)
  - decomp.dev shows 100.00% matched and 100.00% fully linked.
  - A secondary article (2026-10-11) reports 19,828 functions, completed 2026-09-07 (PR #3409), with match rate rising 61.33% (Apr 2026), 84.47% (Aug), 92.92% (Sep 1).
  - The same article reports that two late PRs were "implemented and verified with Codex and Astra". It also says it could not establish what drove the final rush. This is unverified secondary reporting, and its model names could not be checked.
- Community Melee Claude skill drives a `melee-agent` CLI (claim functions, worktrees, scratches). This comes from secondary skill-registry listings and is unverified. — search results ([claudskills decomp-permuter](https://claudskills.com/skills/decomp-permuter/SKILL.md))
- Chris Lewis (N64): one-shot LLM decompilation took matched code from about 25% to 58%, then about 75%, then stalled. Functions over ~1,000 instructions and matrix/vector math were the hardest. Enforcement hooks blocked SHA1 edits and test skipping. — [blog](https://blog.chrislewis.au/the-long-tail-of-llm-assisted-decompilation/)
- LLM4Decompile: 1B–33B models trained on C and assembly, with "21%" re-executability on Decompile-Eval. No PowerPC in the found sources. — [arXiv 2403.05286](https://arxiv.org/abs/2403.05286v1)
- magic-decomp: mwcc + asm-differ + OpenAI loop. "o1-preview … still did not reach a solution". — [magic-decomp](https://github.com/stephenjayakar/magic-decomp)

### Inferences
- Our `claude -p` loop is architecturally the same as decomp.wtf and Mizuchi. Their documented advantages we could copy:
  1. Twin reuse before LLM (decomp.wtf autopilot).
  2. Giving the agent an objdiff tool so it cannot claim false matches (Mizuchi's failure mode).
  3. Similarity-ordered scheduling (Lewis).
  4. Permuter only for ≥95% near-misses.
  5. Hard stop after about 3 non-improving attempts, given the ~25% late-success rate.
- decomp.wtf's archived source (MIT) is the closest reference implementation for GC/Wii agentic matching and can be read or forked.

### Gaps
- No published per-function success rate exists for LLM matching on mwcc/PPC specifically. The Melee AI share is not quantified.

## Q5: Which tool removes a manual step or explains our residue

### Takeaway
Ranked by expected leverage on 441 NO_COMPILE and 158 near-misses: (1) ogws headers, flags and symbol map; (2) a per-library flag and compiler audit against ogws, to fix near-misses; (3) twin harvesting with coddog or similarity against ogws plus DTK v1.8.4 `-inline deferred` fixes; (4) permuter as a near-miss operator source; (5) decomp.wtf patterns for the agent loop; (6) Ghidra loader plus map import for exploration only.

### Cited Findings
- See Q0–Q4. Sources: [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py), [ogws_info](https://github.com/kiwi515/ogws_info), [DTK releases](https://api.github.com/repos/encounter/decomp-toolkit/releases?per_page=3), [permuter commits](https://api.github.com/repos/simonlindholm/decomp-permuter/commits?per_page=3), [decomp.wtf](https://github.com/i12bp8/decomp.wtf)

### Inferences
| Tool | Replaces manual step? | Explains 441 NO_COMPILE? | Explains 158 near-miss? |
|---|---|---|---|
| ogws `include/` (RP/EGG/NW4R/RVL) | Yes: hand-written type stubs | **Likely, main cause** | Partially (wrong field widths/types) |
| ogws per-lib flags + GC/3.0a5(.2) | Yes: compiler/flag guessing | No | **Likely** (`-inline deferred`, `-fp_contract`, `-ipa file`, `lmw_stmw`, pooled strings) |
| ogws_info RSPE_r1.map | Yes: naming | Indirectly (names imply types) | No |
| coddog/similarity vs ogws | Yes: re-deriving twins | Indirectly | Yes, if a twin matches |
| DTK v1.8.4 | No | No | Possibly (`-inline deferred` extab/split bugs fixed) |
| objdiff v3.8.3 | No | No | Avoids false "100%" at 99.995% |
| decomp-permuter (mwcc) | Partly (our mutation engine) | No | Yes (extra operators) |
| m2c `--context` | Draft generation | Better drafts once headers exist | No |
| decomp.wtf (archived) | Loop design reference | No | Via its ≥95% permuter stage |
| Ghidra GC loader | Exploration | No | No |

### Gaps
- None of these rankings has been measured on our residue yet. Each is a hypothesis to test, e.g. rebuild the 158 near-misses with ogws RP flags and count flips.
