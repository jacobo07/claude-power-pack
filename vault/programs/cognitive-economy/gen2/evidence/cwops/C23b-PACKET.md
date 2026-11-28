# WORK UNIT CWOPS-C23b — a new work-unit packet starts a fresh worker

Owner-approved scope (plan `vault/plans/cwops-compiled-execution-2026-10-05.md`). Decide within it yourself; ending
the turn on a question is a failure. Repo: this CPP checkout, concurrent writers: re-read HEAD before committing,
commit only your paths (`git commit -F <msgfile> -- <paths>`, message file UTF-8 without BOM), verify the subject.

## Incident (measured 2026-10-05)
Mission m-3a1a8b1f7fed finished work unit WU-A in worker ddd4103e (context 256k). The pane attached a NEW packet
(WU-C) with `gsd_mission.py envelope --wu-packet` and lowered `autocompact` to 170k. The next supervise pass judged
the turn end with `gsd_epoch.decide_turn_end`: context 256,403 < CONTINUE_MAX_TOKENS 300,000 -> CONTINUE (resume the
same 256k session) for a different work unit. The pane had to stop it by hand. A new work unit carries none of the
old one's working set; resuming only pays its context on every call.

## Build (smallest change, existing owners)
1. `set_envelope` (tools/gsd_mission.py): when `wu_packet` CHANGES (different path or sha), also record the epoch at
   which it was set (e.g. `wu_packet_epoch = rec["epoch"]`) in the same transition. Add an optional
   `--continue-max-tokens` to the `envelope` CLI writing the existing per-mission override `continue_max_tokens`
   (already read by decide_turn_end), same refusal rules as the other counts.
2. `decide_turn_end` (tools/gsd_epoch.py): when the record has a packet set at an epoch >= the owner's epoch (the
   owner predates the packet), return ROTATE / FRESH with a clear reason ("new work unit: fresh worker"), placed after
   the HOLD-for-children and in-flight-continuation checks (those still win) and before the token ceiling.
   A worker launched for the current packet (owner epoch > packet epoch) keeps today's behaviour.
3. Tests red then green in the existing suites (test_gsd_mission_envelope.py and the gsd_epoch tests): new packet ->
   rotate; same packet -> unchanged continue/rotate by ceiling; children pending still HOLD; continue-max-tokens
   setter + refusals. One mutant drill (drop the new rule -> red). Run the narrowest files foreground; all existing
   mission suites must stay green (MC, MV2, G23, hold, MSPEND, envelope).
Do NOT touch any live mission record.

## Output
Append facts AS YOU GO to `vault/programs/cognitive-economy/gen2/evidence/cwops/C23b-PROGRESS.md`.
Budget: expected <= 15 model calls; at 22 stop and write why. End with commits, test counts, mutant result, CLI usage.
