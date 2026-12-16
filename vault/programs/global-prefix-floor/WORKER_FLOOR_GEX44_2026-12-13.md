# GEX44 mission-worker floor, decomposed (2026-12-13, read-only)

Source: `tools/floor_regression_gate.py --write-reference` on GEX44, transcript reos-wx32 worker 963b7957
(launched 2026-12-13 12:15Z). Call-1 = **73,414 tokens** (measured), matching the corpus floor p50 of 74,054
(3,330 worker sessions since 12-06, see `vault/programs/ccr/evidence-2026-12-13-mission-rotation-threshold.md`).
Floor p50 per day has been flat at 72.8k-77.1k since 12-03; the GEX44 diet was applied 2026-11-02
(backup `~/.claude/backups/gpf-apply-20261102T183952`), so 73k is the post-diet floor.

## Layers (chars; 138,286 total visible)
| layer | chars | note |
|---|---|---|
| agent listing | 29,132 | every installed agent (cdio-*, graphify-*, hawkins, ...) described to every worker |
| skill listing | 29,911 | at the 30,000-char harness budget, 302 skills |
| system prompt (harness) | 18,792 | not ours |
| rules (`~/.claude/rules`, 23 files) | 17,308 | the laptop moved 18 of these to skills on 2026-10-11 (`skill-rule-index.md`); GEX44 still loads them in full |
| deferred tools + MCP instructions | 18,254 | MCP servers attached to workers |
| SessionStart hooks | 10,137 | hook-dispatcher 6,732 + superpowers plugin 3,405 |
| UserPromptSubmit hooks | 5,259 | |
| global CLAUDE.md | 6,892 | already dieted |
| harness misc | ~2,600 | |

The visible 138k chars are roughly 35k tokens (chars/4, ESTIMATE). The rest of the 73k is tool schemas and other
content the transcript does not show; it is not decomposed here.

## Candidates (not applied; each needs an A/B probe like GPF-L2 and the Owner's go)
1. Port the laptop rule-index collapse to GEX44 (~15k chars).
2. A lean worker profile: drop agents and skills workers never use, keeping every `gsd-*` agent and skill that
   `/gsd-autonomous` spawns or loads; no superpowers SessionStart injection; only the MCP servers workers call.
Upper bound if all of 1-2 removed: ~60-80k chars, about 15-20k tokens (ESTIMATE), i.e. 20-27 % of call-1. The real
figure comes only from a measured probe.

## A/B probe (2026-12-13 ~16:45Z, GEX44, `claude -p "Reply with exactly OK." --model haiku`, cwd empty /tmp/leanprobe, N=2/arm)
| arm | call-1 tokens | delta vs control |
|---|---|---|
| control (x4, start and end) | 38,123 (one start run 38,642) | - |
| `--strict-mcp-config` (no MCP) | 35,728 | -2,395 |
| `--settings {"disableAllHooks":true}` | 35,738 | -2,385 |
| `--disable-slash-commands` (no skills) | 38,123 | 0 |
| all three | 33,343 | -4,780 |
| control with `--model opus` | 53,494 | +15,371 (model-dependent prefix) |
Repeats were identical to the token, so N=2 is enough for the deltas. Defect found on the way: `claude -p` reads stdin, so
under `ssh ... bash -s` it swallowed the rest of the script; `< /dev/null` fixes it.

What this does and does not show:
- MEASURED: no MCP and no hooks together save ~4.8k tokens per call (~6.5 % of a 73k worker floor IF it transfers).
- The no-skills arm moved nothing. Either `-p` does not load the skill listing or the flag does not remove it: this
  instrument cannot tell, so the skill listing saving stays UNMEASURED (not zero).
- The probe does not reproduce a worker: Opus `-p` is 53.5k against 73.4k for a real `--bg` worker in a mission repo
  with its card. Agents and rules have no isolating flag; measuring them needs a config copy, which risks the live OAuth
  credentials (refresh rotation) and was not done.
- The earlier 15-20k estimate (chars/4) is NOT supported by what was measured; treat it as an upper bound at best.

## global-prefix-floor mission m-384db054e1b9
Its hold (2026-12-10) asks the Owner to run GPF-L1 and GPF-L2 on the laptop. Both ran on 2026-11-02 and are recorded
in `LAPTOP_RESULTS.md` (L2 -6,444 tokens call-1 measured; L1 CR-11/14/15/29 PASS). Those commits never reached the
GEX44 mission branch (nothing is pushed), so the hold is stale. Open residue: CR-16 not run; CR-09/10/13 UNBUILT.
Closed HALTED 2026-12-13 16:36Z by Owner receipt (backup `~/backups/closegpf-20261213T163629Z`).

## Applied: rule-index collapse on GEX44 (2026-12-13 16:44Z, Owner "y")
The 18 per-rule stubs in GEX44 `~/.claude/rules/` (each with its full skill present in `~/.claude/skills/<name>/`)
were replaced by one `skill-rule-index.md` (the laptop's 2026-10-11 shape). The 5 small stubs (durable-exit-transaction,
effect-authority-across-transports, generated-content-needs-an-evidence-gate, python/testing, common/code-review) stay.
Rules dir: 23 files / 17,331 B -> 6 files / 5,577 B. Backup (full copy of the old rules dir plus the moved files):
`~/.claude/backups/rules-index-20261213T164442Z/`. Revert: copy `<backup>/rules/` back over `~/.claude/rules/`, delete
`skill-rule-index.md`.
Same probe as above, immediately before and after: call-1 **38,123 -> 33,517 (-4,606 tokens, -12.1 %)**, N=2 each,
identical repeats. References to the moved paths in hooks/tools are comments, plus `obligation.py` `authority=` labels
(a serialized string, never opened); the laptop has run the same code against the same layout since 2026-10-11.
Still to observe: call-1 of the next real `--bg` worker (expected ~73.4k -> ~68.8k).
