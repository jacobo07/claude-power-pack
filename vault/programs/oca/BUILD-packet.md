# OCA build packet (Owner Capital Authority). Owner approved 2026-10-10 ("approve everything")

Repo: C:\Users\User\.claude\skills\claude-power-pack. This is the LIVE checkout and other sessions share it. Branch
feature/knowledge-acquisition. Plan: vault/plans/owner-capital-authority-2026-10-10.md. Packet:
vault/plans/capital-packet-2026-10-10.json (sha256 4419ce11d0ba133d074749b629b2722fa143fedb6a83513a173cc1c4006a26ba).
DO NOT EDIT THAT JSON: the approval is bound to its hash.

## Hard limits
- About 45 tool calls. Write `vault/programs/oca/BUILD-receipt.md` AS YOU GO: append each landed step (file,
  commit, test result) before moving on.
- Windows: run python, git and node through the PowerShell tool. Python =
  `C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe`, git = `C:\Program Files\Git\cmd\git.exe`
  (use `git -C <repo>`). Prefer Read/Grep/Glob. Avoid Bash (MSYS2 bridge hangs).
- Never touch tools/gsd_mission.py or tools/mission_steward.py.
- Never apply capital to a real goal (dgl, ukai-f0, ukai). The coordinator pane does that.
- Use hermetic temp roots in every test.
- Commits: pathspec-scoped, one message file per commit, every message ending
  `Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>`. After each commit check that
  `git log -1 --format=%s` matches.
- Before each commit run the test file(s) you touched. A red test means no commit.

## Facts already established (do not re-derive)
- `modules/provider_routing/ledger.py` GoalLedger has `set_programme`, `lease_open` (idempotent by succession_id,
  CAS on prev_lease, AUTHORITY_REQUIRED if programme minus settled minus open minus reserves < need), `lease_close`,
  `settle_stopped`, and `_gfold` returning used (current lease when >1 lease), total_used, programme, leases.
- **HOLE (fix first, test first):** `set_programme` admits the FIRST value even when inside_agent=True
  (ledger.py ~383), and `lease_open` trusts it. So an agent can mint authority. Rule: inside_agent may set a first
  programme only if value <= the goal's current cap (inheriting authority that already exists), and may always lower.
  Any value above that needs Owner authority (inside_agent=False), which comes only from the TTY path or a verified
  capital capsule.
- `tools/gsdx_chain.py` `_live_state` returns `g["used"]`, which is the CURRENT lease's spend once a second lease
  exists. Envelope arithmetic must use `total_used`.
- Transcript provenance: the Owner's approval is a jsonl entry with `"type":"user"`, `message.content` a plain string,
  `"origin":{"kind":"human"}` and `"promptSource":"typed"`. Example: session 9786d47c-3d5b-483c-9a0e-776fcbc6e969,
  uuid 35618a0c-0fb8-4840-be1a-c4c72cfe78f8, text "approve everything", in
  `C:\Users\User\.claude\projects\C--Users-User--claude-skills-claude-power-pack\9786d47c-3d5b-483c-9a0e-776fcbc6e969.jsonl`.
  Assistant entries have `"type":"assistant"` and message.content is a list of blocks; text blocks have
  `{"type":"text","text":...}`. Hook-injected and tool_result entries do not have origin.kind=human.

