# Owner Capital Authority: approve in chat, CPP applies (2026-10-10)

Status: AWAITING OWNER (one reply). Supersedes the terminal commands in `goal-continuation-2026-10-10.md`.
Decision packet: `vault/plans/capital-packet-2026-10-10.json` (approval binds to its sha256).

## Reality delta (measured, main checkout, unbound pane)
- The capital path is `mission_spend.py goal-programme|goal-declare|goal-correct --owner`. It requires
  `_real_console_stdin()` and `not inside_agent()` (mission_spend.py:501, 959-992), then asks for the goal id via `input()`.
- No Owner-approval capture, Owner Interface Compiler or authority broker exists in code. The only mention is
  `cognitive-microkernel-brief-2026-10-04.md`.
- UserPromptSubmit-chain exists in `~/.claude/hooks/hook-dispatcher.js:563`. It fires only on a real user submission.
- dgl: cap 17,000,000, settled 11,154,078, open 0. W2 is now measured. goal-autopsy gives three worker sessions:
  2,066,060 (15 calls), 3,913,762 (26), 5,174,256 (32). panes_processed = 0, so there was no coordinator
  contamination. Per call: 138-162K.
- ukai-f0 settled 1,475,800, open 315,395. ukai settled 5,648,752, open 457,107. Neither moved across this session,
  so drift is 0 in this window. Both L1 leases are crossed and still `closed:false`.
- The dgl wait is already zero-model: the tick is a scheduled ps1, and it is disabled. W3 refused at 4.85M usable
  < 5.1M needed.

## Root-cause matrix
| defect | verdict | evidence |
|---|---|---|
| OWNER_CAPITAL_DECISION_COUPLED_TO_TERMINAL_PLUMBING | CONFIRMED | the TTY check is the only raise path |
| DUPLICATE_OWNER_CONFIRMATION / OWNER_MUST_KNOW_INTERNAL_GOAL_ID | CONFIRMED | `input()` asks for the id after the decision. The id adds nothing; the property is console presence |
| OWNER_MUST_KNOW_INTERNAL_TOOLING | CONFIRMED | the previous plan handed the Owner two CLI lines |
| OWNER_DECISION_NOT_DURABLE | CONFIRMED | approval exists only as chat text; no capsule |
| PROGRAMME_AUTHORITY_MISSING_OR_PARTIAL | PARTIAL | `set_programme` and the lease epochs are live; programme is null on every goal |
| LEASE_CONFLATED_WITH_PROGRAMME | PARTIAL | the model is separated, but every goal runs on L1 = goal cap (succession is dgl W3) |
| HARD_CAP_OVERSHOOT | CONFIRMED | ukai +22%, ukai-f0 +19%; the guard's closeout calls run after the trip (memory: stop + ~650K) |
| UNBOUNDED_IN_FLIGHT / OPEN_RESERVATION_GHOSTS | CONFIRMED | 457K and 315K open on crossed, unclosed leases |
| EXHAUSTED_LEASE_LEFT_OPEN | CONFIRMED | `closed:false` on both |
| OWNER_WAIT_RESERVATION_GROWTH | UNKNOWN | no growth in this window; history not reconstructed |
| OWNER_WAIT_MODEL_POLLING | REJECTED for dgl | zero-model tick, now disabled |
| PASSIVE_WAIT_COGNITION | PARTIAL | the previous turn's closer was flagged by closer-guard |
| CAPITAL_REQUEST_WITHOUT_SELF_DEFLATION / FALSE_PRECISION | CONFIRMED | 38M was built on unmeasured W2 and an "about 20-25M" memory figure |
| W2_UNMEASURED_SPEND | REJECTED now | 5,174,256 measured |
| CAPITAL_REQUEST_NOT_PLAN/SCOPE_BOUND | CONFIRMED | the CLI takes `--value --source`, with no plan or scope hash |
| NO_REVOKABLE_AUTHORITY | CONFIRMED | no revoke path |
| NO_EVENT_WAKEUP_AFTER_OWNER_APPROVAL | CONFIRMED | the Owner must re-enable the tick or say "done" |

## Security property and how it is kept
Today's TTY check proves that a person acted outside the agent's tool shell. It does not stop a determined model
with shell access, which could drive a pseudo-console. It stops accidental and ordinary self-escalation.
Replacement, at the same tier or stronger:
1. **Host-attested capture.** A new UserPromptSubmit hook `owner_capital_capture.js` records the exact prompt text,
   session id and transcript path whenever the prompt matches the approval grammar (Approved / Approve P50|P80|P95 /
   Approve <goal> only / Modify <goal> to N / Revoke <goal>). The model cannot fire UserPromptSubmit.
2. **Transcript cross-check at apply.** The approval must be a `type:"user"` entry that is not a tool_result, not
   isMeta, and not hook-injected. The assistant entry immediately before it must contain the packet sha256. This also
   covers the bootstrap approval, which is given before the hook exists.
