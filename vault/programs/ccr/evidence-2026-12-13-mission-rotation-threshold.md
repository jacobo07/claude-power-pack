# Mission worker rotation threshold replay (2026-12-13, read-only)

Question (Owner, after DEC11): would rotating mission workers earlier than the 300k resident-context rule
make lanes cheaper? Trigger: reos-wx32 worker 963b7957 spent 9.14M processed in 15 min, 102 calls,
13.2M cache_read (~130k context per call).

## Method
Replay of `ccr_epoch_econ.py`'s rotation model (same weights read 0.1 / write 1.25 / input 1 / output 5,
capsule 8k, rotation resets to floor+capsule and pays one write) with a context-threshold arm T.
Corpus: every top-level transcript under GEX44 `~/.claude/projects/-home-kobii-missions-*/` modified since
2026-12-06: 3,647 files, 3,330 sessions (317 under 5 calls excluded, 0 without usage), 62,980 calls,
7.17B processed recorded. Script was a scratch copy of the simulator with arm T (not committed).

## Result
Peak context per session: p50 110,474, p90 178,030. First-call context (the floor): p50 74,054.

| T | rotations | weighted saving vs recorded | ctx-processed saving vs recorded |
|---|---|---|---|
| 300k | 1 | -3.9 % | -7.4 % |
| 200k | 228 | -2.1 % | -1.1 % |
| 150k | 905 | -2.5 % | +7.1 % |
| 100k | 6,713 | -37.8 % | +18.4 % |

T=300k barely rotates, so its gap from "recorded" (-3.9 / -7.4) is the model's own bias (it floors context at
floor+capsule). Against T=300k, 150k saves ~1.4 pp weighted and ~14.5 pp processed; 100k loses ~34 pp
weighted. The model also assumes the work after a rotation is unchanged (no re-reading), so real savings
are smaller than shown.

## Reading
- The 300k rule almost never fires: 90 % of worker sessions never pass 178k.
- Earlier rotation is not the lever: weighted cost barely moves, and 100k is much worse.
- The floor is: ~74k of the ~110k a typical session peaks at is resident from the first call (system,
  tools, CLAUDE.md, hooks, card). Rotation cannot remove it. Estimate only: floor x calls is roughly
  60-65 % of processed. This is the `global-prefix-floor` programme's territory (mission waiting on the Owner).
- Consistent with NEGATIVE_KNOWLEDGE (playerb rotation -0.2 %). The lobby k=40 result (+21 %) is a
  different workload (longer growth) and does not transfer to mission workers.