## Build (in order)
1. **ledger.py hole fix, plus a test in an existing or new file.** RED first, then GREEN.
2. **New `modules/provider_routing/capital_authority.py`:**
   - `parse_approval(text)`: case-insensitive, whole-message intent.
     - approve/approved/approve everything/approve all/yes approve, which means the packet default_tier for all programmes
     - approve p50|p80|p95 (tier for all)
     - approve <goal> only
     - modify <goal> to <N> (N may be written 37M / 37,000,000; it may never exceed that goal's P95)
     - revoke <goal>
     - anything else is None. A message containing a negation ("don't", "no ", "not") is never an approval.
   - `find_owner_approval(transcript_path, packet_sha)`: in file order, find the first assistant entry whose text
     contains packet_sha, then the first later entry with type user + origin.kind human + promptSource typed + string
     content. Parse it. Return {uuid, timestamp, text, decision} or None. A model-authored line is never accepted:
     only entries carrying those harness fields count.
   - Capsule store: `~/.claude/state/capital-authority/capsules.jsonl`, append-only. The root is overridable for
     tests (`CPP_CAPITAL_ROOT` env or a param). States: BOUND, OWNER_APPROVED, REVALIDATING, APPLIED, RECEIPTED,
     RELEASED, INVALIDATED, REJECTED, FAILED_SAFE, REVOKED.
   - `apply(packet_path, transcript_path, goal, ledger_factory, now)`:
     - sha of the file must equal the sha the approval is bound to;
     - the approval must exist and select this goal;
     - expiry must not have passed;
     - revalidate: ledger settled+open must not exceed measured_at_packet settled+open + 500,000;
     - ceiling = the chosen tier, or the modify value (capped at P95);
     - idempotent on (sha, goal): a second apply returns applied=False and changes nothing;
     - call `set_programme(ceiling, source=f"capital:{sha[:12]}:{goal}:{uuid}", inside_agent=False)`;
     - append the receipt row (old programme, new, delta, approval uuid and timestamp, scope, stop_loss, excluded,
       invalidators).
     A revoke row for that goal blocks apply.
   - `revoke(goal, ...)`: verified the same way, through a "revoke <goal>" Owner entry. It lowers the programme to
     settled+open (stops new allocation, preserves state) and records REVOKED.
   - `status()`: capsules, latest per (sha, goal).
3. **`tools/mission_spend.py` subcommands**: `capital-apply --packet P --transcript T --goal G`,
   `capital-revoke --packet P --transcript T --goal G`, and `capital-status`. They print JSON, rc 0 on ok, rc 3 on
   refusal.
4. **`tools/gsdx_chain.py`**:
   - use total_used for the envelope;
   - when the ledger has a programme (not None), before `_arm` call
     `lease_open(succession_id=f"{goal}:{unit}", cap=route envelope stop (route json envelope.stop, else target),
     prev_lease=latest lease id)`;
   - on ok=False with AUTHORITY_REQUIRED, return action `refuse_authority` and do not arm;
   - with no programme, behaviour is unchanged.
   Add tests to the existing gsdx_chain test file if one exists (Glob tools/test_gsdx_chain*.py), otherwise a new one.
5. **Capture hook**: `hooks/owner_capital_capture.js`. On UserPromptSubmit, if the prompt parses as an approval
   (mirror the grammar; keep it tiny), append {session_id, transcript_path, prompt, ts} to
   `~/.claude/state/capital-authority/approvals.jsonl`, then spawn detached and windowless
   `python tools/mission_spend.py capital-apply-pending`. Add that subcommand: for every pending packet listed in
   `~/.claude/state/capital-authority/pending.json` (entries {packet, goals}), retry up to 60 s for the transcript to
   flush, then apply each goal. It must fail open, never block the prompt, and emit no stdout context. Register it in
   the canonical `hooks/hook-dispatcher.js` UserPromptSubmit-chain, then Copy-Item both files to
   `C:\Users\User\.claude\hooks\` (the live mirror) and verify with `node <live>/hooks/tests/run-all.js` or the
   matcher-liveness test. If auto-mode denies writing ~/.claude/hooks, record that in the receipt and continue.
6. **Protection**: find the existing PreToolUse protected-path guard (Grep hooks/ for "protected" or "deny" and
   ".jsonl"). Add `state/capital-authority/` and `projects/**/*.jsonl` write patterns there (Write/Edit, plus shell
   text containing those paths together with a write verb). If no such guard exists, record it in the receipt and do
   not build a new one.
7. **`tools/test_capital_authority.py`**: V-OCA-* gates, each with a control, on hermetic temp transcripts and
   ledgers:
   - fabricated approval in an assistant entry is rejected (control: a human typed entry is accepted);
   - a tool_result or isMeta entry is rejected;
   - packet edited after approval means a sha mismatch is rejected;
   - replay on a goal not in the packet is rejected;
   - expired is rejected;
   - apply twice raises once;
   - "approve dgl only" leaves ukai-f0 untouched;
   - modify above P95 is clamped/refused;
   - spend moved beyond the invalidator is refused, and within it is applied;
   - revoke then lease_open gives AUTHORITY_REQUIRED;
   - inside_agent first programme above cap is refused (the hole);
   - negation text is never an approval;
   - gsdx_chain opens one lease per unit idempotently and refuses with AUTHORITY_REQUIRED beyond the programme.
   Print `OCA_PASS=n/m`. Then run `tools/mutation_drill.py` on two mutants (remove the origin.kind check; remove the
   idempotence check) and record KILLED or SURVIVED.
8. **Regression**: run test_goal_lease, test_goal_budget_admission, test_session_budget_admission and
   test_workspace_lease if present (Glob tools/test_*lease*.py, tools/test_*admission*.py), plus the gsdx_chain tests.
   Record each rc.

## Receipt (vault/programs/oca/BUILD-receipt.md, final form)
`Status: DONE | PARTIAL`, commits, OCA_PASS line, mutation results, regression rcs, what was not done and why. End your
reply with only the receipt path and its Status line.
