# Handoff from KME: a per-class context-cost instrument for the P3 ablation (2026-09-29)

**From:** KobiiCraft Core Files, KME reconstruction-economics mission (closed; Owner decision A+C).
**For:** the cognitive-resource-os workstream (P3 ablation: always-loaded rules moved to skills).
**Status:** an offer. Nothing in this workstream was edited, and nothing here is committed on your behalf.

## What it is
`KobiiCraft Core Files/scripts/kme/recon_cost_miner.py` (tests `scripts/kme/tests/test_recon_cost_miner.py` 14/14,
mutation drill 2/2). For every deduplicated API call, including subagents, it splits the context the API reported
into content classes: instructions, system_prompt, listings, hook_context, file_text, tool_text, image,
assistant_output, user_text and compaction_summary. The remainder goes to `unattributed` and is never folded into a class.
- **The per-call context total is MEASURED.** It agrees with PP `tools/tis_observed.py` on the same fixture, and that
  agreement is an assertion in the test suite.
- **The split is ESTIMATED:** text is chars/4, and images use dimensions read from their own header.
- Untallied `attachment` types are counted by type, not guessed. `hook_success`/`hook_cancelled` are logs.

## Why it matters to you
Measured over 98 KobiiCraft transcripts (Arena 6 work, 2026-09-22..28), 4.78B context tokens:
**`instructions` (CLAUDE.md + rules, the session-start attachment) = 1,121M tokens = 23.4% of all context, the
largest class.** system_prompt 8.0%, listings 3.6%, hook_context 2.0%. The median first call carries 56K tokens that
nothing in the transcript explains; tool schemas are the likely cause, and that is UNMEASURED.
Numbers: `vault/kme/benchmark/S0C.json`; rules and amendments: `vault/kme/benchmark/PREREGISTRATION.md` (A1–A4).

## How it could serve P3
Run the miner before and after a rules→skills move on comparable sessions and compare the `instructions`
class per call. Two cautions:
- **Population.** The KME miner's population filter is hardcoded to Arena 6 (`MARKER`, `WINDOW`). For P3 you would
  generalise `population()` or import `mine_transcript()` and pick sessions yourselves. `mine_transcript` is arena-agnostic.
- **What the class answers.** The `instructions` class says how much instruction text sat in context. It does not say
  whether the instructions were followed. Your ablation's quality arm is still what decides a move.

## Known limits (do not read past them)
- ~138K tokens per call remain `unattributed` (median). Candidates are earlier-turn thinking (not in the transcript)
  and chars/4 undercounting code. Both are UNMEASURED.
- A predicate that labels a session "mixed-topic" fired on 98/98 transcripts and was discarded. Pick sessions by
  id, not by string mentions.
