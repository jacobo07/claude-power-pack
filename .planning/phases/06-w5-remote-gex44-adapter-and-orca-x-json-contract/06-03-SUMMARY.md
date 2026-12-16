---
phase: 06-w5-remote-gex44-adapter-and-orca-x-json-contract
plan: 03
status: complete
requirements: [UAEF-W5]
commits: [3df6b7c34, 86ef7778f, 51abc951f]
plan_start_sha: de22fe55b
live_row: UNVERIFIED
---

# 06-03 SUMMARY: live GEX44 certification

## The row, verbatim
`06-remote-live.json` (canonical, from run 4): **row UNVERIFIED**.

- reason: `probe unreachable: remote_exec UNVERIFIED`
- probe: rc 255, class unreachable, 2329 ms, stderr
  `kex_exchange_identification: read: Connection aborted / banner exchange: Connection to 5.9.23.174 port 22:
  Connection aborted`

The live remote row is **UNVERIFIED** and is not counted as PASS. The phase is not "fully certified live".

Run 3 was a complete live PASS on the code as it stood then: every criterion held, with the evidence kept as
`06-remote-live-run3-pass.json`. Its one defect was the case of the spawned binary name, and fixing it needed a code
change. The plan allows a re-run only after a code fix, and the row of that re-run (run 4) is the one that stands.
Run 3's file is supporting evidence, not the row.

## What was built
- `tools/durable_job_remote_cert.py`:
  - `certify(adapter, ops, *, clock) -> evidence`. A `RecordingOps` proxy records the probe answer, the op calls
    and the kill results.
  - The row is computed only from the plan's criteria. A job that lands on a link failure (`LINK_MARKERS`) makes
    the row UNVERIFIED, never FAIL.
  - Evidence is scrubbed (local and remote home -> `~`) and written as UTF-8 without BOM.
  - Exit codes: 0 PASS, 2 UNVERIFIED, 1 FAIL. `--help` documents them.
- `modules/durable_job/adapters/remote.py`, fixes found by the live runs, each pinned by a gate:
  - **GEX44 ssh recipe:** `ConnectionAttempts=3`, `IPQoS=none` and `ServerAliveInterval=5`, from memory
    `reference_gex44_mission_arming_recipe`. Every local timeout adds the connect budget (10 s x 3) on top of the
    work budget (gate SSH-ARGV).
  - **`run_bounded`:** a hard local timeout. On Windows, `subprocess.run` drains the pipes with no bound after the
    kill, so a 60 s ssh call returned after 19.6 min in run 2. Gate HARD-TIMEOUT: a 1 s timeout with a grandchild
    holding the pipe raised after 6.0 s. Drill MUT-HARD-TIMEOUT: plain `subprocess.run` took 12.4 s (red).
  - **`spawned`:** the binary names are `normcase`d (`ssh.EXE` -> `ssh.exe`). `facts` now reports `home`, so it can
    be scrubbed.
- `tools/test_durable_job_remote.py`: 28 gates, up from 21. New: CERT-UNVERIFIED, CERT-PASS-SHAPE,
  CERT-NOT-PASS-ON-CORRUPT (now requires FAIL exactly), CERT-SCRUB, CERT-LINK-UNVERIFIED, HARD-TIMEOUT and drill
  MUT-HARD-TIMEOUT. SSH-ARGV now pins the recipe options and the timeout budget.

## Every live run (plan rule: every run listed with its exit code and the fix between runs)
| Run | Time (UTC) | Exit | Row | What happened | Fix before the next run |
|-----|-----------|------|-----|---------------|-------------------------|
| 1 | 12:12 | 2 | UNVERIFIED | Probe ok in 8.5 s, then the first script call (`facts`) lost the link: `connect ... Connection timed out`. GEX44 load average was 130-148 on 20 cores. No job launched, no dir created. | ssh recipe options, plus a connect budget on every local timeout (86ef7778f) |
| 2 | 12:15-12:35 | 1 | FAIL | Hash job: the launch got `ssh rc 255 ... Unknown error`, so FAILED (pure, nothing started). Cancel job: the launch hit its timeout, but the 60 s call returned after 19.6 min. The cert scored these link failures as FAIL. Read-only `ls` afterwards: `~/uaef-jobs` absent, nothing left. | `run_bounded` (hard timeout); the cert reads link failures as UNVERIFIED (86ef7778f) |
| 3 | 12:42 | 0 | PASS | All criteria held, wall 28 s (details below). The plan's evidence check refused `spawned: ["ssh.EXE"]`. | `normcase` of the spawned names (51abc951f) |
| 4 | 12:44 | 2 | UNVERIFIED | The probe was refused at the banner exchange (`kex_exchange_identification: Connection aborted`), 2.3 s. **Canonical row.** | none: no defect, so no further run |

Run 3 detail (`06-remote-live-run3-pass.json`):
- host facts: Linux 6.8.0-134-generic, Python 3.12.3, nproc 20, /proc readable.
- hash job: SUCCEEDED in 7406 ms. Result sha == local == remote == expected
  `d0ffb4827ddd42ce17074e12642b57f1b93b3c7539e150dbd37a474fd7077512`, acked delivered then consumed.
- cancel job: CANCELLED in 10062 ms from the cancel request. One kill_group call, identity_match true, reason
  `term`; the process was gone afterwards.
- cleanup: both job dirs confirmed absent.

After run 3, a read-only `ls ~/uaef-jobs` on GEX44 found the directory empty (0 entries). Only the empty root
`~/uaef-jobs` remains; nothing else on GEX44 was touched.

## Authority and scope
The authority is written into the evidence. It cites campaign plan line 102, 06-CONTEXT D3, Owner memory
`feedback-gex44-ssh-rule090-not-a-blocker`, and `modules.autonomy_gate classify` (re-run this epoch: AGENT,
reversibility A).

DESTRUCTIVE class: HR-CASCADE-002 (`rm -rf` without a backup) was read and judged not triggered. The removal runs
inside the adapter's ssh script, not as an agent shell command. It targets only the exact validated
`~/uaef-jobs/<jid>/<fence>` dir that the same run created, and the hash output is stored locally, sha-checked,
before the removal.

Spawned binaries: `ssh` only; `dispatcher_used` false. No dispatcher, mission, Dolphin or GPU slot was used.

## Regression (all exit 0, this host, after the last code change)
- dj: 23 passed.
- adapt: 30/30.
- int: 24 passed.
- route: 40/40.
- contract: 14/14.
- remote: 28/28.
- hook_boundary: 7/7.
- `modules/liveness/reachability.py`: exit 0. The cert tool is not flagged, so no registry change was needed.

## Not done / handed on
- The live row is UNVERIFIED. To re-certify, run `python tools/durable_job_remote_cert.py` when GEX44 accepts ssh
  connections (load below its 20 cores). W7/W8 can do that under their own plan. A re-run inside 06-03 needs a
  code fix first.
- Possible hardening, not done here, because adding it right after an unwanted result would be tuning the code to
  the outcome: one probe retry on a transient banner abort (the recipe says "retry once"). Left for W7 adversarial
  certification to decide.
- After a launch link failure the adapter does not try to clean the job dir. In both run-2 launches the remote
  script never ran (verified read-only), but a launch that runs remotely and then loses its reply would leave a
  dir behind. Recorded as W7 debt.