3. **Capsule.** The capsule is written only by the apply CLI. A PreToolUse guard denies Write/Edit, and shell text
   naming the capsule store or `*.jsonl` transcripts. The capsule stores packet sha256, goal, lineage, ceiling,
   scope hash, expiry, the approval's transcript uuid, and state (PROPOSED→BOUND→OWNER_APPROVED→REVALIDATING→APPLYING→
   APPLIED→RECEIPTED→RELEASED | INVALIDATED | REJECTED | FAILED_SAFE).
4. **Idempotence.** The capsule key is (packet sha, goal), and the ledger compares and swaps on the programme value.
Residual risk, documented and not hidden: a model with shell access could forge a transcript line. This is the same
class as forging a console today. The guard plus the transcript check raise the cost; they do not make forgery
impossible.

## Owner map
| capability | verdict | owner |
|---|---|---|
| programme ceiling store, lease epochs, reserves | ALREADY_DONE | ledger.py `set_programme`, `goal-lease-open` |
| capsule + apply transaction + receipt + revoke | IMPLEMENT (new module `modules/provider_routing/capital_authority.py`, thin `mission_spend.py capital-apply/-revoke/-status`) | provider_routing |
| approval capture | IMPLEMENT (one UserPromptSubmit hook in the existing chain) | hook-dispatcher |
| packet compiler, self-deflation, tiers | EXTEND: `goal-autopsy` per-unit costs → packet JSON | mission_spend.py |
| event wake | CONNECT: apply re-enables PP-DglChain-Tick and fires one tick immediately | gsdx_chain tick |
| close exhausted leases, settle/UNKNOWN_RESERVED, succession, guard drain, hard-cap in-flight | ALREADY PLANNED = dgl W3/W4. Not duplicated here | dgl |
| guard refusal text → "capital decision queued" | EXTEND inside dgl W5 install | session_budget_guard.js |
| Owner Interface Compiler / broker as a separate system | NO_WORK: the approval grammar plus capsule are the minimal surface | — |

## Mode by workstream
OCA design: PLAN (settled above). OCA build: EXECUTION. dgl W3-W8: EXECUTION by the chain tick.
UKAI-F0: EXECUTION. ULTRA-PLAN only if the transcript-provenance check proves unworkable.

## Self-deflation (dgl, measured)
Units measured at 2.07M / 3.91M / 5.17M (n=3, wide spread). Remaining: W3 5.2, W4 5.5, W5 3.5, W6 3.0, W8 4.0.
W7 is made zero-model: its read-only checks become a script that W6 runs, about 0.3M, which saves about 1.2M.
P50 21.5M; P80 25M; P95 30M. Plus 1.0M proof reserve, plus 11.15M spent, gives ceilings 34M / 37M / 42M.
The previous 38M request is now 37M at P80.
UKAI-F0: 6-8 calls at 100-150K = 0.6-1.2M. Plus 1.79M used and a 0.2M proof reserve, gives 3.0M / 3.2M / 3.5M.

## Order after approval
1. Build capsule + apply CLI + transcript verifier + PreToolUse protection. Tests first (adversarial list below).
2. Apply this approval to dgl (the real canary). Receipt. Re-enable the tick and fire it once. W3 starts in pp-dgl.
   This pane never cwd's into pp-dgl.
3. Build the live capture hook, revoke, status, metrics. Install into ~/.claude/hooks by Copy-Item plus a liveness test.
4. Cross-domain canary: a hermetic fixture programme in a temp goal-budget root (approve, apply, replay, revoke).
5. When dgl W5 is live: apply ukai-f0, seal L1, reconcile the 315K, open L2, F0 worker, stop at the F1+ packet.
6. KV / FIOS / UKDL / CBR entries. The `--owner` TTY path is kept as a fallback, not retired.
Rollback: revert the OCA commits. The capsule store is append-only, and the programme value can be set lower by
capital-revoke.

## Adversarial gates (V-OCA-*)
Fabricated approval in assistant or tool text; amount edited after approval; replay on another goal; replay after the
packet changes; expired; apply twice; concurrent applies; revoke then spend; child lease above parent; spend moved
between packet and apply (within and beyond invalidator); "Approve DGL only" leaves ukai-f0 untouched; no "done"
needed (tick fired by apply); no hold release needed. Each gate has its control, and mutation drill uses
tools/mutation_drill.py.

## Budget for this OCA mission (excluding dgl/ukai, which are in the packet)
| block | P50 |
|---|---|
| reality/root cause | done (~0.4M) |
| provenance + capture hook | 1.5M |
| capsule + apply transaction + receipt | 1.5M |
| programme/lease integration | 0.5M |
| event wake | 0.3M |
| adversarial tests + mutation | 2.0M |
| dgl canary apply | 0.3M |
| ukai canary apply | 0.3M |
| cross-domain fixture | 0.5M |
| KV/UKDL/CBR | 0.8M |
| recovery reserve | 0.5M |
| meta-optimization tax (this pane) | 0.4M |
SLB 2.5M, LOWER 5M, P50 8.6M, P80 10.5M, P95 13M. HARD: a session envelope of 13M, declared through
`session-declare` (a self-limit; no new authority is created). The pane is unbound, so no goal is charged.
