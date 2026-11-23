# Phase 2 evidence: three-mode installer (P1)

- Date: 2026-11-22
- Worktree: C:\Users\User\Apps\pp-host-interop
- Branch: feature/host-interop
- Plan 02-06 started at 62135505; evidence written after 31973b2b
- Host versions: codex-cli 0.153.4, Claude Code 2.1.330, node v24.15.0, Python 3.12.10, Windows 11
- Verdict vocabulary: PROVEN, OBSERVED, UNVERIFIED, BLOCKED. A verdict never exceeds its source: one real run is OBSERVED at best, a temp-home proof says nothing about the real home.
- Receipts live in `receipts/` next to this file (step-01..08, run-preflight, run-a/b verdict, stdout and rollout copies, runs/*.json|log).
- Gates ran under PowerShell with `HI_MOCK_LEDGER` set to `02-mock-exec-ledger.jsonl`, output redirected to a file. Full suite `python tools/test_host_installer.py` exit 0 after 31973b2b.

## SC1 / R1: live ~/.codex apply, check, rollback, re-apply (claude absent from PATH)

| row | verdict | command | exit |
|---|---|---|---|
| SC1 dry-run | OBSERVED | `python tools/install_global_core.py --host codex --dry-run` (step-02) | 0 |
| SC1 apply#1 | OBSERVED | `python tools/install_global_core.py --host codex` (step-03) | 0 |
| SC1 check | OBSERVED | `python tools/install_global_core.py --host codex --check` (step-04) | 0 |
| SC1 rollback | OBSERVED | `python tools/install_global_core.py --host codex --rollback` (step-05) | 0 |
| SC1 apply#2 / apply#3 | OBSERVED | same apply (step-06, step-07) | 0 |
| SC1 drift (temp copy) | OBSERVED | `--check` after a planted edit (step-08) | 1 |
| SC1 gate | PROVEN over receipts | `python tools/test_host_installer.py --only V-HI-LIVE-HOME` | 0 |

- Dry-run planned 8 creates (7 skills plus AGENTS.md), 0 outside `~/.codex`, 0 writes under `~/.claude`.
- apply#1 and apply#2 produce the same tree hash `1d5cec43...0345c`; apply#3 is UNCHANGED x8 with the same manifest sha `558b082f...0a1e`.
- Rollback removed the 8 owned files; the post-rollback stat map and config snapshot diff against the pre-apply snapshot are empty (added, changed and removed all `[]`), config digest back to `24a393aa...`.
- Drift: clean temp apply `--check` rc 0, planted edit rc 1 with `DRIFT skills/agent-architecture-audit/SKILL.md`.
- Negative control: V-HI-LIVE-HOME carries a receipt-hash mutant that goes RED.
- State left behind: the apply#3 tree is installed in the real `~/.codex` (8 owned files, manifest present). Roll back with `--host codex --rollback`.

## SC3 / R16: ~/.codex guard

| row | verdict | command | exit |
|---|---|---|---|
| R16 config.toml and `.system` untouched | PROVEN over receipts | `python tools/test_host_installer.py --only V-HI-LIVE-GUARD` | 0 |

- `config.toml` was never edited (Run A BLOCKED because of it, see below). Writes recorded under `~/.codex` stay inside the manifest.
- `auth.json` was only stat()ed (size 4397, mtime unchanged); the recorder logged 0 opens in every step. The open-recorder arm goes RED on a hashing mutant.

## SC4 / R4 / R20: counted real codex runs

| row | verdict | command | exit |
|---|---|---|---|
| Run A (02-07, D2): session lists a CPP skill | OBSERVED (listing only) | `HI_RUN_MODEL=gpt-6-astra python tools/host_installer_live_runs.py run A` | 0 |
| Run A (02-07, D2): session reads its SKILL.md | BLOCKED (receipt verdict), read UNVERIFIED | same run | 0 |
| Run B: session reports both cpp-agents-sha tokens | OBSERVED | `python tools/host_installer_live_runs.py run B` | 0 |
| ledger and receipts | PROVEN over files | `python tools/test_host_installer.py --only V-HI-LIVE-RUNS` | 0 |

- Run A, gap-closure run (02-07, Owner D2, 2026-11-23, laptop, run_id `e61493937fe94cc381612e0f1e6ddc81`, ledger row 3/30): codex `gpt-6-astra` (per-run `-c`, config.toml untouched), `sandbox: read-only`, `approval: never`, claude off PATH. The session LISTED `agent-architecture-audit` among its skills (OBSERVED, one run, one host). Its one shell read, `powershell.exe Get-Content ...\skills\agent-architecture-audit\SKILL.md`, was rejected by Codex's exec policy (`exec_command failed: ... rejected: blocked by policy`), so no SKILL.md content was read: the read half of SC4 is UNVERIFIED. Codex exited 0. Receipt `receipts/run-a-verdict.json` carries `sc4: {listed: OBSERVED, read: UNVERIFIED}` and the denied call_id. The phase-02 budget (3) is spent; another read attempt needs a new Owner decision and a different call shape (e.g. a sandbox mode that admits a read-only shell on Windows).
- Run A, first attempt (superseded, `receipts/superseded-run-a-blocked/`): BLOCKED. `~/.codex/config.toml` line 1 `model = "gpt-5.5"` is rejected by this ChatGPT account (HTTP 400 `model_not_found`, twice). No model ran.
- Gate fix found by this run: V-HI-LIVE-RUNS matched any non-message rollout item naming `SKILL.md`, so a rejected call counted as a read and a forged OBSERVED passed (control: HEAD gate on this receipt with verdict OBSERVED -> `run-a-blocked` True). Now a call counts only when its paired output (call_id) is not a denial; BLOCKED needs a non-zero exit or a denied read attempt. New mutant `mutant-denial-replaced-by-read`; `mutant-blocked-with-exit-0` now also strips the denial.
- Run B (AGENTS.md): OBSERVED, not PROVEN (one run, one host). stdout printed both lines `cpp-agents-sha global: 2fffcde26ce0` and `cpp-agents-sha repo: 9a3d3cf7bce4`; the rollout has message items only (no shell call), and both tokens sit in the user-role context message, so delivery was by context.
- Model-override deviation: Run B passed `-c model="gpt-6-astra"` (env `HI_RUN_MODEL`) instead of the config.toml model. This is a per-invocation override; config.toml was not edited. The plan did not authorise an override, so Run B is a deviation, recorded here. It does not change what was observed, but it shows the real default config cannot start a session on this account.
- Receipt-hash correction: the driver first recorded sha256(whole file)[:12] (`25d0276c0854`, `00b3f5aee834`) as `agents_sha`. The installer token is sha256(generated body, header excluded)[:12] (`modules/host_interop/agents_md.py` sha12), which is `2fffcde26ce0` / `9a3d3cf7bce4`. The verdict files keep the old values as `agents_file_sha256_12` and record the correction; V-HI-LIVE-RUNS recomputes both from the files.
- Run count: 3 of 30 real runs used (phase 02 budget 3 of 3 after Owner D2, spent). `codex-run-ledger.jsonl` has 6 rows (3 reserved, 3 finished); the finished rows carry `exit_code` null, the real exit codes are in the verdict receipts.
- Mock execs: 12 rows in `02-mock-exec-ledger.jsonl` (6 suite runs x the installed and control arms of V-HI-MOCK-DISCOVERY), all `counts_against_cap` false (Owner decision D1 Q1: loopback execs do not count). The count grows by 2 on every full-suite run; the file is ledgered separately from the real ledger.
- Suite repair: V-HI-RUNCAP-LEDGER:committed-ledger-empty and V-HI-MOCK-DISCOVERY:real-count-unchanged assumed an empty real ledger. They became `committed-ledger-within-cap` (readable, 0..30) and a byte-size-unchanged check, in 31973b2b. The first still goes RED on an unreadable ledger; the second still goes RED if a mock exec touches the real ledger.

## Negative controls and mutants

- V-HI-LIVE-HOME: edited receipt hash goes RED.
- V-HI-LIVE-GUARD: hashing-mutant opening auth.json goes RED.
- V-HI-LIVE-RUNS: a mutant ledger with 3 phase-02 rows is refused; the corrected hash is recomputed from files.
- 02-05 gates: constant-counter, finished-counting and reserve-after-dispatch mutants are caught.

## Owner steps and questions

1. QUESTION (config.toml model): `~/.codex/config.toml` pins `gpt-5.5`, which this account rejects. Options: (a) Owner edits the model in config.toml (the installer never touches it, R16); (b) keep the file and pass `-c model=...` per run in a later phase. Pick: (b), the safe default; nothing was changed.
2. OWNER STEP (written, NOT performed): the real `--host both` Claude-half apply writes under `~/.claude` (HR-001). Run in order, review each output:
   - `python tools/install_global_core.py --host both --dry-run`
   - `python tools/install_global_core.py --host both`
   - `python tools/install_global_core.py --host both --check`
   - rollback of the Codex half only (`--rollback` is Codex-only by design): `python tools/install_global_core.py --host codex --rollback`; the Claude half restores from its timestamped backup under `~/.claude/.pp-backups/<iso>`
3. D1 Q2 (autonomous per-host COMPAT re-certification) is recorded as R28 and scheduled for Phase 4. Claude Code 2.1.330 is still not in CCR COMPAT (SHADOW).

## Blockers and debt

- SC4 read half UNVERIFIED: the D2 run (02-07) listed the skill, but Codex's exec policy (read-only sandbox, approval never, Windows) rejected the shell read (above). Per D2 it is recorded and Phase 3 proceeds. Phase-02 run budget spent (3/3).
- V-HI-EVIDENCE (plan 02-06 Task 3) is not implemented; this file is checked by hand against the 01-EVIDENCE.md shape only.
- Phase 1 debt carried: V-MOCK-TRACER cap, V-INSTALL-DIGEST-TRUTH CRLF drift.

## Phase verdict

Phase 2 is COMPLETE WITH CAVEATS. SC1 (real-home apply, check, rollback, re-apply) and SC3 (guard) are OBSERVED on the real host and PROVEN over their receipts. SC4 is split three ways: the AGENTS.md delivery is OBSERVED once (via a model override), skill LISTING is OBSERVED once (02-07 run), and the SKILL.md READ is UNVERIFIED (denied by Codex's exec policy; receipt verdict BLOCKED). Nothing here is upgraded to PROVEN beyond what the gates re-derive from files.
