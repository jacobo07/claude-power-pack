# ASCENSION KSR-WSR evidence bridge: plan for approval (2026-12-01, laptop pane b3dccdb2)

Status: APPROVED (Owner 'y', 2026-12-01). EXECUTING as Ralph mission m-99f85cdc1f31 on GEX44 (clone ~/missions/kwb,
authority 160M, 0 top-ups, 12 cycles / 24 h; worker 1 session 7daf6807 RUNNING 09:18Z). Ledger arm_reserve KWB 160M;
rulings WSR 78aeeeba, KSR 17ff5986.
CORRECTION 09:25Z: the table row "Existing bridge: absent" is WRONG. The deterministic factory ~/agora/factory
(2026-11-19, memory project-ascension-lanes-share-binaries) already moved ~8.6k KSR lifts into WSR (10,837 of WSR's
11,625 100% fns sit in fn_* units). The "duplicated work" row is most likely transferred work. P0 is now: why did the
other 8,244 not transfer. Sent to the worker as decision D1. Source brief: Owner paste 2026-12-01 "CONTINUATION DIRECTIVE
GSD X ASCENSION" (sections 1-31). This file is the durable copy; the approval surface is the chat.

## 1. Where this runs
- Laptop: PP repo `C:\Users\User\.claude\skills\claude-power-pack`, branch feature/knowledge-acquisition.
- GEX44: autopilot `~/agora/ascension-autopilot` (live md5 40c27e4e28e0), KSR product
  `/home/kobii/missions/t1-campaign` (a PP clone holding the receipts), WSR product `/home/kobii/wsr-decomp`
  (dtk/objdiff decomp, HEAD 86fb2774, lane writes there every ~30 min).

## 2. Reality scan, measured 2026-12-01 ~09:00Z (scratchpad kw5.sh / kw6.sh / kw7.sh over ssh)
| Claim | Status | Evidence |
|---|---|---|
| KSR and WSR target the same main.dol | PROVEN | KSR target_oracle_summary `dol_sha256 855e4ffe...`; WSR lanes.json protects `orig/RZTP01/sys/main.dol` sha256 855e4ffe |
| Function boundaries agree | OBSERVED | all 19,005 distinct KSR `main:` addresses are WSR function addresses (0 missing) |
| Yesterday's "overlap 0" | CONTRADICTED | reader bug: objdiff report keeps the address at `functions[].metadata.virtual_address`; fixed reader counts 35,221 fns = report `total_functions`, 11,625 at 100% = `matched_functions` |
| KSR certified rows | OBSERVED | 160 receipt files, 21,139 CERTIFIED rows, 20,012 `main:` rows, 19,005 distinct addresses (511 rows with no id, 6 foreign-hash rows excluded) |
| AGREE-qualified KSR set | UNKNOWN | headline tool counts 12,599 (base 9,962 + 2,637 from AGREE gens); the 19,005 above includes non-judged receipts |
| Duplicated work | OBSERVED (unqualified) | 10,761 addresses are KSR-certified AND WSR 100% (349,932 B) = 92.6% of WSR's matched functions |
| Transfer candidates | OBSERVED (unqualified) | 8,244 KSR-certified addresses WSR has not matched: 1,846,160 B = 29.9% of WSR unmatched function bytes; sizes <64: 1,368, 64-255: 4,713, 256-4K: 2,159, >=4K: 4 |
| Potential WSR gain | ESTIMATE, not progress | (416,712 + 1,846,160) / 6,583,868 = 34.4% matched_code if every candidate integrated; WSR today 6.33% |
| KSR keeps sources | OBSERVED (sample 400) | 326/400 candidate rows name an existing `.c` source + mwcc flags; 74 have none (cert1-ksr verbatim_m2c rows); ctx field 0/400; `obj` files 0/400 present |
| Existing bridge | OBSERVED absent | WSR phase files list KSR receipts only as never-touch scope |
| Profile mix | RISK | 4,151 + 2,452 rows are `-asmb` / `-asmb-armx` profiles: may be asm-backed sources WSR must not accept as C |

## 3. Owner decisions (the only ones)
D1 Campaign envelope (section 5), drawn from the existing Ascension TOTAL_CAP remainder (~3,124M at 08:43Z), booked
   as one autopilot ledger reservation so no allowance is counted twice. Not new authority.
D2 WSR lane: ruling "exclude KSR-certified ids from generation; research held until the W1 gate" (WSR last 6 gens:
   0 CERT / 0 MATCH, ~9.5M per gen).
D3 KSR lane: ruling "exclude ids WSR already matches at 100%" (10,761 duplicated so far).
Delegated (no approval): bridge code location, schemas, batch sizes, agent count, tests, UKDL entries.

## 4. Waves and gates
W1 P0 inventory + pilot (EXECUTION): AGREE-qualified KSR set (reuse ascension_headline logic, receipt-diff
attribution); transferability classes with denominators (C source + flags / asm-backed / no source / compiler
mismatch); pilot of 50 candidates stratified by size class, in a SEPARATE wsr-decomp worktree (never the lane's tree).
Gate: real `configure.py` + ninja build, main.dol sha1 identical, objdiff shows each imported fn 100% and
matched_code rises by exactly their bytes; negative control: a mutated source is refused. A function-level exact is
never reported as integrated.
W2 P0 scale: deterministic importer (no model call per function) for the classes that survived W1, batched per TU,
each batch build-green + sha1-identical; merged into WSR only through the lane's own control surface.
W3-W6 (P1 shared ownership, P2 deterministic factory, P3 compiler science on 256B-4K, P4 allocation): each starts only
on the measured W2 result; their reserve is released per gate, otherwise returned.
W7 final: comparative metrics (unique integrated fns/bytes per token vs WSR's from-scratch baseline), UKDL, handoff.

## 5. Budget (GEX44 mission tokens, ledger units as the autopilot counts them)
| Wave | Expected | Cap | Early stop |
|---|---|---|---|
| W1 | 25M | 40M | pilot object-level pass < 20% -> stop, investigate the failure mechanism |
| W2 | 50M | 90M | two batches regress the build or sha1 |
| W3-W6 reserve | 0 until released | 120M | released per measured gate |
| Verification/repair reserve | 10M | 30M | |
| Total | 85M | 280M | |
Laptop pane: within the addendum's 12M cap. Non-token: GEX44 CPU for mwcc builds, <=2 agents in parallel, 12 resumes /
24 h of /cpp-gsd-long, evidence under `evidence/ascension/kwb/` in a WSR worktree.

## 6. Rollback
Bridge writes only in a WSR worktree branch; nothing reaches lane/main without the build + sha1 gate. Lane rulings
are superseded by a new ruling. The ledger reservation is released by its own row.
