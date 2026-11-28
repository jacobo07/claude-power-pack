# WU-J3 receipt
Status: PARTIAL

Sent exactly once: job ksrmb-20261012-134927 (build candidate-20261012T115157Z, capsule cap1-ba8a3cfe2822, 50 units = 5 fns x 5 presets x 2 arms). R3b certificate READY checked first. Serialization: TRF JOBS.md row 3 empty; the only other unsent dir (candidate-20261011T222021Z) predates TRF's sent builds and is superseded, so nothing was blocked.
Send printed QUEUED_NOT_RUNNING after 180 s. A later `stage.py status` showed state RUNNING with current_job_id = this job (boots 0/6).
NOT done: repatriation, receipt_judge and cp50\c2b_records_1_5.jsonl. The packet forbids waiting calls and the job was still running.
Next worker: do NOT resend (ALREADY_SENT guard). Run `stage.py status`, then `wait ksrmb-20261012-134927`, repatriate, then `arm_a.py records --job <job dir> ...`, then judge via receipt_judge.
Trap: stage.py send needs MATCH_ACCEL_GEX44=C:\Users\User\Apps\recon_work\recon_factory\gex44. Git Bash did not pass it through; PowerShell did. The default root made send fail with PINS_NOT_LIVE (build_record.json not found).
## Resume 2 (2026-10-12)
`stage.py wait ksrmb-20261012-134927` -> WAIT=COLLECTED. `repatriate.py ksrmb-20261012-134927` (MATCH_ACCEL_GEX44 set, PowerShell) -> REPATRIATE=OK ingest=INGESTED tree=5a905f1ea9a270d07c7f9daede03262327929cc4dd861731947ca4bbba2257ec.
Session budget breaker tripped before records. NEXT: locate the ingested tree (recon_factory\gex44\jobs\candidate-20261012T115157Z or returns), then `python -I tools\wros\binary\decomp\arm_a.py records --job <job dir> --draw <G0_FREEZE.json> --first 1 --last 5 --out cp50\c2b_records_1_5.jsonl [--prep <arm_a_prep.json>]`, run receipt_judge, add the A+dossier arm, commit by pathspec. Do NOT resend. Draw/prep paths were not found by glob under wt_cp50_c2\vault; read the job record (stage.find_job_record) for them.
K7: estimate n/a vs actual: small (~150k processed tokens, no ledger read).
