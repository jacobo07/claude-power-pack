# REA-DISPOSITION (WU-W4)

**Disposition line: REA = REJECT for native PowerPC evidence (DOL and DTK ELF32-PPC `.o`). Ghidra 12.1.2 accepted by doctor (not refused). Zero GEX44 jobs.**

## Evidence (raw under evidence/rea/)
- SportsPackEP.dol -> `inspect-artifact`: code `target_unavailable`, reason "unsupported binary format" (inspdol.out, inspdol2.out; second run with GHIDRA_INSTALL_DIR set).
- DTK split `auto_03_800071C0_text.o` (ELF32 PPC) -> reason "unsupported ELF architecture" (inspo.out).
- `doctor` with GHIDRA_INSTALL_DIR=ghidra_12.1.2_PUBLIC: ghidra check ok (12.1.2 not refused). Hopper/IDA absent by design (doctor.out, doctor2.out).
- `capabilities` did not return within 90 s (no output); not retried.

## Per capability
| Capability | Disposition |
|---|---|
| target resolution on DOL | REJECT (refused) |
| target resolution on PPC ELF .o | REJECT (refused) |
| function list / pseudocode / xrefs (PPC) | NO_WORK (unreachable; DTK + m2c remain the evidence path) |
| Ghidra 12.1.2 provider acceptance | USE_DIRECTLY (only if a PPC lane appears) |
| PowerPC BE / DOL lane | EXTEND_UPSTREAM (draft below, not filed) |
| Hopper / IDA providers | REJECT (not installed, per brief) |

3 representative queries not run: PPC not admitted.

## Pinning record
- Repo morluto/rea (MIT), npm `rea-agents@6.3.0` (release 2026-10-09, HEAD 9515d2fcd398).
- Install: `C:\Users\User\Apps\rea-6.3.0` (isolated prefix; nothing global, no MCP/skill registration).
- Note: the global npm 11.12.1 is broken (`minipass-sized` "Class extends value undefined"); install used a throwaway npm copy at `rea-6.3.0\_npm`. Global npm untouched.
- Providers: Ghidra 12.1.2 (doctor ok). Limits: x86/x86-64 PE, per-arch ELF; no PPC.
- Update strategy: re-test only if upstream release notes mention PowerPC/DOL; pin by exact version.
- Install retained as evidence (small); remove `C:\Users\User\Apps\rea-6.3.0` if unneeded.

## Draft upstream issue (NOT filed)
Title: Support PowerPC big-endian ELF32 and Nintendo GameCube/Wii DOL targets
Body: With rea-agents 6.3.0 + Ghidra 12.1.2, `rea inspect-artifact` refuses a Wii `.dol` ("unsupported binary format") and a DTK-produced ELF32 PowerPC BE relocatable object ("unsupported ELF architecture"). Ghidra ships a PowerPC:BE:32:Gekko_Broadway-compatible lane (PowerPC:BE:32 + DOL loader). Request: admit EM_PPC ELF32 BE and DOL via the Ghidra provider, with a named-constraint refusal for unsupported variants. Use case: matching-decomp evidence for Wii games; can supply a sample `.o`.
