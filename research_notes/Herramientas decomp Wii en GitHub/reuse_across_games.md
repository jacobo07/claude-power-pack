# Reusable byte-matched code across GameCube/Wii decomp projects (state: 2026-11-09)

Scope: which public decomps hold 1:1 matched library code that a new Wii target can import. The first target is Wii Sports (RSPE01/RSPP01). The second is Wii Sports Resort (RZTP01).
Method: GitHub READMEs, raw `configure.py`, decomp.dev project pages and their `.json` endpoint, and decomps.net. The GitHub MCP returned 401, so repos were read over the web.
Caveat: object counts taken from `configure.py` were tallied by a summarising model, so they are approximate (marked "~"). Numbers from decomp.dev `.json` are quoted exactly.

## 1. Is there a public decomp of Wii Sports / Wii Sports Resort?

### Takeaway
Yes, for Wii Sports. **doldecomp/ogws** (CC0-1.0) is active, targets RSPE01 Rev 1 (Rev 0 support is basic), and has its libraries largely matched: NW4R 96% of functions, RFL/HBM 100%, RVL SDK 57%, EGG 81%. Its game code (RP*Scene) is about 0%. I found no public decomp of Wii Sports Resort, and no PAL (RSPP01) support in ogws.

### Cited Findings
- ogws is "A work-in-progress decompilation of Wii Sports". The supported version is US Rev 1, SHA-1 `8bb422971b88b5551a37de98db69557df7b46637`. License CC0-1.0. 184 stars, 1,468 commits. — [doldecomp/ogws](https://github.com/doldecomp/ogws)
- ogws `configure.py` defines versions `RSPE01_00` and `RSPE01_01` (default). It pins dtk `v1.7.1`, objdiff-cli `v3.4.1`, and compilers tag `20250812`. Compilers: `GC/3.0a5.2` for most libraries in Rev 1 (`GC/3.0a5` for Rev 0), `GC/3.0a3` for MSL_C, `GC/2.7` for MetroTRK. No `Wii/x.x` compiler is used. — [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- Approximate object counts (Matching / NonMatching / Rev1-only):
  - NW4R ~159/~12/~20: ut 14, ef 12/9/10, math 4, snd 62, g3d 54, lyt 12/2/1, db 0/1.
  - EGG ~55/~25/~4.
  - RVL SDK ~156/~38/2. PAD, EXI and most OS and AX objects match. KPAD, WPAD, VI and most GX objects do not.
  - MSL_C 29/31. Runtime 7/2. MetroTRK 5/24. RVLFaceLib 3/0/12. homeButtonMiniLib 6/0. RP ~54/~185/~15.
  - Source: [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- decomp.dev headline for RSPE01_01: "35.03% decompiled", 28.93% fully linked. Code 3.47 MB, data 1.52 MB. Latest commit e5a4d36 "Match RPSysPlayerMgr::getSpeakerFlag (#175)". — [decomp.dev/doldecomp/ogws](https://decomp.dev/doldecomp/ogws)
- Exact per-category measures (bytes, functions):

  | Category | Code bytes | Matched bytes | Functions | Matched functions |
  |---|---|---|---|---|
  | All | 3,472,828 | 1,216,536 | 14,122 | 5,968 |
  | NW4R | 511,348 | 434,324 | 2,250 | 2,156 |
  | EGG | 188,072 | 125,752 | 851 | 686 |
  | RVL SDK | 755,708 | 391,932 | 2,870 | 1,640 |
  | RFL | 63,920 | 63,920 | 204 | 204 |
  | HBM | 46,800 | 46,800 | 132 | 132 |
  | RPKernel | 99,516 | 59,592 | 545 | 432 |
  | RPSystem | 51,244 | 43,812 | 353 | 326 |
  | RPGraphics | 56,940 | 31,524 | 369 | 258 |
  | RPAudio | 13,924 | 11,560 | 83 | 80 |
  | RPUtility | 78,432 | 1,816 | 446 | 7 |
  | RPSportsCommon | 293,136 | 0 | 1,197 | 0 |
  | RPTnsScene | 237,236 | 0 | 1,045 | 0 |
  | RPBsbScene | 261,184 | 0 | 1,270 | 0 |
  | RPGolScene | 235,952 | 216 | 994 | 3 |
  | RPBoxScene | 308,996 | 0 | 884 | 0 |
  | RPBowScene | 270,420 | 5,288 | 629 | 44 |

  Source: [decomp.dev ogws.json](https://decomp.dev/doldecomp/ogws.json)
- Last activity: commits on 2026-10-25 ("Match RPSysPlayerMgr::getSpeakerFlag"), 2026-10-15 ("RPAudio Rev 0 configuration", "Reworked RPUtlRandom"), and 2026-09-19 ("Basic US Rev 0 support, nw4r::db WIP, BTE partially split"). — [ogws commits](https://github.com/doldecomp/ogws/commits/master)
- ogws's AI policy: decompiled SDK code produced with LLM assistance "will not be accepted". LLMs are allowed for game code only, with restrictions. — [doldecomp/ogws](https://github.com/doldecomp/ogws)
- kiwi515/ogws_info provides a symbol map (NTSC-U v1.01) for Ghidra. — search result for [kiwi515/ogws_info](https://github.com/kiwi515/ogws_info) (not opened)
- decomps.net's Wii list (64 projects) has no Wii Sports Resort, Wii Party or Wii Menu entry. — [decomps.net Wii](https://decomps.net/?platform=wii). Searches for "Wii Sports Resort decompilation RZTE01" found nothing either.

### Inferences
- The function total that decomp.dev reports for RSPE01_01 (14,122) differs from the brief's 14,885 for SportsPackEP.dol. The brief's figure probably counts something else: a different revision/region (RSPP01), or dtk-detected functions that include data or padding. Reconcile before using either number as a denominator.
- The RP categories sum to 14,122 together with the library categories, so MSL_C/Runtime/TRK must be counted inside one of them, most likely "RVL SDK" (2,870 functions). Treat the SDK figure as "SDK + compiler runtime".
- For Wii Sports, about 76% of library functions (4,818 of 6,307) and about 70% of the RP engine core (Kernel+System+Graphics+Audio: 1,096 of 1,350) are already matched in ogws. The open work is the sport scenes and RPUtility/RPSportsCommon.
- The project's own repo is the import source. Wii Sports work should fork or follow ogws rather than rebuild it.

### Gaps
- PAL (RSPP01) support in ogws: not found. Whether RSPP01 shares RSPE01_01's SDK build (Apr 2007) or Rev 0's is unverified.
- No Wii Sports Resort decomp was found. "Absent from decomps.net and search" is not proof of absence; a private or Discord-only effort may exist.

## 2. Which projects contain matched shared libraries, and which versions?

### Takeaway
The useful donors form one family that shares Wii Sports's RP engine and early-2007 library builds: ogws, then Rhae (Wii Play), then Wii Fit Plus (veryfat-dungeon), which was adapted from ogws. Later-era donors, which fit Wii Sports Resort better, are Skyward Sword (NW4R/EGG matched, SDK 0%), Galaxy/Petari, Mario Kart Wii, Brawl, NSMBW and Pokémon Battle Revolution. Twilight Princess Wii (RZDE01_00) is the closest GameCube→Wii bridge for the SDK and runtime.

### Cited Findings
**Wii Play — akiramusic000/Rhae (CC0-1.0)**
- RHAE01_01 is 35.99% decompiled and 32.23% linked. Categories: NW4R, EGG, SDK Code, RFL, homeButtonMiniLib, RPKernel, RPSystem, RPGraphics, RPAudio, RPUtility. — [decomp.dev Rhae](https://decomp.dev/akiramusic000/Rhae)
- Measures: NW4R 507,112 bytes / 2,232 functions (2,137 matched). EGG 865 (669). SDK 2,131 (1,666). RFL **63,920 bytes, 204/204**. HBM **46,800 bytes, 132/132**. RPSystem 266 (142). — [decomp.dev Rhae.json](https://decomp.dev/akiramusic000/Rhae.json)
- Compilers: `GC/3.0a5.2` for NW4R, EGG, Runtime, RVL_SDK, RFL, HBM and RP. `GC/3.0a5` for two SDK files. `GC/3.0a3` for MSL_C. `GC/2.7` for TRK. These are the same as ogws Rev 1. — [Rhae configure.py](https://raw.githubusercontent.com/akiramusic000/Rhae/main/configure.py)
- 19 stars, 120 commits. — [Rhae](https://github.com/akiramusic000/Rhae)

**Wii Play — Nikman800/wiiplay (CC0-1.0, BTE Apache-2.0). UNVERIFIED claim.**
- It claims 487 of 491 game units and 636 of 637 library units match, and that the build reproduces `main.dol` byte for byte.
- It credits Rhae plus Petari, pik1wii, Forecast and bba-wd for libraries, and Petari's BTE.
- The README discloses that most code was written with Claude Code, Codex and GLM.
- The repo has 0 stars and 1 commit.
- Source: [Nikman800/wiiplay](https://github.com/Nikman800/wiiplay). This contradicts Rhae's 36% on decomp.dev, and I did not verify the claim (no decomp.dev page checked, single squashed commit).

**Wii Fit Plus — Tanline666/veryfat-dungeon (CC0-1.0)**
- Targets RFPE01 Rev 0. "Source files and included libraries are adapted from the Wii Sports project's work". 29 commits. — [veryfat-dungeon](https://github.com/Tanline666/veryfat-dungeon)

**Skyward Sword — zeldaret/ss (CC0-1.0, 227 stars)**
- SOUE01 is 28.02% decompiled. — [decomp.dev ss](https://decomp.dev/zeldaret/ss)
- Measures:
  - EGG 753 functions (699 matched)
  - NW4R 2,518 (2,162)
  - Compiler Runtime and Library 3,196 (3,029)
  - **Revolution SDK 2,285 (0)**
  - HBM 208 (0)
  - JSystem 710 (214)
  - Virtual Keyboard 1,145 (0)
  - THPPlayer 61 (0)
  - Source: [decomp.dev ss.json](https://decomp.dev/zeldaret/ss.json)
- Compilers: `Wii/1.5` for EGG, JSystem, MSL and Runtime; `Wii/1.3` for NW4R ("most seem to be around 1.2, snd is 1.6"); `Wii/1.6` for nw4r snd; `Wii/1.0` for RVL_SDK and HBM. The TRK flags are "copied from TP". — [ss configure.py](https://raw.githubusercontent.com/zeldaret/ss/main/configure.py)

**Super Mario Galaxy — SMGCommunity/Petari (CC0-1.0, ~1.3k stars)**
- RMGK01 is 100.00% decompiled and 68.79% linked. Categories: Game, JSystem, SDK, NW4R, RVLFaceLib, MSL_C, MetroTRK. — [decomp.dev Petari](https://decomp.dev/SMGCommunity/Petari)
- Its README says it "has sourced code and headers" from ogws, tp's JSystem, and doldecomp's bte. — [Petari](https://github.com/SMGCommunity/Petari)
- Compilers are mixed:
  - `GC/3.0a3`: most of the SDK, NW4R, JSystem, MSL and RFL
  - `GC/3.0a5.2`: SDK NET, WENC, OS and NWC24
  - `Wii/1.0`: KPAD for KOR only
  - NW4R: 23 of 29 objects match all versions; 6 match only JPN/KOR.
  - Source: [Petari configure.py](https://raw.githubusercontent.com/SMGCommunity/Petari/master/configure.py)
- Super Mario Galaxy 2 has its own project, SMGCommunity/Garigari. — [decomps.net](https://decomps.net/?platform=wii)

**Mario Kart Wii**
- doldecomp/mkw (CC0-1.0, 58 stars): RMCP01 is 5.78% decompiled. Categories: Game, SDK, NintendoWare (nw4r), EGG. — [decomp.dev mkw](https://decomp.dev/doldecomp/mkw), [doldecomp/mkw](https://github.com/doldecomp/mkw)
- snailspeed3/mkw, the riidefi/mkw lineage (CC0-1.0, 478 stars): RMCP01, no archive notice. — [snailspeed3/mkw](https://github.com/snailspeed3/mkw)

**Twilight Princess — zeldaret/tp (CC0-1.0, 2.1k stars)**
- GZ2E01 is 100.00% decompiled and 87.13% linked. The Wii builds (RZDE01_00, RZDE01_02, RZDP01, RZDJ01) come from the same codebase. — [decomp.dev tp](https://decomp.dev/zeldaret/tp), [zeldaret/tp](https://github.com/zeldaret/tp)
- RZDE01_00 is 47.06% decompiled and 0.71% linked. Categories include SDK and Third Party. — [decomp.dev tp RZDE01_00](https://decomp.dev/zeldaret/tp?version=RZDE01_00)

**Brawl — doldecomp/brawl (CC0-1.0)**
- RSBE01_02 is 1.73% decompiled. It has ~50 RVL SDK subcategories and NW4R ef/g3d/lyt/math/snd/ut. The latest commit is "NW4R header migration (no ef or g3d)". — [decomp.dev brawl](https://decomp.dev/doldecomp/brawl), [doldecomp/brawl](https://github.com/doldecomp/brawl)

**Other projects**
- NSMBW (SMNP01): 9.02% decompiled. — [decomp.dev NSMBW](https://decomp.dev/NSMBW-Community/NSMBW-Decomp)
- Super Paper Mario (EU0): 2.44%. — [decomp.dev spm](https://decomp.dev/SeekyCt/spm-decomp)
- Wii News Channel (hotlandsoftware/wii-news-channel) lists linked RVL SDK modules: OS, EXI, SI, DB, VI, MTX, GX, AX, AXFX, MEM, DSP, CX, NAND, SC, WENC, ESP, IPC, FS, PAD, BTE and VF. — search snippet for [wii-news-channel](https://github.com/hotlandsoftware/wii-news-channel) (not opened)
- Other matching Wii projects listed on decomps.net: Pokémon Battle Revolution (bgsamm/pbr-dtk), Big Brain Academy Wii Degree (vabold/bba-wd), New Play Control Pikmin 1 and 2 (projectPiki/pik1wii, pik2wii), Kirby's Epic Yarn, Rhythm Heaven Fever, Mario Party 8/9, Xenoblade, Rock Band 3, Mario Strikers Charged, PokéPark, Excite Truck, and others. — [decomps.net Wii](https://decomps.net/?platform=wii)

**Standalone library repos**
- kiwi515/open_rvl was an RVL SDK decomp targeting the Wii Sports build (`__MWCC__ == 0x4199_60831`). It was archived 2024-02-20 and states no license. — [open_rvl](https://github.com/kiwi515/open_rvl)
- I found no other standalone RVL/NW4R/EGG repo. decomps.net lists none. — [decomps.net](https://decomps.net/?platform=wii)

### Inferences
- **RFL and HBM are byte-identical builds between Wii Sports and Wii Play.** Both report 63,920 bytes / 204 functions and 46,800 bytes / 132 functions, and both are fully matched. NW4R is nearly identical (511,348 vs 507,112 bytes). The early EAD titles therefore share library builds, and a third early-EAD DOL is likely to match the same units directly. This is likely, not verified per target.
- **Compiler and version clusters**, and what they predict for reuse:
  - Wii Sports, Wii Play and early EAD titles: `GC/3.0a5.2`, 2007-era SDK.
  - Galaxy 1 (2007): mostly `GC/3.0a3`.
  - Skyward Sword (2011): `Wii/1.x`.
  - The same library source matches only when the library version and the compiler/flags match. SS's RVL SDK at 0% matched, against ogws's ~57%, illustrates that SDK reuse across eras is not free. This is inferred: SS may simply not have started its SDK.
- **For Wii Sports Resort (2009)**, the expected best donors are later-NW4R/EGG projects: SS, NSMBW, MKW, and Wii Fit Plus (adapted from ogws, but it is a 2009 title). Wii Sports Resort should also share the RP-engine lineage with Wii Sports, Wii Play and Wii Fit. That is unverified.

### Gaps
- I did not verify which exact NW4R or RVL SDK build strings Wii Sports Resort uses. Read the `<< RVL_SDK - ... build: ... >>` and NW4R version strings from the RZTP01 DOL to choose donors.
- I did not open the MKW, NSMBW, Brawl or PBR `configure.py` files for per-library matched counts and compiler versions.
- No per-library breakdown for Petari.

## 3. Which library versions match Wii Sports's era?

### Takeaway
The best version fit for Wii Sports is ogws itself, followed by its siblings Rhae and veryfat-dungeon. ogws's OS build string is `Apr 24 2007` (US Rev 1), and Rev 1 uses `GC/3.0a5.2`. Rev 0 (2006) uses `GC/3.0a5`, and some units in ogws match only in Rev 1.

### Cited Findings
- ogws `OS.c`: `"<< RVL_SDK - OS \trelease build: Apr 24 2007 11:50:47 (0x4199_60831) >>"`. — [ogws OS.c](https://raw.githubusercontent.com/doldecomp/ogws/master/src/revolution/OS/OS.c)
- ogws marks about 20 NW4R, 4 EGG, 2 SDK and 12 RFL objects as Matching only for RSPE01_01, not Rev 0. — [ogws configure.py](https://raw.githubusercontent.com/doldecomp/ogws/master/configure.py)
- When PBR imported nw4r::ut from ogws, it kept "only the later code in each conditional" of ogws's two-revision conditionals. — [pbr-decomp PR #38](https://github.com/pbr-ret/pbr-decomp/pull/38)

### Inferences
- The same game shows SDK and compiler differences between revisions (Rev 0 vs Rev 1). A different region or revision of Wii Sports (RSPP01) may need its own conditional branches.

### Gaps
- I found no source listing the RVL SDK and NW4R build dates for RSPP01 or RZTP01.

## 4. How do projects share code? Does decomp-toolkit apply signatures to a new DOL?

### Takeaway
Projects share code by **copying source files**, then adapting headers, names and flags, then renaming in `symbols.txt` and linking. I found no shared submodule or package. decomp-toolkit has a **built-in, compiled-in** signature database of about 135 functions: boot/OS init, DVD/NAND/IPC init, TRK, printf family and a few runtime functions. It has **no user-supplied signature mechanism** and no cross-DOL symbol transfer. NW4R, EGG and most of the SDK cannot be auto-named by dtk.

### Cited Findings
- PBR PR #38 (opened 2026-10-30, merged 2026-11-02) is a worked example of a cross-game import:
  - It copied 15 `nw4r/ut` units from ogws. Built with the SDK flags, they "match the DOL byte for byte", each unit going from 0% to 100%.
  - Edits were still needed: lower-case SDK includes, the project's `DVDFileInfo` member names, `GXSetFog` argument order, `LC_BASE`, `revolution/quat.h`, removing a `FORCEACTIVE` block, and replacing ogws's `types.h`/`macros.h`/`decomp/` shims.
  - It added an `nw4r_ut` lib in `configure.py` with `-DREVOLUTION`.
  - It made **159 `symbols.txt` renames** to adopt the ogws names.
  - It followed ogws's link order.
  - The decomp-dev bot reported "143 new matches".
  - Source: [pbr-decomp PR #38](https://github.com/pbr-ret/pbr-decomp/pull/38)
- Petari "has sourced code and headers" from ogws, tp (JSystem) and doldecomp/bte. — [Petari](https://github.com/SMGCommunity/Petari)
- Wii Play (Rhae) and Wii Fit Plus took libraries from the Wii Sports work. — [veryfat-dungeon](https://github.com/Tanline666/veryfat-dungeon), [Nikman800/wiiplay](https://github.com/Nikman800/wiiplay)
- SS copied its TRK flags from TP. — [ss configure.py](https://raw.githubusercontent.com/zeldaret/ss/main/configure.py)
- The dtk README: "Utilizes a built-in signature database to identify common Metrowerks and SDK functions and objects". It also auto-generates splits such as `__init_cpp_exceptions`. — [decomp-toolkit](https://github.com/encounter/decomp-toolkit)
- `signatures.rs` has 129 `SIGNATURES` and 6 `POST_SIGNATURES` (incl. `GXInit`, `__register_global_object`), stored as YAML in `assets/signatures/` and embedded with `include_str!`.
  - It covers names such as `__init_registers`, `OSInit`, `__OSThreadInit`, `DVDInit`, `NANDInit`, `SCInit`, `IOS_Open`, `TRK_main`, `memset`, `printf`, `sprintf`, `vsnprintf`, `__pformatter`, `fwrite`, `__mod2u` and `OSReturnToMenu`.
  - "Nothing here loads signature files from disk": adding a signature means recompiling dtk.
  - Source: [dtk signatures.rs](https://raw.githubusercontent.com/encounter/decomp-toolkit/main/src/analysis/signatures.rs)
- `dtk dol apply config.yml build/main.elf` "Applies updated symbols from a linked ELF to the project configuration". It assumes the ELF comes from the same project. Since v1.6.0 there is a `--relaxed` (later `--full`) flag for anonymous symbols. I found no documented cross-version or cross-game use. — [decomp-toolkit README](https://github.com/encounter/decomp-toolkit), [dtk on axiodl](https://git.axiodl.com/encounter/decomp-toolkit)
- Ghidra: I found no published FIDB for the RVL SDK or NW4R. WiiBrew notes that RVL SDK libraries can be found by their `RVL_SDK` build string and by library-prefixed function names. You can build your own FIDB with "Populate FIDB from Programs". — [WiiBrew Ghidra](https://wiibrew.org/wiki/Ghidra), [WiiBrew SDK](https://wiibrew.org/wiki/SDK), [Tarlogic FIDB](https://www.tarlogic.com/blog/esp32-firmware-using-ghidra-fidb/)
- Dolphin has a `.dsy` signature-database feature. Its only trace in my results is an open feature request about converting .dsy to CSV. — [Dolphin issue #11000](https://bugs.dolphin-emu.org/issues/11000)

### Inferences
- A practical "import by signature" pipeline is not off the shelf:
  1. Build donor objects from ogws/Rhae (same compiler).
  2. Hash each function's bytes with relocations masked.
  3. Search the target DOL for the hashes.
  4. Emit `splits.txt` and `symbols.txt` entries.
  5. Copy the source and link.
  - This would be custom tooling (objdiff/dtk give per-unit diffs, not a corpus search). The PBR PR shows that steps 4-5 work by hand.
- If Wii Sports itself is the target, ogws already did this work. The second-target question (RZTP01) is where a signature-transfer tool pays off.

### Gaps
- I did not check whether objdiff, ppcdis, or any community script does cross-DOL masked-hash symbol transfer. One may exist that I did not find.
- I did not verify Dolphin's signature DB behaviour from primary docs.

## 5. Licensing: can matched code be reused in another project or a fan port?

### Takeaway
Every major donor examined is CC0-1.0: ogws, Rhae, Wii Fit Plus, SS, TP, Petari, MKW (both repos) and Brawl. The exceptions are BTE in Nikman800/wiiplay (Apache-2.0) and open_rvl (no license stated). CC0 waives only the contributors' rights. It cannot license Nintendo's copyright in the underlying program, so legal risk for a fan port remains open. ogws additionally refuses LLM-written SDK code.

### Cited Findings
- CC0-1.0: [ogws](https://github.com/doldecomp/ogws), [Rhae](https://github.com/akiramusic000/Rhae), [veryfat-dungeon](https://github.com/Tanline666/veryfat-dungeon), [zeldaret/ss](https://github.com/zeldaret/ss), [zeldaret/tp](https://github.com/zeldaret/tp), [Petari](https://github.com/SMGCommunity/Petari), [doldecomp/mkw](https://github.com/doldecomp/mkw), [snailspeed3/mkw](https://github.com/snailspeed3/mkw), [doldecomp/brawl](https://github.com/doldecomp/brawl)
- Nikman800/wiiplay is CC0-1.0 except `src/revolution/BTE`, which is Apache-2.0. Petari's BTE is "Broadcom's code". — [Nikman800/wiiplay](https://github.com/Nikman800/wiiplay)
- open_rvl: the page states no license. — [open_rvl](https://github.com/kiwi515/open_rvl)
- PBR relied on ogws being CC0 when it imported. — [pbr-decomp PR #38](https://github.com/pbr-ret/pbr-decomp/pull/38)
- The repos contain no assets. ogws "does not contain any game assets or assembly whatsoever". — [ogws](https://github.com/doldecomp/ogws)
- Background law:
  - Decompilation is allowed only within limited interoperability exceptions (US *Sega v. Accolade*; EU *Top System*, where the CJEU held decompilation falls within the rightsholder's exclusive rights). — [Stanford TTLF](https://law.stanford.edu/transatlantic-technology-law-forum/projects/a-status-report-from-the-software-decompilation-battle/), [CMS on Top System](https://cms.law/en/gbr/legal-updates/Decompilation-defences-and-copyright-CJEU-Top-System-Decision)
  - On matching decomps specifically, commenters treat the question as open (forum, not legal analysis). — [HN thread](https://hn.jakechampion.name/item/42396029)

### Inferences
- Between decomp projects, copying is licence-clean as far as the contributors' rights go (CC0 to CC0), and it is normal practice.
- For a distributed fan port, the CC0 grant does not settle Nintendo's rights in the SDK/NW4R/EGG expression. Treat it as legal risk and not as a licence question. Not legal advice.

### Gaps
- I found no lawyer-authored analysis specific to matching decomps or to Nintendo enforcement against them.

## 6. What fraction of a Wii game is library code?

### Takeaway
In early EAD titles, the libraries (SDK+runtime, NW4R, EGG, RFL, HBM) are about 45% of DOL code by both bytes and function count. Adding the shared RP engine core brings Wii Sports to about 55%. In a large later title like Skyward Sword the libraries are about 9% of total functions, because game code dominates (DOL+RELs).

### Cited Findings
- Wii Sports RSPE01_01: libraries total 6,307 of 14,122 functions (**44.7%**) and 1,565,848 of 3,472,828 code bytes (**45.1%**). Adding the RP core (Kernel+System+Graphics+Audio+Utility, 1,796 functions) gives 8,103 functions (**57.4%**). The scenes plus SportsCommon are 6,019 functions (42.6%). Computed from [decomp.dev ogws.json](https://decomp.dev/doldecomp/ogws.json)
- Skyward Sword SOUE01: total functions are DOL 27,533 + Modules 49,431 = 76,964.
  - Library categories: EGG 753 + NW4R 2,518 + Runtime/MSL 3,196 + RVL SDK 2,285 + HBM 208 = 8,960 (**about 11.6%**), or about 13% with JSystem, Virtual Keyboard and THP.
  - Game code alone is 65,390 functions.
  - Computed from [decomp.dev ss.json](https://decomp.dev/zeldaret/ss.json)

### Inferences
- For the Wii Sports target, the libraries (about 45%) are already about 76% matched in ogws. The "free" share is roughly 34% of all functions today, plus the RP core.
- For Wii Sports Resort, the library share will be lower in relative terms if the game is large. The free share depends on matching 2009-era NW4R/EGG builds.

### Gaps
- The SS category sums are not verified to be non-overlapping.
- No Petari or MKW per-category data was pulled.
- The 14,885 vs 14,122 discrepancy is unresolved (see section 1).
