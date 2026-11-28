# D1 spend meter -- execution-economics program (processed = input + cache_write + cache_read + output)

Instrument: `tools/usage_index.py refresh` (status OK, pending 0), then SUM over `calls` filtered by `session`
(per-program, not estate-wide: an estate window would charge other panes' work to this cap). Subagent calls carry
the parent session id (is_sub), so children are included. GEX44-side model calls are NOT in this laptop index and
must be added from GEX44 transcripts when any occur (none yet: GEX44 work so far was ssh + deterministic python).

| reading (UTC) | scope | calls | processed |
|---|---|---|---|
| 2026-10-05 ~09:46 | pane c85f3eb9 since brief receipt 08:55:43 (first prompt after it 09:00:44: 19,366,817) | 54 | 21,804,560 |
| 2026-10-05 ~09:46 | pane e1cb7fc6 whole session so far (resume, Phase 1 close, Phase 2-4, auditor in flight) | 34 | 5,283,903 |
| | **total since brief** | 88 | **27,088,463** |

(The "~09:46" stamps above were estimated; the index reading was taken shortly before 09:37Z.)

## D1 re-anchored by the Owner (2026-10-05, verbatim: "the cap starts now")
The Owner also approved the plan as written by that answer (question offered either answer as approval).
- Anchor: **2026-10-05T09:37:13Z**. Pre-anchor spend (27.09 M + this pane to anchor) is reported, not charged.
- Offset: pane e1cb7fc6 = 44 calls / **6,985,551** processed at the anchor. D1 used = (e1cb7fc6 total - 6,985,551)
  + every later program session's total + GEX44 mission model calls of this program. Checkpoint 24 M, cap 30 M.
- Allocation (plan Phase 5 G6): parent <= 3 M; W1 2 M; E 6 M; W2 2 M; W3 3 M; W4 4 M; W5 6 M; W6 2 M; reserve 2 M.

| wave boundary | D1 used | note |
|---|---|---|
| anchor 09:37:13Z | 0 | |
| 10:35:04Z (W1 mid) | 12,283,215 | 46 calls, ~267 k/call: this parent's carried context is the cost. Over W1 (2 M) + parent (3 M) allocations; rollover now (/kclear), not more turns in this pane |

Reading: pane c85f3eb9 averaged ~404 k processed per call after the brief (a long-lived parent carrying ~400 k of
context). That is the program's own largest cost so far and is exactly the "long-lived session carrying context
after last use" the brief targets. Whether the D1 cap counts pre-decision spend is an Owner question (asked
2026-10-05); until answered, the conservative reading applies.
