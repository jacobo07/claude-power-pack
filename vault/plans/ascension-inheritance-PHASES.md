# Ascension autonomous capability inheritance -- work packet (Owner approved the plan 2026-11-27, pane 1dd4b8cf)

Mission terms: Ascension autonomous capability inheritance; adaptive generation capital; parallel reconstruction fabric;
compiler causal strategy evolution; independent certification evidence; constitutive baseline ratchet.

Authority: 90M processed tokens in total, with per-round ceilings R1 12M, R2 12M, R3 16M, R4 18M, R5 18M, R6 8M. Stop a
round early once its gate holds. Fresh tokens: 0. Paid API: 0. Lane generations keep spending inside the existing
autopilot caps (TOTAL 7.7B, DAY 1B, lane envelopes). This mission adds no lane authority.
Plan (authoritative, with the measured reality scan): vault/plans/ascension-capability-inheritance-addendum-20261127.md
and the Owner addendum it answers. Goal file: vault/programs/ascension/RESUMPTION_FILE.md.

Code owners: vault/programs/ascension/autopilot/{autopilot.py,evolve.py,test_autopilot.py} (the laptop mirror; the live
copy is /home/kobii/agora/ascension-autopilot/ on GEX44). Reach GEX44 with an LF, no-BOM temp script:
cmd /c "ssh -o BatchMode=yes gex44 bash -s < file", and give </dev/null to any command inside it that reads stdin.
The gate runs only on GEX44, in a scratch copy (rsync of the live dir minus *.bak*, bak-*, *.log and autopilot.lock):
`AP_PP=/home/kobii/.claude/skills/claude-power-pack python3 test_autopilot.py` must print AUTOPILOT_GATE_PASS.
The mutation drill takes about 25 min, so run it under nohup and wait on it with a bounded loop.

Deploy rule (every round that changes live code):
1. Back up each live file first (<file>.bak-1dd4-<round>-<UTC>).
2. Replace the files atomically (cp to .tmp, then mv) while holding cron.lock (flock -w 900).
3. Check that the sha256 equals the committed mirror.
4. Smoke: `autopilot.py conservation` returns rc 0, and cron.out is clean on the next tick.
Kill switches stay working (GROW_OFF, EVO_OFF, env).

NOT authorised:
- any change to TOTAL_CAP, DAY_CAP, GEN_CAP, RESEARCH_GEN_CAP or a lane envelope;
- relaxing certify.decide, any certification profile or receipt, or any judge or verdict contract;
- a new certification profile (prepare the evidence, then put the exact question to the Owner);
- push;
- touching a lane product repo except through the autopilot's own generations;
- editing the main PP tree (work in this worktree);
- renewing the weekly override;
- the KSR envelope.

## Phases

Phase 1: R1 adaptive capital -- the growth rule is live (f8bf71b65). Add a cause class on every park and refusal row: ENVELOPE_LOCAL / OWNER_EXHAUSTED / PROVIDER_WAIT / ADMISSION_REFUSED / STAGNATION / INSTRUMENT_FAIL / NOT_ELIGIBLE, derived from the existing reasons. Add a measured per-lane cost estimate from ledger spend rows, written in the planner's directive as information. Done when: tests from both poles, mutants, gate pass, deploy, the first live envelope_grow row is observed, and that generation closes without overspend (or the record says truthfully that none fired before the round's ceiling).
Phase 2: R2 parallel builds -- WSR R2 workstream (5/168 units done, about 3.5 min per unit, serial). Find its runner in the WSR product repo, measure the serial baseline on real CodeWarrior units, and run N workers with isolated output dirs. Done when outputs are byte-identical to serial, a killed worker restarts cleanly, and speedup, CPU and RAM are measured. Adopt N only if net benefit is shown. Changes go through a WSR generation's directive or the runner's own repo with a commit; never edit the product by hand outside its contract.
Phase 3: R3 proof reuse and linkage -- route the FIFA alias-lifter's 35 experimental exact candidates to the existing certification profile's obligations, or name the exact missing contract. Give WIIPARTY's 2 LINK_FAIL local-symbol cases a technical disposition (linker ownership or symbol identity) with evidence. No certifier change.
Phase 4: R4 compiler causality and applicability -- run one discriminating CodeWarrior experiment on the MKW branch-return-after-tailcall residual (never the 97 exhausted early-return plus tailcall forms). Add applicability and counterexample fields to levers.json / method_graph.json, and judge the FIFA lifter rule on a held-out set (35/176 dev vs 0/608 outside).
Phase 5: R5 discovery and inheritance -- levers marked PROMOTED with an applicability rule are offered to every compatible lane's planner (planner_prompt inventory) and chosen by evolve selection. Done when a fresh compatible generation uses one without it being named, an incompatible one is abstained, and rollback stops inheritance. Tests both poles, mutants, deploy.
Phase 6: R6 closeout -- one cross-lane decision changed by shared evidence; meta-analysis with measured cost before and after. UKDL hard rules, process rules and traps only where evidence supports them; Knowledge Vault incidents; RESUMPTION_FILE update; reconcile spend against the 90M; final checkpoint with the Owner summary and the engineering handoff.
