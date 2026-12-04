# UWRE resumption (updated 2026-12-02, end of Phase 5 execution)

1. Identity: UWRE mission, GEX44 clone `~/missions/uwre`, worktree `.claude/worktrees/uwre-p1` (branch `mission/uwre-p1`), never push. Read `CONTRACT-VERBATIM.md`, `MISSION.md`, then `.planning/workstreams/uwre/ROADMAP.md`.
2. State: Phase 5 executed, VERIFICATION gaps_found. UWRE-09: EXPERIMENTAL; UWRE-10: DONE-WITH-LIMITS; UWRE-11: DONE-WITH-LIMITS; UWRE-12: EXPERIMENTAL. Gate anchor: `tools/test_uwre_p5d.py` 18 gates, VID 8 of 14 pass (03,05,06,07,08,09 fail), thresholds never loosened.
3. Decisions: no filler text (D-UWRE-FILLER); claims come from `tools/uwre_video.py --claim` and `tools/uwre_motion.py --outcome`, never by hand; the root RESUMPTION_FILE.md is shared by other missions and was not rewritten.
4. Next three actions: (a) fix parallax-robust scroll offsets and the dark-frame quad finder, rerun VID gates, re-derive the claim; (b) rerun Phase 3/4 and 05-01..05-03 gates on a quiet host; (c) Phase 6 (template factory) or carry the gaps as named debt.
5. Start: read `phases/05-video-screenshot-and-component/VERIFICATION.md`, run `python3 -I tools/uwre_video.py --check-exit 1`, then pick (a).
