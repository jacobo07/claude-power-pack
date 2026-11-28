# WU-R3 receipt
Status: DONE

Commit: 63946b5 on branch cp50-c2 in wt_cp50_c2 (pathspec: .gitattributes, arm_a.py, test_arm_a.py, decomp/gex44). The packet named feature/knowledge-acquisition, but this worktree is on cp50-c2. No push.
Certificate: vault/programs/cp50-c2/R3-certificate.md. Verdict NOT_READY:PREPARE_REFUSED_SOURCE_LINT. Output budget is also unmeasured, so it is NOT_READY:OUT_BUDGET too.

Replay refusal (job-2 dir candidate-20261011T071346Z, fake Remote that raises on any call, job_record.json sha256 unchanged):
`REPLAY_RESULT ALREADY_SENT exit 17 job dir candidate-20261011T071346Z already sent as ksrmb-20261011-094630`

Findings:
- stage.send had no exactly-once guard, so a replay would have re-queued the job. I added `_prior_send` and the ALREADY_SENT result (exit 17).
- `arm_a.py prepare --first 1 --last 5` refused with SOURCE_LINT (unresolved types, `->unkC4`, `-lang c` on CXX). Nothing was transported, and CURRENT_CAPSULE is still cap1-ba8a3cfe2822.
- Other FAILs in the gex44 gates are in untouched files or come from inputs missing in this worktree. I did not run a strict HEAD baseline.
- The vault drift hook needed 17 `.ksr_vault` files (16 vault blocks plus the preserved snapshot) re-checked out. Their content was unchanged. They now show as modified (line endings only) and are left uncommitted.
- A stale `index.lock` (49 min old) was removed.

| K7 | estimate | actual |
|---|---|---|
| processed tokens | ~6.4M (capsule token_estimate, whole mission) | this unit ~0.06M (about 40 tool calls); predecessor slim 0.71M |
